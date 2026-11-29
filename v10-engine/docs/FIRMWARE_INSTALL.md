# Putting the firmware on the ESP32 (version 1.2.0)

About **10 minutes**. Same way you did it on 2026-11-19 (Windows + VS Code + PlatformIO), just
with the new files. **No 12 V needed**: the ESP32 runs from the USB cable.

What's new since the version you flashed last time:
- **1.1.0:** faults flash a number on the START ring, the motor runs gentler (400 mA), the `current`
  command, plus the 4 bugs the simulator found.
- **1.1.1:** the **`inputs`** command: a 20-second wiring check for the hall sensor, knob and
  START button that works on USB alone. The console now also shows what you type.
- **1.2.0:** a code review fixed 6 things: `run 60` now really holds 60 RPM until you turn the knob
  (the knob used to take over instantly); `trim` takes effect right away; typed commands can't
  pull the engine out of a fault by accident; the START ring dims while the engine slows down, so
  you see your press was noticed; the old cylinder-light code is switched off (the board has no
  lights), which also removes a 5-second wait in service mode; `status` shows the motor current.

---

## 1. Get the new files

1. On the computer, open this link (you need to be signed in to GitHub in the browser):
   **https://github.com/LM101713/Claude-Models/archive/refs/heads/claude/v10-engine-display-model-4r6gjr.zip**
2. It downloads a ZIP. Right-click it → **Extract All** → Extract.
3. Inside, find the folder **`v10-engine`**, and inside that the folder **`firmware`**.
   (The `firmware` folder has a file called `platformio.ini` in it. That's how you know it's the right one.)

Use this fresh folder, not the old one from last time.

## 2. Open it in VS Code

1. Open **VS Code**.
2. **File → Open Folder…** → pick the **`firmware`** folder from step 1.3 → **Select Folder**.
3. If it asks "Do you trust the authors?": **Yes**.
4. Wait until PlatformIO is done loading (the bottom bar stops spinning; the first time it can
   take a few minutes, it downloads the libraries again).

## 3. Upload

1. **12 V adapter unplugged.** ESP32 can be on the board or loose, either is fine.
2. Plug the ESP32 into the computer with the **USB cable**. A small red light on the ESP32 comes on.
3. In the **blue bar at the very bottom** of VS Code, click the **→ arrow** ("Upload").
4. Wait. You'll see it build, then `Connecting....`, then `Writing at ... (10 %)` up to 100 %.
5. It ends with a green **SUCCESS**. Done.

## 4. Check it worked

1. In the same blue bottom bar, click the **plug icon** ("Serial Monitor").
2. Press the little **EN** button on the ESP32 (it restarts). You should see:

   ```
   V8 display engine, firmware 1.2.0
   FAULT 4: driver does not answer on UART (no 12 V?)
   ```

   **Fault 4 is correct right now**: the motor driver needs 12 V and there is none.
   (A line with `nvs_open NOT_FOUND` can show up too. Harmless, it just means no saved settings yet.)
3. Click in the monitor, type **`version`** and press **Enter** → it answers `1.2.0`.
4. Type **`current`** and press **Enter** → it answers `motor current 400 mA`.

All three right? **Firmware done.** Close the monitor (trash-can icon on the terminal) before you
upload again or unplug.

---

## If something goes wrong

| What you see | What to do |
|---|---|
| Stuck at `Connecting........_____` and then an error | Click Upload again, and this time **hold the BOOT button** on the ESP32 while it says `Connecting`. Let go when it says `Writing`. |
| `Could not open port` / `Access is denied` | The Serial Monitor is still open and holding the port. Close it (trash-can icon), then Upload. |
| No COM port at all / "no device found" | Try a different USB cable: some cables only charge and carry no data. Still nothing? Install the **"CP210x Universal Windows Driver"** from Silicon Labs, unplug and plug back in. |
| Red error text while building, before `Connecting` | Take a photo of the **first** red line and send it to me. |
| Monitor shows rubbish characters like `�x�` | The speed is wrong. It should say `115200` in the monitor; the `platformio.ini` sets this, so check you opened the `firmware` folder and not a different one. |
| `Could not install package ... Adafruit NeoPixel` with `No such file or directory` | The folder path is too long for Windows (happened 2026-11-29). Copy the `firmware` folder to **`C:\fw`**, delete the `.pio` folder inside it, and upload from there. |
| `pio` is not recognized | Use its full address: `C:\Users\<you>\.platformio\penv\Scripts\pio.exe run -t upload` (the VS Code terminal knows `pio`; a plain PowerShell window doesn't). |
| The banner says `firmware 1.0` or an old number | You uploaded the old folder. Open the new one from step 1. |

### Plan B: Arduino IDE

Only if PlatformIO won't work at all:
1. Arduino IDE 2 → **Boards Manager** → "esp32 by Espressif Systems" → version **2.0.17** exactly.
2. **Library Manager**: FastAccelStepper **1.3.4**, TMCStepper **0.7.3**, Adafruit NeoPixel **1.15.5**.
3. Open `firmware/v10_engine/v10_engine.ino`, board **"ESP32 Dev Module"**, pick the COM port, Upload.
4. Serial Monitor at **115200**, line ending **"Newline"**.

---

## Things to know

- Your settings (motor direction, current, timing trim, run hours) are stored inside the ESP32 and
  **stay** when you upload new firmware.
- You can leave USB plugged in while the 12 V is on: the board is built for that (diode D3).
  That's how you type commands while the engine runs.
- Next: the wiring and the first power-up, `docs/WIRING_GUIDE.md`.

## All the console commands

Type them in the Serial Monitor, then Enter. `help` lists them too.

| Command | What it does |
|---|---|
| `status` | mode, speed, fault, run hours, motor direction, driver |
| `version` | the firmware version |
| `inputs` | 20 s live view: hall sensor (`MAGNET` / `-`), knob (0-100 %), START (`PRESSED` / `-`). Works on USB alone. |
| `run 60` | run at 60 RPM (20 to 120). Holds that speed until you turn the knob |
| `stop` | stop |
| `sleep` / `wake` | motor off / wake up and find position again |
| `dir` | flip the motor direction (saved, restarts) |
| `current` / `current 300` | show / set the motor strength in mA (200 to 900, saved) |
| `trim 2.5` | move the timing by 2.5 degrees (saved, -45 to 45). Parked: it parks again at the new spot |
| `autosleep 15` | sleep after 15 minutes without touching it (0 = never) |
| `burnin 48` | start the 48-hour test run |
| `clear` | clear a fault and find position again |
