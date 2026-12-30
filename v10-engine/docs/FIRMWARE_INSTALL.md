# Putting the firmware on the ESP32 (version 1.4.0)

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
- **1.3.0:** **firmware updates over WiFi** (see "Update over WiFi" below). WiFi is off unless you
  start update mode. Everything else works as in 1.2.0.
- **1.4.0:** a round of trying to break it. **Put this one on before the first 12 V test:** in all
  older versions, turning the speed knob sends the engine to sleep, and if the USB cable goes in
  before the 12 V, START hangs until you pull the plug. What you will notice:
  - **Nothing moves at power-on any more.** The ring breathes: ready. START runs it. To see it find
    the top of cylinder 1, type `home`.
  - **It stops when it slips on every turn** (2 flashes), sees a jam sooner and pushes less hard into it.
  - START pressed while it slows down: it runs on. START held 2 s: sleep, always.
  - Service mode (START held 3 to 10 s while switching on): the ring goes 1 s on, 1 s off, and START
    leaves it. Only typing `dir` reverses the motor now, no longer a long press.
  - New code: **6 flashes** = START button stuck in. START is ignored for 1.5 s after a fault, so you
    can see the code.
  - `burnin` only says PASSED if the engine really ran and never slipped, not even once.
  - `current` goes down to 280 mA, no lower: below that the driver can't hold it in its silent mode.
  - The upload page refuses files that are not this engine's firmware, or older than 1.4.0.

**On engine #1's ESP32 since 2026-12-30** (USB only, no motor yet): 1.4.0 passes the simulator and the PC checks, and it builds for the
ESP32 with no warnings (2026-12-28: Flash 69.6 %, RAM 16.6 %).
If the upload stops with red error text, send me the first red line.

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
   V8 display engine, firmware 1.4.0
   FAULT 4: driver does not answer on UART (no 12 V?)
   ```

   **Fault 4 is correct right now**: the motor driver needs 12 V and there is none.
   (A line with `nvs_open NOT_FOUND` can show up too. Harmless, it just means no saved settings yet.)
3. Click in the monitor, type **`version`** and press **Enter** → it answers `1.4.0`.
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

## Update over WiFi (from 1.3.0 on)

Once an engine has firmware 1.3.0 or newer, the next firmware can go in **without the USB cable**:
from a phone or laptop, through a web page the engine makes itself. Good for an engine that is
already built, or already at the buyer's.

**WiFi is switched off in normal use.** It only comes on in update mode, and in update mode the
motor is off.

### Once per engine: set its update password (needs the USB cable)

1. Serial Monitor open (plug icon). Type **`otapass`** and a password of **8 or more characters,
   no spaces**, for example `otapass blue-engine-07`, and press Enter. It answers `update password saved`.
2. **Write the password on that engine's QC sheet.** It is never shown again.

Use a different password for every engine.

### Make the new firmware file

1. In VS Code, open the new `firmware` folder and click the **✓ tick** in the blue bottom bar ("Build").
   Wait for the green **SUCCESS**. (An engine with 1.4.0 only takes this engine's firmware, 1.4.0 or
   newer. Going back to an older one needs the USB cable.)
2. The file is **`firmware.bin`**, in the folder `firmware\.pio\build\esp32dev`. Copy it to the phone
   or laptop you will use.

### Do the update

1. **Start update mode**, one of two ways:
   - **No PC:** switch the engine off. **Hold START and switch it on. Keep holding for 10 seconds.**
     The ring flashes, then flickers faster, then **stays on: let go.**
   - **With the USB cable:** type **`update`** in the Serial Monitor (the engine must be stopped).
2. The START ring is now **on, with 2 short blinks-off every 2 seconds**. That means update mode.
3. On the phone or laptop, open the WiFi list and join **`V8-ENGINE-xxxx`** (4 letters or numbers at
   the end). The WiFi key is **the update password**. (The phone may say "no internet". That's right:
   stay connected.)
4. Open a browser and go to **`http://192.168.4.1`**
5. It asks for a name and a password: name **`v8`**, password **the update password**.
6. Tap **Choose file**, pick **`firmware.bin`**, tap **Update**. Wait about 1 minute. The ring flickers
   while the file goes in. **Don't switch the engine off.**
7. The page says **Update received**. The engine restarts by itself and the ring breathes: ready.
8. **Leave it on for 1 minute, without pressing START.** The new firmware is "on trial" for the
   first 15 seconds.

