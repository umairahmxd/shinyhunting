"""
Shiny Hunt Counter
------------------
Runs on the PC. The phone is just a camera pointed at the 3DS: it sends
pictures here, and this program reads the words on the 3DS screen. Every
time the title menu (CONTINUE / NEW GAME) comes back after a soft reset,
the count goes up.

  python server.py

Everything is controlled from the tracker page on the PC. The count is also
written to count.txt (handy for an OBS text source).
"""

import argparse
import asyncio
import difflib
import io
import json
import re
import shutil
import socket
import ssl
import subprocess
import sys
import threading
import time
import webbrowser
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
from PIL import Image

try:  # Windows' built-in text recognition (pip install -r requirements.txt)
    from winrt.windows.globalization import Language
    from winrt.windows.graphics.imaging import BitmapPixelFormat, SoftwareBitmap
    from winrt.windows.media.ocr import OcrEngine
    from winrt.windows.storage.streams import DataWriter

    OCR = OcrEngine.try_create_from_language(Language("en-US")) or OcrEngine.try_create_from_user_profile_languages()
except Exception:
    OCR = None

HERE = Path(__file__).resolve().parent
STATE_FILE = HERE / "hunt.json"
COUNT_FILE = HERE / "count.txt"
DET_FILE = HERE / "detector.json"
MARKER_FILE = HERE / "marker.jpg"
CERT = HERE / "cert.pem"
KEY = HERE / "key.pem"
FILES = {
    "/": ("phone.html", "text/html; charset=utf-8"),
    "/phone": ("phone.html", "text/html; charset=utf-8"),
    "/tracker": ("tracker.html", "text/html; charset=utf-8"),
    "/ui.css": ("ui.css", "text/css; charset=utf-8"),
    "/pokemon.js": ("pokemon.js", "text/javascript; charset=utf-8"),
}

lock = threading.Lock()
state = {"count": 0, "name": "", "dex": None, "odds": 8192, "last_hit": 0}
phone = {"seen": 0, "url": ""}

cam_cond = threading.Condition()
cam = {"jpg": None, "seq": 0, "t": 0, "w": 0, "h": 0}
marker = {"jpg": None, "v": 0}


# ================================================================ detection
#
# Two things watch the box around the 3DS screen:
#
#  1. Reading. Windows' text recognition reads the words in the box. A line
#     that says CONTINUE or NEW GAME (and nothing else) means the title menu.
#     "Would you like to continue?" doesn't count: the word has to be on its own.
#
#  2. The menu picture. The first time it reads those words, it saves a tiny
#     32x24 picture of the box. Camera blur can stop the reading, so every
#     frame is also compared with that picture (100% = same, other screens
#     score much lower). The picture only ever comes from a screen where the
#     words were read, or from you pressing "This is the menu", so it can't
#     end up being some random screen.

RW, RH, PAD = 32, 24, 8
SW, SH, N = RW + 2 * PAD, RH + 2 * PAD, RW * RH
SCALES = (0.9, 1.0, 1.1)
MIN_VAR = 1600.0  # below this the patch is basically a blank screen
DEFAULT_WORDS = ["CONTINUE", "NEW GAME"]
DEFAULT_THR = 0.8

det_lock = threading.RLock()
det = {"box": None, "ref": None, "thr": DEFAULT_THR, "cd": 6, "paused": False, "line_set": False,
       "words": list(DEFAULT_WORDS), "menu_from": None}
run = {"gray": None}

ocr_cond = threading.Condition()
ocr_job = {"seq": 0, "gray": None, "jpg": None, "t": 0.0}


def reset_run():
    gray = run.get("gray")
    run.clear()
    run.update(gray=gray, armed=False, menu_frames=0, gone_since=time.time(), last_count=0.0,
               score=-1.0, status="nobox", away_peak=-1.0, pending=deque(), last_menu=0.0,
               visit_peak=-1.0, last_visit=-1.0, recent=deque(maxlen=8),
               read_lines=[], read_word=None, read_line=None, read_t=0.0, read_hit_t=0.0, read_ok_t=0.0)


