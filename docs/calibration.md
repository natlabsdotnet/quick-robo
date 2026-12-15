# Rocky: calibration and first steps

These steps take the wired electronics ([electronics](electronics.md)) to a walking robot. In total they take about an hour, most of it the 18 servos.

**What you need:**
- the protractor, [`img/protractor.pdf`](img/protractor.pdf), printed at 100 % (check its 100 mm bar);
- masking tape and a pen, to name the servos;
- a box about 12 cm tall for the body to sit on with its feet free;
- a plumb line (a thread with a nut on it) or a set square;
- the multimeter.

Every command below goes into the Serial Monitor, or the [Wi-Fi console](#the-wi-fi-console). `h` lists them all, and `st` says what the robot is doing and why.

## Flash the firmware
1. **Arduino IDE 2:**
   - In Boards Manager, install "esp32 by Espressif Systems". The firmware is built and checked on 4.0.0.
   - No libraries are needed.
2. **Tools menu:**
   - **Board:** "ESP32S3 Dev Module".
   - **Port:** the ESP32's USB port marked UART (or COM). If you use the one marked USB instead, also set "USB CDC On Boot: Enabled".
   - **"Erase All Flash Before Sketch Upload": Disabled.** The calibration lives in flash.
3. **Upload:**
   - Pull the 5 V jumper first (USB is in).
   - Open `firmware/rocky/rocky.ino` and press Upload.
4. **Serial Monitor:** 115200 baud, "New Line".
   - The robot prints its name and its status.
   - Nothing moves until you ask.

## 1. First checks
- **`st`:** the mode, the battery, the sensors, the receiver, the boards and their clocks, and Wi-Fi.
- **`scan`:** expect `0x40 (front board) 0x41 (rear board) 0x70 (all-call, not a board)`.
  - A board is missing: check its VCC (3V3), GND, SDA (GPIO 8) and SCL (GPIO 9), and the rear board's A0 bridge.

## 2. The boards' clocks (5 minutes)
Each PCA9685's clock runs a few percent off, and every pulse it sends is off by the same amount. At 1.6 Hz, an uncalibrated clock halves the walking speed (the [reality check](reality-check.md)).
1. Run a jumper from the front board's channel 15 PWM pin (the signal row, never V+) to GPIO 4.
2. Type `cal 0`. It measures the frame, works out the clock and saves it. It then measures again: 1500 µs should come out within a few µs.
3. Move the jumper to the rear board's channel 15. Type `cal 1`.
4. Remove the jumper. `osc` shows both clocks.

The servo boards don't need servo power for this.

## 3. Each servo on the bench (about a minute each)
Do this before assembly. Two points per servo (45° each way) give its direction and its scale on each side. That roughly halves a standing femur's heat and stops the tibias hunting.
1. **Name every servo for its place,** with tape and a pen: LF.c, LF.f, LF.t … RR.t (table in [electronics](electronics.md#signals)).
   - The numbers belong to the place, so a servo moved or swapped later is measured again.
   - Screen them as you go ([bench test 2](reality-check.md#bench-tests-what-no-simulation-can-settle)): reject gritty, clicking or jittery ones.
2. **Power and plug in:**
   - Plug the servo into its channel: its hub's column, or the PCA9685's own servo header.
   - Using the board's header, feed that board's V+ terminal from a buck for now, one servo at a time. The terminal goes back to empty when the hubs go in.
3. **`servo LF.c`:** the servo goes to 1500 µs. Pierce the protractor's centre, slip it over the spline, push a stock horn on, and turn the paper until 0 lines up with the horn.
4. **Find 45° clockwise,** looking down at the horn:
   - Move the horn with `+` and `-` (10 µs), `++` and `--` (50 µs), or `us 1000`.
   - When it points at "45 cw", type **`cw`**.
5. **Find 45° counter-clockwise** the same way, and type **`ccw`**.
   - It saves both and prints the µs per degree: MG996Rs come out around 10-12.
   - It refuses a pair that doesn't make sense (each 250-900 µs from 1500, on opposite sides). Measure again if so.
6. **`done`,** or straight on to the next: `servo LF.f`. The last one goes limp.

A servo that was never measured uses 1000 / 2000 µs for 45° clockwise / counter-clockwise.

## 4. Horns on (during assembly)
This replaces the servo tester in [the assembly order](hexapod-cad.md#assembly-order).
1. With servo power on, type `fit LF` (one leg) or `fit` (all 18). Each servo goes to 1500 µs, one at a time.
2. Put the horns on at the standing pose, on the closest spline step:
   - the coxa straight out;
   - the femur up 30°;
   - the tibia straight down.

   Looking at the horn, its flats sit 30° clockwise from the servo's length at the hip, 15° at the knee, and along it at the coxa. The pictures are in [building a leg](assembly.md).
3. Type `fit off` when done.

## 5. The receiver (10 minutes)
1. **Bind** the FS-R6B to the transmitter (its bind plug, as usual). The firmware assumes mode 2: the throttle on the left stick.
2. **Check each channel with `rc live`.** It shows all six widths five times a second; any command stops it. Then push each control:

   | Push | Should | If not |
   |---|---|---|
   | Right stick right | CH1 above 1500 | `rc rev 1` |
   | Right stick forward | CH2 above 1500 | `rc rev 2` |
   | Throttle up | CH3 toward 2000 | `rc rev 3` |
   | Left stick right | CH4 above 1500 | `rc rev 4` |
   | CH5 to "stand" | CH5 above 1700 | `rc rev 5` |

3. **Centre the sticks:** with both sticks let go, type `rc centre`. It saves CH1, CH2 and CH4's centres.
4. **Test a lost link:** with `rc live` running, switch the transmitter off.
   - **"LOST" within a quarter of a second:** the firmware's failsafe works as is. A robot that was being driven stops at once and sits after 1.5 s. It won't stand on the receiver again until CH5 has been at sit. A `stand` typed on the laptop takes over from a transmitter that stays off.
   - **The widths keep coming:** the R6B holds its last pulses, so the firmware can't tell, and a walking robot would keep walking. Note it and don't drive near an edge; the firmware needs another check before the event.

**The controls (mode 2):**
- **Right stick:** walk (forward and sideways).
- **Left stick sideways:** turn.
- **Throttle:** body height, 80-125 mm.
- **CH5:** sit / stand.
  - It arms only once it has been seen at sit, so the robot never jumps up at power-on.
  - After the robot sits by itself (40 s idle), any stick wakes it.
- **CH6 knob, in four zones:** show mode, ripple, tripod, fast tripod.
  - **Show mode:** the sticks tilt and turn the body.
  - **Gestures** (in show mode): push a stick to its end and hold 0.8 s.
    - right stick left: wave;
    - right stick right: wave with the right leg;
    - right stick forward: hello;
    - right stick back: bounce;
    - left stick either way: look.

## 6. Trims (on the box, 15 minutes)
The printed horns go on in 7.2° steps, so each joint is up to 3.6° off. A trim of up to ±10° takes it out.
1. Put the assembled robot on the box with its feet free, and power on.
2. Type `trim`. Every leg goes to the standing pose, one servo at a time.
3. For each joint, type `trim LF.f`, then `+` and `-` (0.5°) or `++` and `--` (2°) until it is right:
   - **Coxa:** the leg points along its mount: the middle legs square to the body, the front and rear legs at 45°.
   - **Femur:** the knee (the tibia servo's axis) is 40 mm above the femur servo's axis.
   - **Tibia:** the tip hangs straight under the knee (the plumb line).
4. Trims save as you go. `x` turns every servo off.
5. **Back up the calibration:** type `cal show` and save its 18 lines in a text file. If the flash is ever erased, paste them back in; each is a `cal set` command.

## 7. First stand and walk
1. Put the robot on the floor, sitting on its battery, with room around it.
   - The battery should read above 11.5 V.
   - The receiver can be off for the first try.
2. **`stand`:** the servos come on one at a time, then the body rises. It takes about 5 s.
3. **Walk a little:** `walk 0.3 0 0 3` (forward at 30 % for 3 s), then `walk 0 0 0.5 3` (turn left). `stop` stops; `sit` sits it down.
4. **The bench tests on the robot** ([reality check](reality-check.md#bench-tests-what-no-simulation-can-settle)):
   - **7:** stand 5 minutes, listening for buzz and feeling the femurs.
   - **8:** walk 3 minutes in tripod: `gait tripod`, then the sticks (or `walk 1 0 0 10`, again and again). Watch `temp`.
5. **Then the transmitter:** CH5 to sit (arms), CH5 to stand, and drive.

The firmware keeps itself safe:
- It sits down by itself after 40 s idle, at 50 °C, and at 10.3 V.
- It won't stand while a board is missing, the servos are hot, the battery is low, or the receiver was lost.
- `st` always says which.

**Other commands:**
- `gait wave|ripple|tripod|fast`
- `height 110`
- `emote wave|wave-r|hello|bounce|look|wiggle`
- `mood happy|curious|sad|angry|neutral`
- `pose 0.5 0 0` (show mode from the console; `show off` ends it)

## The Wi-Fi console
Rocky makes its own network, "Rocky". The laptop joins it and sends the same commands over UDP (port 4210), and the voice will use the same link.
- `python3 firmware/rocky_udp.py` lets you type commands.
- `python3 firmware/rocky_udp.py emote wave` sends one command.
- **Change the password** (`WIFI_AP_PASS` in `firmware/rocky/config.h`) before the event. The default one is in this public repo.
- **To use a phone hotspot instead,** set `WIFI_STA_SSID` and `WIFI_STA_PASS`, then run `rocky_udp.py --host rocky.local` (or the IP that `wifi` prints).

## If something is off

| It says or does | Do |
|---|---|
| "Won't stand: a servo board isn't answering" (red blink) | `scan`; check the I2C wires. It retries every second |
| "servos too hot" | Wait: it stands again below 45 °C. `temp` shows them |
| "battery low" | Charge or swap. It stays down until the pack reads 11.0 V |
| "resting the servos (no temperature sensors)" | `rescan`, or wait: 60 s of use per 5 minutes without sensors |
| "receiver signal lost" | Transmitter on, CH5 to sit, then stand. Or type `stand` on the laptop to drive without it |
| A servo hums at rest | Check its trim, then its calibration (`servo LF.f` on the bench) |
| A leg moves the wrong way | Its calibration: `cw` and `ccw` measured looking at the horn |
| Jerky walking | `st`: frames should read 50 Hz and both clocks calibrated |
