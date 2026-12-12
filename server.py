"""
Shiny Hunt Counter
------------------
Runs on the PC. The phone is just a camera pointed at the 3DS: it sends
pictures here, and this program watches them. Every time the screen you
marked (the Continue menu) comes back after a soft reset, the count goes up.

  python server.py

Everything is controlled from the tracker page on the PC. The count is also
written to count.txt (handy for an OBS text source).
"""

import argparse
import io
import json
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
session = {"resets": 0, "first": 0, "last": 0}
phone = {"seen": 0, "url": ""}

cam_cond = threading.Condition()
cam = {"jpg": None, "seq": 0, "t": 0, "w": 0, "h": 0}
marker = {"jpg": None, "v": 0}


# ================================================================ detection
#
# The marker is a tiny 32x24 grayscale picture of what's inside the box.
# Each frame it's searched for in a bigger area around the box (and at a few
# zoom levels), so a 3DS that moves a bit in your hands still matches. The
# score is a normalised correlation: 100% = identical, ~0% = unrelated.

RW, RH, PAD = 32, 24, 8
SW, SH, N = RW + 2 * PAD, RH + 2 * PAD, RW * RH
SCALES = (0.9, 1.0, 1.1)
MIN_VAR = 1600.0  # below this the patch is basically a blank screen

det_lock = threading.Lock()
det = {"box": None, "ref": None, "thr": 0.8, "cd": 6, "paused": False, "line_set": False}
run = {}


def reset_run():
    run.update(armed=False, match_frames=0, unmatched_since=time.time(), last_count=0.0,
               score=-1.0, status="nobox", away_peak=-1.0, pending=deque(), last_match=0.0,
               visit_peak=-1.0, last_visit=-1.0, recent=deque(maxlen=8), gray=None)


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


def process_frame(jpg):
    """Look at one picture from the phone. Returns True if it's a new reset."""
    gray = Image.open(io.BytesIO(jpg)).convert("L")
    now = time.time()
    with det_lock:
        run["gray"] = gray
        box, ref = det["box"], det["ref"]
        if not box:
            run.update(score=-1.0, status="nobox")
            return False
        if ref is None:
            run.update(score=-1.0, status="nomarker")
            return False

        s = max(match_score(sample(gray, box, k), ref) for k in SCALES)
        r = run
        r["score"] = s
        r["recent"].append(s)
        is_match = s >= det["thr"]
        if is_match:
            r["match_frames"] += 1
            r["unmatched_since"] = 0
            r["pending"].clear()  # those were the marker screen fading in
            r["last_match"] = now
            r["visit_peak"] = max(r["visit_peak"], s)
        else:
            if r["visit_peak"] > -1:
                r["last_visit"], r["visit_peak"] = r["visit_peak"], -1.0
            r["match_frames"] = 0
            if not r["unmatched_since"]:
                r["unmatched_since"] = now
            if now - r["last_match"] > 1.5:  # skip the marker screen fading out
                r["pending"].append((now, s))
        # a score only counts as "somewhere else" if no match followed within 2 s
        while r["pending"] and now - r["pending"][0][0] > 2.0:
            r["away_peak"] = max(r["away_peak"], r["pending"].popleft()[1])

        # once the marker screen has been gone for a second, get ready for the next reset
        if not r["armed"] and not is_match and now - r["unmatched_since"] > 1.0:
            r["armed"] = True
        new_reset = False
        if r["armed"] and not det["paused"] and r["match_frames"] >= 3 and now - r["last_count"] > det["cd"]:
            r["armed"] = False
            r["last_count"] = now
            new_reset = True
        if det["paused"]:
            r["status"] = "paused"
        elif is_match:
            r["status"] = "spotted" if r["armed"] else "counted"
        else:
            r["status"] = "waiting"
        return new_reset


def det_public():
    with det_lock:
        visit = max(run["visit_peak"], run["last_visit"])
        return {
            "box": det["box"], "thr": det["thr"], "cd": det["cd"], "paused": det["paused"],
            "line_set": det["line_set"], "has_marker": det["ref"] is not None,
            "score": run["score"], "status": run["status"],
            "away_peak": run["away_peak"], "marker_score": visit,
        }


def save_det():
    data = {k: det[k] for k in ("box", "thr", "cd", "line_set")}
    data["ref"] = det["ref"].round(6).tolist() if det["ref"] is not None else None
    DET_FILE.write_text(json.dumps(data), encoding="utf-8")


def load_det():
    if DET_FILE.exists():
        try:
            data = json.loads(DET_FILE.read_text(encoding="utf-8"))
            for k in ("box", "thr", "cd", "line_set"):
                if k in data:
                    det[k] = data[k]
            if data.get("ref"):
                det["ref"] = np.array(data["ref"], dtype=np.float32).reshape(RH, RW)
        except (ValueError, OSError, TypeError):
            print("Couldn't read detector.json, set the box and marker again")
    if det["ref"] is not None and MARKER_FILE.exists():
        marker.update(jpg=MARKER_FILE.read_bytes(), v=1)