reset_run()


def sample(gray, box, scale):
    """Grayscale SWxSH picture of the area around the box, lightly blurred."""
    W, H = gray.size
    cw, ch = box["w"] * W * scale / RW, box["h"] * H * scale / RH
    cx, cy = (box["x"] + box["w"] / 2) * W, (box["y"] + box["h"] / 2) * H
    left, top = cx - SW / 2 * cw, cy - SH / 2 * ch
    region = gray.crop((round(left), round(top), round(left + SW * cw), round(top + SH * ch)))
    a = np.asarray(region.resize((SW, SH), Image.Resampling.BOX), dtype=np.float32)
    padded, ones = np.pad(a, 1), np.pad(np.ones_like(a), 1)
    total = sum(padded[dy:dy + SH, dx:dx + SW] for dy in range(3) for dx in range(3))
    count = sum(ones[dy:dy + SH, dx:dx + SW] for dy in range(3) for dx in range(3))
    return total / count


def make_ref(g):
    p = g[PAD:PAD + RH, PAD:PAD + RW].astype(np.float64)
    p -= p.mean()
    norm2 = float((p * p).sum())
    if norm2 < MIN_VAR:
        return None
    return (p / np.sqrt(norm2)).astype(np.float32)


def match_score(g, ref):
    win = np.lib.stride_tricks.sliding_window_view(g.astype(np.float64), (RH, RW))
    sums = win.sum(axis=(2, 3))
    var = (win * win).sum(axis=(2, 3)) - sums * sums / N
    dot = np.einsum("ijkl,kl->ij", win, ref)
    ok = var >= MIN_VAR
    if not ok.any():
        return -1.0
    return float((dot[ok] / np.sqrt(var[ok])).max())


def picture_score(gray, box, ref):
    return max(match_score(sample(gray, box, k), ref) for k in SCALES)


# ---------------------------------------------------------------- reading the words

def clean_text(t):
    return re.sub(r"[^A-Z0-9]+", " ", t.upper()).strip()


def find_menu_word(lines, words):
    """(menu word, the line that says it) if a line says just that word (a misread letter or two is fine)."""
    for line in lines:
        text = clean_text(line)
        if not text:
            continue
        got = text.split()
        for w in words:
            want = w.split()
            if difflib.SequenceMatcher(None, text, w).ratio() >= 0.75:
                return w, line
            # the word plus at most one stray bit, e.g. "CONTINUE >"; a sentence is too long
            if len(want) < len(got) <= len(want) + 1:
                for i in range(len(got) - len(want) + 1):
                    if difflib.SequenceMatcher(None, " ".join(got[i:i + len(want)]), w).ratio() >= 0.8:
                        return w, line
    return None, None


def box_px(img, box):
    W, H = img.size
    return (round(box["x"] * W), round(box["y"] * H), round((box["x"] + box["w"]) * W), round((box["y"] + box["h"]) * H))


def read_words(gray, loop):
    """Every line of text Windows can read in the picture."""
    k = max(1.0, min(3.0, 1400 / max(gray.size)))  # small text reads better a bit bigger
    if k > 1.05:
        gray = gray.resize((round(gray.width * k), round(gray.height * k)), Image.Resampling.BICUBIC)
    writer = DataWriter()
    writer.write_bytes(gray.tobytes())
    bmp = SoftwareBitmap.create_copy_from_buffer(writer.detach_buffer(), BitmapPixelFormat.GRAY8, gray.width, gray.height)

    async def go():
        return await OCR.recognize_async(bmp)

    return [line.text for line in loop.run_until_complete(go()).lines]