**To leave update mode without updating:** press START (or type `exit`). It also leaves by itself
after 10 minutes. Either way WiFi goes off and the engine restarts.

### If something goes wrong

| What you see | What it means / what to do |
|---|---|
| Typing `update` answers `no update password yet` | Set one first: `otapass <8 or more characters>`. Holding START for 10 s on such an engine just starts it normally. |
| The page says **Update FAILED** | The file was not a good `firmware.bin` for this engine (another project's, older than 1.4.0, or damaged on the way). **Nothing was changed.** Try again with the right file. |
| The upload stops half way (WiFi dropped) | Nothing was changed. If the engine's WiFi is still there, join it and start over. If it is gone, the engine has restarted by itself (it does that when an upload goes silent for 5 seconds): start update mode again, step 1. |
| The new firmware crashes or keeps restarting | If that happens in its first 15 seconds, the ESP32 goes back to the **old** firmware by itself at the next restart. (Switched on in the build; still to be seen on a real ESP32: see below.) |
| The engine works but the new firmware is wrong | Update again with a good file, by WiFi or by USB. A USB upload always works and always wins. |
| You forgot the update password | USB cable, Serial Monitor, set a new one with `otapass`. |
| No `V8-ENGINE-xxxx` network shows up | Is the ring on with 2 blinks-off? If it breathes or flashes a number, it is not in update mode: start again from step 1. |

### Joining your own WiFi instead (optional)

If you'd rather not switch the phone to the engine's network: `wifi name <your network>` and
`wifi key <its password>` (USB cable). In update mode the engine then joins that network (ring: 1
blink-off every 2 seconds) and the page is at **`http://v8-engine.local`** or at the address the
Serial Monitor prints. If it can't join within 15 seconds it makes its own network after all.
`wifi clear` forgets the saved network.

### To check on the first real ESP32 (I could only simulate these)

- [x] 1.4.0 builds (checked 2026-12-28: `SUCCESS`, `Flash: 69.6 %` of the 1.25 MB slot, so there is
      room for updates to grow).
- [x] 1.4.0 uploads by USB (`SUCCESS`) and `version` says 1.4.0 (2026-12-30, ESP32 loose, USB only).
- [ ] `update` → the network `V8-ENGINE-xxxx` appears, the page opens, a wrong password is refused.
- [ ] A real update goes through, and `status` right after the restart shows `(new, on trial)`,
      then `new firmware confirmed: it stays` about 15 seconds later.
- [ ] Going back to the old firmware after a crash. Checked in the build (2026-12-04): "rollback" is
      switched on in the ESP32's start-up program and in the firmware, and the firmware's
      "confirm me later" switch is really in the file. Still to see on a real ESP32: `status` shows
      `on trial` after an update. If it never does, tell me.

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
| `status` | mode, speed, fault, run hours, motor direction, driver. The *stall value* is the driver's own guess of how hard the motor has to work (0 = at its limit): write it down once at 20, 40, 70 and 120 RPM on engine #1 |
| `version` | the firmware version |
| `inputs` | 20 s live view: hall sensor (`MAGNET` / `-`), knob (0-100 %), START (`PRESSED` / `-`). Works on USB alone. |
| `run 60` | run at 60 RPM (20 to 120). Holds that speed until you turn the knob |
| `stop` | stop |
| `home` | turn slowly, find the magnet, stop with cylinder 1 at the top (stopped engine only) |
| `sleep` / `wake` | motor off / wake up and find position again |
| `dir` | flip the motor direction (saved, restarts) |
| `current` / `current 300` | show / set the motor strength in mA (280 to 900, saved) |
| `trim 2.5` | move the timing by 2.5 degrees (saved, -45 to 45). Parked: it parks again at the new spot |
| `autosleep 15` | sleep after 15 minutes without touching it (0 = never) |
| `burnin 48` | start the 48-hour test run (`docs/BURN_IN.md`) |
| `clear` | clear a fault and find position again (stopped engine only) |
| `otapass blue-engine-07` | set the update password (8 or more characters, no spaces). `otapass` alone says whether one is set |
| `update` | update mode: motor off, WiFi on, upload page at `http://192.168.4.1`. The engine must be stopped |
| `exit` | leave update mode (WiFi off, restart) |
| `wifi` | what is saved (never shows a password). `wifi name ...`, `wifi key ...`, `wifi clear`: an own network to join, optional |
