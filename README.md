# Shiny Counter (auto soft-reset counter)

Your phone films the 3DS and the PC adds +1 every time the title menu (**CONTINUE / NEW GAME**) comes back, so the counter goes up on every soft reset without you touching the PC.

## What it's actually tracking
It **can't see your button presses**. A 3DS running a DS game through TWiLight Menu can't send anything to the PC, so the phone camera watches instead:

1. The phone is just a camera. It sends what it sees to the PC.
2. On the PC tracker, you draw a **box** around the 3DS bottom screen.
3. The PC **reads the words** in the box (Windows' built-in text recognition). A line that says **CONTINUE** or **NEW GAME** on its own means the title menu. "Would you like to continue?" doesn't count.
4. The first time it reads them, it also saves a small picture of the menu by itself. If the camera is too blurry to read the words, that picture still recognises the menu.
5. When the menu comes back after being gone, that's one reset: **+1**.

The tracker shows what it's reading live, under the camera.

## Install (once)
```
python -m pip install -r requirements.txt
```
Reading the words needs Windows 10 or 11.

## Start it
1. Double-click **start.bat**. The tracker opens on the PC.
2. **The phone has to be allowed through Windows Firewall.** If it isn't, nothing from the phone ever reaches the PC.
   - If Windows asks whether Python can use the network, tick **Private networks** and click **Allow**.
   - If it never asks, go to Windows Security → Firewall & network protection → Allow an app through firewall → Change settings → Allow another app, pick Python, and tick **Private**.
3. On your phone (same Wi-Fi as the PC), open the link the tracker shows, like `https://10.0.0.61:8443`.
4. The phone warns the page isn't private. That's just this PC's homemade certificate.
   - Chrome: tap **Advanced → Proceed**.
   - Safari: tap **Show Details → visit this website**.
5. Tap **Start camera** and allow the camera.

The tracker's top-right corner says **Phone · connected** once the phone gets through.

## Set up (on the PC tracker)
1. **Phone:** hold it close to the 3DS **bottom screen** (the one that says CONTINUE), so that screen fills most of the picture and is sharp. Rest it on something so it stays put.
2. **Box:** drag on the camera picture to draw a box around the bottom screen.
3. **Menu:** go to the title menu. As soon as it reads CONTINUE or NEW GAME, it learns the menu by itself. That first time doesn't count; every reset after it does.

The box and the menu picture are saved, so next time it's ready to go. Draw the box again if the phone moves a lot.

## If it's not counting right
- **Look at READS under the camera.** On the title menu it should show **CONTINUE** highlighted.
  - It reads nothing: move the phone closer, or make the picture sharper.
  - Still can't read it: go to the title menu and press **This is the menu**.
- **Menu words:** if your game says something else (ROM hacks), type its menu words there, separated by commas.
- **Set line:** sets how close the menu picture has to match. Press it while the menu is on screen. Under the menu picture you can see how high the menu and everything else match.
- **Min. time between resets** (6 s) stops it from double-counting.
- **Pause** stops counting, for when you're not resetting.

## Tracker (PC)
- Click the Pokémon name to pick what you're hunting. Type a name or a dex number. Anything not in the list (like ROM hack Pokémon) can be typed in.
- **Set count:** carry over your number from before.
- **Odds:** 1/8192 (Gen 5), 1/2731 (Gen 5 + Shiny Charm), 1/4096, 1/1365, or Custom.
- Keyboard: Space or + adds one, - takes one away.
- **OBS:** add a Browser source with `http://localhost:8080/tracker?overlay` (transparent, just the Pokémon and count), or a Text source reading `count.txt`.

The count is saved in `hunt.json` and the box and menu picture in `detector.json`, so closing the window doesn't lose them.