def reader():
    """Background thread: read the newest camera picture whenever there is one."""
    loop = asyncio.new_event_loop()
    seq = 0
    while True:
        with ocr_cond:
            ocr_cond.wait_for(lambda: ocr_job["seq"] != seq)
            seq, gray, jpg, t = ocr_job["seq"], ocr_job["gray"], ocr_job["jpg"], ocr_job["t"]
        with det_lock:
            box, words, ref, thr = det["box"], list(det["words"]), det["ref"], det["thr"]
        if not box:
            continue
        crop = gray.crop(box_px(gray, box))
        if min(crop.size) < 16:
            continue
        try:
            lines = read_words(crop, loop)
        except Exception as e:  # never let a bad picture kill the reader
            print("Reading failed:", e)
            continue
        lines = [l.strip() for l in lines if l.strip()]
        word, hit_line = find_menu_word(lines, words)
        learn = False
        if word:
            # learn the menu picture if there isn't one, or if the 3DS/phone moved and it no longer matches
            learn = ref is None or picture_score(gray, box, ref) < thr
        with det_lock:
            if det["box"] != box:
                continue
            run.update(read_lines=lines[:10], read_word=word, read_line=hit_line, read_t=t)
            if lines:
                run["read_ok_t"] = t
            if word:
                run["read_hit_t"] = t
        if learn:
            learn_menu(gray, jpg, box, "read")


def learn_menu(gray, jpg, box, source):
    """Save what's in the box as the menu picture. Returns an error message or None."""
    ref = make_ref(sample(gray, box, 1.0))
    if ref is None:
        return "That screen is too plain to recognise. Go to the title menu (CONTINUE / NEW GAME) first."
    with det_lock:
        if det["box"] != box:
            return "The box changed, try again."
        first = det["ref"] is None or source == "you"
        det.update(ref=ref, menu_from=source)
        if first:  # don't count the menu that's on screen right now
            reset_run()
            det["line_set"] = False
        save_det()
    if first:
        print(f"[{time.strftime('%H:%M:%S')}] learned the menu ({'read the words' if source == 'read' else 'you pressed This is the menu'})")
    # a colour picture of the box for the tracker
    img = Image.open(io.BytesIO(jpg)).convert("RGB")
    crop = img.crop(box_px(img, box))
    crop.thumbnail((320, 320))
    buf = io.BytesIO()
    crop.save(buf, "JPEG", quality=85)
    MARKER_FILE.write_bytes(buf.getvalue())
    with cam_cond:
        marker.update(jpg=buf.getvalue(), v=marker["v"] + 1)
    return None


# ---------------------------------------------------------------- every frame

def process_frame(gray, now):
    """Look at one picture from the phone. Returns True if it's a new reset."""
    with det_lock:
        r = run
        r["gray"] = gray
        box, ref = det["box"], det["ref"]
        if not box:
            r.update(score=-1.0, status="nobox")
            return False

        read_hit = now - r["read_hit_t"] < 0.7  # the reader saw the menu words a moment ago
        s = picture_score(gray, box, ref) if ref is not None else -1.0
        r["score"] = s
        if ref is not None:
            r["recent"].append(s)
        is_menu = read_hit or s >= det["thr"]

        if is_menu:
            r["menu_frames"] += 1
            r["gone_since"] = 0
            r["pending"].clear()  # those were the menu fading in
            r["last_menu"] = now
            r["visit_peak"] = max(r["visit_peak"], s)
        else:
            if r["visit_peak"] > -1:
                r["last_visit"], r["visit_peak"] = r["visit_peak"], -1.0
            r["menu_frames"] = 0
            if not r["gone_since"]:
                r["gone_since"] = now
            if ref is not None and now - r["last_menu"] > 1.5:  # skip the menu fading out
                r["pending"].append((now, s))
        # a score only counts as "somewhere else" if the menu didn't show up within 2 s
        while r["pending"] and now - r["pending"][0][0] > 2.0:
            r["away_peak"] = max(r["away_peak"], r["pending"].popleft()[1])

        if ref is None and not read_hit:
            r["status"] = "nomenu"
            return False

        # once the menu has been gone for a bit, get ready for the next reset
        if not r["armed"] and not is_menu and now - r["gone_since"] > 1.5:
            r["armed"] = True
        new_reset = False
        sure = read_hit or r["menu_frames"] >= 3
        if r["armed"] and not det["paused"] and sure and now - r["last_count"] > det["cd"]:
            r["armed"] = False
            r["last_count"] = now
            new_reset = True
        if det["paused"]:
            r["status"] = "paused"
        elif is_menu:
            r["status"] = "spotted" if r["armed"] else "counted"
        else:
            r["status"] = "waiting"
        return new_reset


