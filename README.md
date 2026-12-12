# Shiny Counter (auto soft-reset counter)

Your phone films the 3DS and the PC adds +1 every time the **Continue menu** comes back, so the counter goes up on every soft reset without you touching the PC.

## What it's actually tracking
It **can't see your button presses**. A 3DS running a DS game through TWiLight Menu can't send anything to the PC, so the phone camera watches instead:

1. The phone is just a camera. It sends what it sees to the PC about 8 times a second.
2. On the PC tracker, you draw a **box** around the 3DS screen on the live camera.
3. While the Continue menu is on screen, you press **Set marker**. That saves a small picture of what's in the box. This picture is the "marker".
4. Every picture from the phone gets compared with the marker. That gives a **match %**: 100% is identical, other screens score much lower.
5. When the match goes **past the line** again after being gone, that's one reset: **+1**.

## Start it
1. Double-click **start.bat**. The tracker opens on the PC.
2. **The phone has to be allowed through Windows Firewall.** If it isn't, nothing from the phone ever reaches the PC.
   - If Windows asks whether Python can use the network, tick **Private networks** and click **Allow**.
   - If it never asks, go to Windows Security → Firewall & network protection → Allow an app through firewall → Change settings → Allow another app, pick Python, and tick **Private**.
3. On your phone (same Wi-Fi as the PC), open the link the tracker shows, like `https://10.0.0.61:8443`.
4. The phone warns the page isn't private. That's just this PC's homemade certificate.
   - Chrome: tap **Advanced → Proceed**.
   - Safari: tap **Show Details → visit this website**.
5. Tap **Start camera** and allow the camera. Lean the phone so it sees the 3DS screen, and leave it there.

The tracker's top-right corner says **Phone · connected** once the phone gets through.

## Set up (on the PC tracker, next to the camera)
1. **Box:** drag on the camera picture to draw a box around the 3DS screen that shows the Continue menu. Keep it **tight**: just the screen, not your hands, the table or the 3DS shell.
2. **Marker:** go to the Continue menu and press **Set marker**.
3. **Line:** soft reset once. When the Continue menu is back, press **Set line**. It puts the line a bit under what the Continue menu is matching right now, so every reset gets past it.

The box, marker and line are saved, so next time it's ready to go. If the phone or 3DS moves a lot, draw the box again and redo steps 2 and 3.

## If it's not counting right
Watch the **match bar** under the camera. The line is the little tick on it.
- On the Continue menu, the bar has to go **past the line**. If it doesn't, go to the Continue menu and press **Set line** again.
- Everywhere else, the bar has to stay **under the line**. Under the marker picture it says what the Continue menu last matched and how high everything else got. If those two are close, the box is too big. Draw it tighter, then set the marker and line again.
- You can also drag **Match needed** yourself.
- **Min. time between resets** (6 s) stops it from double-counting.
- **Pause** stops counting, for when you're not resetting.

## Tracker (PC)
- Click the Pokémon name to pick what you're hunting. Type a name or a dex number. Anything not in the list (like ROM hack Pokémon) can be typed in.
- **Set count:** carry over your number from before.
- **Odds:** 1/8192 (Gen 5), 1/2731 (Gen 5 + Shiny Charm), 1/4096, 1/1365, or Custom.
- Keyboard: Space or + adds one, - takes one away.
- **OBS:** add a Browser source with `http://localhost:8080/tracker?overlay` (transparent, just the Pokémon and count), or a Text source reading `count.txt`.

The count is saved in `hunt.json` and the box, marker and line in `detector.json`, so closing the window doesn't lose them. Needs Python with `numpy` and `Pillow` (`pip install numpy pillow`).