def set_marker():
    """Save what's in the box right now as the marker screen."""
    with cam_cond:
        jpg, fresh = cam["jpg"], cam["t"] and time.time() - cam["t"] < 3
    if not jpg or not fresh:
        return "There's no live camera picture. Start the camera on the phone first."
    with det_lock:
        box, gray = det["box"], run["gray"]
        if not box:
            return "Draw a box around the 3DS screen on the camera first."
        ref = make_ref(sample(gray, box, 1.0))
        if ref is None:
            return "That screen is too plain to recognise. Use one with text or pictures, like the Continue menu."
        det["ref"] = ref
        det["line_set"] = False
        reset_run()
        run["gray"] = gray
        save_det()
    # a colour picture of the box for the tracker's "Looking for" panel
    img = Image.open(io.BytesIO(jpg)).convert("RGB")
    W, H = img.size
    crop = img.crop((round(box["x"] * W), round(box["y"] * H), round((box["x"] + box["w"]) * W), round((box["y"] + box["h"]) * H)))
    crop.thumbnail((320, 320))
    buf = io.BytesIO()
    crop.save(buf, "JPEG", quality=85)
    MARKER_FILE.write_bytes(buf.getvalue())
    with cam_cond:
        marker.update(jpg=buf.getvalue(), v=marker["v"] + 1)
    return None


def set_line():
    """Put the match line a bit under what the marker screen scores right now."""
    with cam_cond:
        fresh = cam["t"] and time.time() - cam["t"] < 3
    with det_lock:
        if det["ref"] is None:
            return None, "Set the marker first."
        recent = sorted(run["recent"])
        if not fresh or len(recent) < 3:
            return None, "There's no live camera picture right now."
        now_score, away = recent[len(recent) // 2], run["away_peak"]
        if now_score < 0.6 or (away > -1 and now_score < away + 0.05):
            other = f" (other screens get up to {round(away * 100)}%)" if away > -1 else ""
            return None, (f"The box only matches the marker {max(0, round(now_score * 100))}% right now{other}. "
                          "Go to the Continue menu first, then press Set line. "
                          "If you're already on it, press Set marker again.")
        # leave room for the 3DS moving a bit between resets, but stay above every other screen
        line, warn = now_score - 0.12, None
        if away > -1 and line < away + 0.06:
            line = (away + now_score) / 2
            if now_score - away < 0.12:
                warn = (f"Careful: other screens have matched up to {round(away * 100)}%, close to the Continue menu. "
                        "Draw the box tighter around just the 3DS screen, then set the marker again.")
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


def note_resets(n):
    now = time.time()
    if n > 0:
        if not session["first"]:
            session["first"] = now
        session["last"] = now
    session["resets"] = max(0, session["resets"] + n)


def public_state():
    now = time.time()
    with lock:
        s = dict(state)
        s["session"] = dict(session)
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
        note_resets(1)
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
            return self.send(200, jpg, "image/jpeg") if jpg else self.send(404, "no marker yet", "text/plain")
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
                jpg = self.read_body(4_000_000)
            except ValueError:
                return self.send(413, "frame too big", "text/plain")
            if not jpg.startswith(b"\xff\xd8"):
                return self.send(400, "not a jpeg", "text/plain")
            phone["seen"] = time.time()
            try:
                new_reset = process_frame(jpg)
                w, h = run["gray"].size
            except Exception as e:  # a broken picture shouldn't stop the counter
                return self.send(400, f"bad frame: {e}", "text/plain")
            with cam_cond:
                cam.update(jpg=jpg, seq=cam["seq"] + 1, t=time.time(), w=w, h=h)
                cam_cond.notify_all()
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
            with det_lock:
                if "box" in body:
                    b = body["box"]
                    try:
                        box = {k: min(1.0, max(0.0, float(b[k]))) for k in ("x", "y", "w", "h")}
                    except (KeyError, TypeError, ValueError):
                        return self.send(400, "bad box", "text/plain")
                    if box["w"] < 0.03 or box["h"] < 0.03:
                        return self.send(400, "box too small", "text/plain")
                    det.update(box=box, ref=None, line_set=False)
                    gray = run["gray"]
                    reset_run()
                    run["gray"] = gray
                    MARKER_FILE.unlink(missing_ok=True)
                    with cam_cond:
                        marker.update(jpg=None, v=marker["v"] + 1)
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

        if path == "/det/marker":
            err = set_marker()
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
                before = state["count"]
                state["count"] = max(0, before + n)
                note_resets(state["count"] - before)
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