def det_public():
    now = time.time()
    with det_lock:
        r = run
        return {
            "box": det["box"], "thr": det["thr"], "cd": det["cd"], "paused": det["paused"],
            "line_set": det["line_set"], "words": det["words"], "has_menu": det["ref"] is not None,
            "menu_from": det["menu_from"], "score": r["score"], "status": r["status"],
            "away_peak": r["away_peak"], "menu_score": max(r["visit_peak"], r["last_visit"]),
            "read": {"on": OCR is not None, "lines": r["read_lines"], "word": r["read_word"], "hit_line": r["read_line"],
                     "age": now - r["read_t"] if r["read_t"] else None,
                     "ok_age": now - r["read_ok_t"] if r["read_ok_t"] else None},
        }


def save_det():
    data = {k: det[k] for k in ("box", "thr", "cd", "line_set", "words", "menu_from")}
    data["ref"] = det["ref"].round(6).tolist() if det["ref"] is not None else None
    DET_FILE.write_text(json.dumps(data), encoding="utf-8")


def load_det():
    if not DET_FILE.exists():
        return
    try:
        data = json.loads(DET_FILE.read_text(encoding="utf-8"))
        for k in ("box", "cd", "words"):
            if data.get(k):
                det[k] = data[k]
        # a picture saved by an older version could be any screen, so only keep ones known to be the menu
        if data.get("menu_from") and data.get("ref"):
            det["ref"] = np.array(data["ref"], dtype=np.float32).reshape(RH, RW)
            det.update(menu_from=data["menu_from"], thr=data.get("thr", DEFAULT_THR), line_set=data.get("line_set", False))
    except (ValueError, OSError, TypeError):
        print("Couldn't read detector.json, draw the box again")
    if det["ref"] is not None and MARKER_FILE.exists():
        marker.update(jpg=MARKER_FILE.read_bytes(), v=1)
    else:
        MARKER_FILE.unlink(missing_ok=True)


def latest_frame():
    with cam_cond:
        fresh = cam["jpg"] and time.time() - cam["t"] < 3
        return (cam["jpg"], run["gray"]) if fresh else (None, None)


def set_line():
    """Put the match line under what the menu scores right now."""
    jpg, _ = latest_frame()
    with det_lock:
        if det["ref"] is None:
            return None, "It hasn't learned the menu yet."
        recent = sorted(run["recent"])
        if not jpg or len(recent) < 3:
            return None, "There's no live camera picture right now."
        now_score, away = recent[len(recent) // 2], run["away_peak"]
        if now_score < 0.6 or (away > -1 and now_score < away + 0.05):
            other = f" (other screens get up to {round(away * 100)}%)" if away > -1 else ""
            return None, (f"The menu picture only matches {max(0, round(now_score * 100))}% right now{other}. "
                          "Go to the title menu first, then press Set line.")
        # leave room for the 3DS moving a bit between resets, but stay above every other screen
        line, warn = now_score - 0.12, None
        if away > -1:
            line = max(away + 0.08, min(line, (away + now_score) / 2))  # halfway between, if there's room
            if now_score - away < 0.12:
                line = (away + now_score) / 2
                warn = (f"Careful: other screens have matched up to {round(away * 100)}%, close to the menu. "
                        "Draw the box tighter around just the bottom screen.")
        det["thr"] = round(min(0.9, max(0.45, line)), 3)
        det["line_set"] = True
        save_det()
        return det["thr"], warn


# ================================================================ saving

def load_state():
    if STATE_FILE.exists():
        try:
            state.update(json.loads(STATE_FILE.read_text(encoding="utf-8")))
        except (ValueError, OSError):
            print("Couldn't read hunt.json, starting from 0")


def save_state():
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2), encoding="utf-8")
    tmp.replace(STATE_FILE)
    COUNT_FILE.write_text(str(state["count"]), encoding="utf-8")


def public_state():
    now = time.time()
    with lock:
        s = dict(state)
        s["phone"] = {"age": (now - phone["seen"]) if phone["seen"] else None, "url": phone["url"]}
    with cam_cond:
        s["cam"] = {"age": (now - cam["t"]) if cam["t"] else None, "w": cam["w"], "h": cam["h"]}
        s["marker_v"] = marker["v"]
    s["det"] = det_public()
    return s


# ================================================================ network helpers

def lan_ip():
    """The PC's address on the home network (no traffic is sent)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.254.254.254", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def find_openssl():
    found = shutil.which("openssl")
    if found:
        return found
    for p in (r"C:\Program Files\Git\mingw64\bin\openssl.exe", r"C:\Program Files\Git\usr\bin\openssl.exe"):
        if Path(p).is_file():
            return p
    return None


def make_cert(ip):
    """Phones only allow camera access on https pages, so make a self-signed certificate."""
    openssl = find_openssl()
    if not openssl:
        return False
    subprocess.run(
        [openssl, "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "3650",
         "-keyout", str(KEY), "-out", str(CERT), "-subj", "/CN=shiny-counter",
         "-addext", f"subjectAltName=IP:{ip},IP:127.0.0.1,DNS:localhost"],
        check=True, capture_output=True,
    )
    return True


# ================================================================ web server

def add_reset():
    with lock:
        state["count"] += 1
        state["last_hit"] = time.time()
        save_state()
        print(f"[{time.strftime('%H:%M:%S')}] soft reset spotted -> {state['count']}")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # keep the console quiet

    def setup(self):
        super().setup()
        if self.client_address[0] not in ("127.0.0.1", "::1"):
            phone["seen"] = time.time()

    def send(self, code, body, ctype):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, obj, code=200):
        self.send(code, json.dumps(obj), "application/json")

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/state":
            return self.send_json(public_state())
        if path == "/cam.mjpg":
            return self.stream_cam()
        if path == "/marker.jpg":
            with cam_cond:
                jpg = marker["jpg"]
            return self.send(200, jpg, "image/jpeg") if jpg else self.send(404, "no menu picture yet", "text/plain")
        if path in FILES:
            name, ctype = FILES[path]
            return self.send(200, (HERE / name).read_bytes(), ctype)
        self.send(404, "not found", "text/plain")

    def stream_cam(self):
        """Live view for the PC: a never-ending stream of JPEGs (MJPEG)."""
        self.send_response(200)
        self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        seq = -1
        try:
            while True:
                with cam_cond:
                    cam_cond.wait_for(lambda: cam["seq"] != seq, timeout=10)
                    jpg, new_seq = cam["jpg"], cam["seq"]
                if new_seq == seq or not jpg:
                    continue
                seq = new_seq
                self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(jpg))
                self.wfile.write(jpg + b"\r\n")
                self.wfile.flush()
        except OSError:
            pass  # the tracker page was closed

    def read_body(self, limit):
        length = int(self.headers.get("Content-Length") or 0)
        if length > limit:
            raise ValueError("too big")
        return self.rfile.read(length) if length else b""

    def do_POST(self):
        path = self.path.split("?", 1)[0]

        if path == "/frame":  # a picture from the phone camera
            try:
                jpg = self.read_body(6_000_000)
            except ValueError:
                return self.send(413, "frame too big", "text/plain")
            if not jpg.startswith(b"\xff\xd8"):
                return self.send(400, "not a jpeg", "text/plain")
            now = time.time()
            phone["seen"] = now
            try:
                gray = Image.open(io.BytesIO(jpg)).convert("L")
                new_reset = process_frame(gray, now)
            except Exception as e:  # a broken picture shouldn't stop the counter
                return self.send(400, f"bad frame: {e}", "text/plain")
            with cam_cond:
                cam.update(jpg=jpg, seq=cam["seq"] + 1, t=now, w=gray.width, h=gray.height)
                cam_cond.notify_all()
            if OCR is not None:
                with ocr_cond:
                    ocr_job.update(seq=ocr_job["seq"] + 1, gray=gray, jpg=jpg, t=now)
                    ocr_cond.notify()
            if new_reset:
                add_reset()
            self.send_response(204)
            self.end_headers()
            return

        try:
            body = json.loads(self.read_body(100_000) or b"{}")
            if not isinstance(body, dict):
                raise ValueError
        except ValueError:
            return self.send(400, "bad json", "text/plain")

        if path == "/det":  # detection settings from the tracker
            if "words" in body:
                raw = body["words"]
                items = raw.split(",") if isinstance(raw, str) else raw if isinstance(raw, list) else None
                if items is None:
                    return self.send(400, "bad words", "text/plain")
                words = [w for w in dict.fromkeys(clean_text(str(w))[:24] for w in items) if w][:8]
                if not words:
                    return self.send_json({"error": "Type at least one word, like CONTINUE.", **public_state()}, 400)
            with det_lock:
                if "box" in body:
                    b = body["box"]
                    try:
                        box = {k: min(1.0, max(0.0, float(b[k]))) for k in ("x", "y", "w", "h")}
                    except (KeyError, TypeError, ValueError):
                        return self.send(400, "bad box", "text/plain")
                    if box["w"] < 0.03 or box["h"] < 0.03:
                        return self.send(400, "box too small", "text/plain")
                    # a new box means a new menu picture
                    det.update(box=box, ref=None, menu_from=None, line_set=False, thr=DEFAULT_THR)
                    reset_run()
                    MARKER_FILE.unlink(missing_ok=True)
                    with cam_cond:
                        marker.update(jpg=None, v=marker["v"] + 1)
                if "words" in body:
                    det["words"] = words
                if "thr" in body:
                    try:
                        det["thr"] = min(0.99, max(0.3, float(body["thr"])))
                    except (TypeError, ValueError):
                        return self.send(400, "bad thr", "text/plain")
                if "cd" in body:
                    try:
                        det["cd"] = min(60, max(1, int(body["cd"])))
                    except (TypeError, ValueError):
                        return self.send(400, "bad cd", "text/plain")
                if "paused" in body:
                    det["paused"] = bool(body["paused"])
                    if not det["paused"]:
                        run["armed"] = False  # don't count whatever is on screen right now
                save_det()
            return self.send_json(public_state())

        if path == "/det/menu":  # "This is the menu"
            jpg, gray = latest_frame()
            with det_lock:
                box = det["box"]
            if not box:
                err = "Draw a box around the bottom screen on the camera first."
            elif not jpg:
                err = "There's no live camera picture. Start the camera on the phone first."
            else:
                err = learn_menu(gray, jpg, box, "you")
            return self.send_json({"error": err, **public_state()}, 400 if err else 200)

        if path == "/det/line":
            thr, msg = set_line()
            return self.send_json({"error": msg if thr is None else None, "warning": msg if thr is not None else None,
                                   **public_state()}, 400 if thr is None else 200)

        with lock:
            if path == "/add":
                try:
                    n = int(body.get("n", 1))
                except (TypeError, ValueError):
                    return self.send(400, "n must be a number", "text/plain")
                state["count"] = max(0, state["count"] + n)
            elif path == "/set":
                if "count" in body:
                    try:
                        state["count"] = max(0, int(body["count"]))
                    except (TypeError, ValueError):
                        return self.send(400, "count must be a number", "text/plain")
                if "name" in body:
                    state["name"] = str(body["name"])[:40]
                if "dex" in body:
                    dex = body["dex"]
                    if dex is not None and not (isinstance(dex, int) and 1 <= dex <= 1025):
                        return self.send(400, "dex must be 1-1025 or null", "text/plain")
                    state["dex"] = dex
                if "odds" in body:
                    try:
                        odds = float(body["odds"])
                    except (TypeError, ValueError):
                        return self.send(400, "odds must be a number", "text/plain")
                    if not 1 <= odds <= 1_000_000:
                        return self.send(400, "odds out of range", "text/plain")
                    state["odds"] = odds
            else:
                return self.send(404, "not found", "text/plain")
            save_state()
        self.send_json(public_state())


class QuietServer(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        # phones drop connections and browsers reject the self-signed cert
        # before trusting it; none of that is worth a traceback
        if isinstance(sys.exc_info()[1], OSError):
            return
        super().handle_error(request, client_address)


class TLSServer(QuietServer):
    def __init__(self, addr, handler, ctx):
        super().__init__(addr, handler)
        self.ctx = ctx

    def get_request(self):
        sock, addr = self.socket.accept()
        sock.settimeout(30)
        # handshake happens in the worker thread, so one stuck phone can't block the rest
        return self.ctx.wrap_socket(sock, server_side=True, do_handshake_on_connect=False), addr

    def finish_request(self, request, client_address):
        request.do_handshake()
        super().finish_request(request, client_address)


def main():
    ap = argparse.ArgumentParser(description="Shiny hunt counter with phone-camera soft reset detection.")
    ap.add_argument("--port", type=int, default=8443, help="https port for the phone (default 8443)")
    ap.add_argument("--local-port", type=int, default=8080, help="port for the tracker on this PC (default 8080)")
    ap.add_argument("--no-browser", action="store_true", help="don't open the tracker automatically")
    ap.add_argument("--host", default="0.0.0.0", help="address the phone server listens on (default: all)")
    args = ap.parse_args()

    load_state()
    save_state()
    load_det()
    ip = lan_ip()

    if not (CERT.exists() and KEY.exists()):
        print("Making a certificate for the phone page (one time)...")
        if not make_cert(ip):
            print("Couldn't find openssl (it comes with Git for Windows). The phone page needs https, so it won't work yet.")

    try:
        local = QuietServer(("127.0.0.1", args.local_port), Handler)
    except OSError:
        sys.exit(f"Port {args.local_port} is busy. Is the counter already running? (or use --local-port 8081)")
    threading.Thread(target=local.serve_forever, daemon=True).start()

    if CERT.exists() and KEY.exists():
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(CERT, KEY)
        try:
            https = TLSServer((args.host, args.port), Handler, ctx)
        except OSError:
            sys.exit(f"Port {args.port} is busy. Is the counter already running? (or use --port 8444)")
        threading.Thread(target=https.serve_forever, daemon=True).start()
        phone["url"] = f"https://{ip}:{args.port}"

    if OCR is not None:
        threading.Thread(target=reader, daemon=True).start()

    tracker_url = f"http://localhost:{args.local_port}/tracker"
    print()
    print("  Shiny counter is running.  Count:", state["count"])
    print()
    if phone["url"]:
        print(f"  PHONE  (same Wi-Fi):  {phone['url']}")
        print("         Your phone will warn the page isn't private - that's just this PC's")
        print("         homemade certificate. Tap Advanced / Show details, then Proceed / visit.")
    print(f"  TRACKER (this PC):    {tracker_url}")
    print(f"  OBS overlay:          {tracker_url}?overlay")
    print()
    if OCR is None:
        print("  ! Can't read words on screen: run  python -m pip install -r requirements.txt  (Windows 10/11 only)")
        print()
    print("  Leave this window open while you hunt. Ctrl+C to stop.")
    print()

    if not args.no_browser:
        webbrowser.open(tracker_url)

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Stopped. Count saved:", state["count"])


if __name__ == "__main__":
    main()
