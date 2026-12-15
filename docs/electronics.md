# Rocky: electronics and wiring

This covers everything inside the shell. It can all be wired and tested on the bench while the body prints. The [calibration guide](calibration.md) takes over from there. The firmware is [`firmware/rocky/`](../firmware/rocky/), and `design/rocky_wiring.py` draws the two diagrams.

![Rocky: power](img/rocky-power.png)

![Rocky: signals](img/rocky-signals.png)

## No IMU
Rocky doesn't need one:
- Every gait keeps at least three feet down (wave five, ripple four, tripod three), and the tests keep the body's centre at least 50 mm inside them, so it can't tip on a flat floor.
- The firmware places the feet open loop, like most hobby hexapods.

An MPU-6050 (about ₹150) can come later, on the same I2C wires (address 0x68), to level the body on a slope or notice a fall. Nothing in the firmware depends on it.

## Parts

| Part | Qty | Where it goes |
|---|---|---|
| 3S LiPo 2200 mAh, XT60 (or the ATX bench supply) | 1 | Strapped under the bottom plate |
| 25 A blade fuse in its holder | 1 | Between the XT60 and the splice, on the robot side |
| "300 W 20 A" CC/CV buck | 2 | On edge in the middle of the deck. One is FRONT, one is REAR |
| MP1584 mini buck | 1 | Deck, right front |
| PCA9685 board | 2 | Deck: front (0x40) and rear (0x41, A0 bridged) |
| Servo hub: perfboard, 3 × 9 header pins, 3 × 1000 µF | 2 | Not decided yet ([below](#where-the-hubs-go-open)) |
| ESP32-S3-DevKitC-1 | 1 | Deck, left side |
| FlySky FS-R6B | 1 | Deck, right side |
| DS18B20 | 3 | Taped to the LM, RM and one front femur servo |
| 4.7 kΩ resistor | 2 | Sensor pull-up; top of the battery divider |
| 1 kΩ resistor | 1 | Bottom of the battery divider |
| 2.2 kΩ + 3.3 kΩ resistors | 6 + 6 | Only if the receiver's pulses turn out to be 5 V |
| 470 µF capacitor | 1 | Across the MP1584's output |
| 40 mm 5 V fans (optional) | 2 | 5 V from the MP1584 |
| 14 AWG pair, 18 AWG pairs, Dupont jumpers | | Battery to bucks; bucks to hubs; signals |

## Power
**The chain:**
- The battery goes through the XT60, then the 25 A fuse, then a splice.
- The splice splits into three branches: the front buck, the rear buck and the MP1584.
- Use 14 AWG up to the bucks. The MP1584 draws under 0.3 A at 12 V, so a thin pair is fine for it.
- Splice by soldering the three + wires together, then the three −, and heat-shrink both.

**Grounds:** all three converters are non-isolated, so their IN− and OUT− are the battery's −. That is the only place where servo ground and logic ground meet.

### Set the converters first
Connect the battery (or the bench supply), with nothing on any output:
1. **Each 20 A buck:**
   - With the meter on OUT, turn the voltage pot to 6.0 V.
   - Turn the current pot to its maximum. On most boards that is clockwise; it is a multi-turn pot, so keep going until it clicks.
   - Label the bucks FRONT and REAR.
2. **The MP1584:** set its pot to 5.0 V. Many arrive set higher, and the receiver is rated for 4.0-6.5 V.
3. Unplug, and check all three again after the first session. Pots drift when a board gets knocked.

### The servo hubs
Servo power never goes through the PCA9685s. Each buck feeds a hub, and nine servos plug into each hub. Nine servos peak at 13-15 A (the reality check's figure for a side), far beyond a PCA9685's thin V+ traces.

**Building a hub** (front and rear are the same):
- **Pins:** three rows of 9 male header pins on perfboard: signal, +6 V, ground. A servo plug sits across one column: orange on signal, red on +, brown on ground.
  - Cut the board down to the pins, about 35 × 25 mm. The full 7 × 9 cm won't fit.
- **Rails:** solder bare 18 AWG along the underside of the +6 V row and of the ground row.
  - Solder the buck's 18 AWG pair to the rails.
  - Fit 3 × 1000 µF across the rails, stripe to ground.
- **Signals:** cut a female-to-female jumper in half for each column.
  - Solder its cut end under the signal pin.
  - Push its female end onto that channel's PWM pin on the PCA9685 (the signal row of the board's servo headers).
  - Label the columns with their channels: 0 1 2, 4 5 6, 8 9 10.
- **No ground jumper.** Don't run a wire from a PCA9685 GND pin to a hub's ground rail. This corrects the bench notes of 2026-12-13.
  - Such a wire is a second ground path, so part of the servo current (up to about an amp) would flow through the thin logic wires and the ESP32.
  - Many CC/CV bucks put their current-sense resistor in the − line; that wire would bypass it.
  - The grounds already meet through the bucks.
- **Meter each hub before any servo goes on:**
  - First no short between the rails.
  - Then, powered, 6.0 V on every column's + and − pins.
  - A black wire that slips out of a buck's OUT− leaves that hub with no ground, so check the screw terminals are tight.

| Hub | Fed by | Servos | Its PCA9685 |
|---|---|---|---|
| Front | the FRONT buck | LF, RF, LM | 0x40 |
| Rear | the REAR buck | LR, RR, RM | 0x41 |

The PCA9685s' own V+ screw terminals stay empty.

### The 5 V side
**What the MP1584's output feeds:**
- **The ESP32's 5V pin**, through a Dupont jumper you can pull.
- **The receiver:** its BAT port's + and − (or any channel's: they are common inside).
- **The fans**, if fitted.
- **The 470 µF** goes across its output, stripe to −.

**The USB rule.** Never have the USB cable in while the 5 V jumper is on: the board's 5V pin and the USB 5 V would feed each other.
- When USB goes in, pull the jumper. The ESP32 then runs from USB, and the receiver keeps its 5 V from the MP1584.
- Alternatively, put a 1N5819 diode in that wire (stripe toward the ESP32) and leave it in.

### Bench supply
The ATX supply (12 V rail into the XT60) works in place of the LiPo for everything on the bench. The firmware reads it as a nearly full battery.

**Unplug the XT60 after every session.** The bucks drain the pack even with nothing moving, and a 3S pack left to drop below 9 V (3 V a cell) is ruined.

## Signals
Every signal goes to the ESP32-S3-DevKitC-1's left header (J1). On the v1.1 board the RGB LED moved from GPIO 48 to 38: if the LED stays dark, set `PIN_LED` to 38 in `config.h`.

| GPIO | Goes to | Notes |
|---|---|---|
| 8 | PCA9685 SDA | Both boards, chained |
| 9 | PCA9685 SCL | Both boards, chained |
| 4 | A board's channel 15 PWM pin | Only during clock calibration (`cal 0`, `cal 1`), then removed |
| 5, 6, 7, 15, 16, 17 | Receiver CH1-CH6 | Measure the receiver's level first ([below](#the-receivers-signal-level-measure-first)) |
| 18 | DS18B20 DQ | 4.7 kΩ from here to 3V3 |
| 10 | Battery divider | 4.7 kΩ from battery +, 1 kΩ to GND |
| 48 (38 on v1.1) | The board's RGB LED | On the board |
| 3V3 | PCA9685 VCC (both), DS18B20 VDD, the pull-up | J1 has two 3V3 pins. Never to a PCA9685's V+ |
| 5V | MP1584 OUT+, through the jumper | |
| GND | The MP1584's OUT−, the I2C chain, the sensors, the divider | J1 has one GND pin; the right header (J3) has three more |

**The servo channels.** Channels 3, 7 and 11-14 are free on both boards; 15 is kept for the clock check.

| Board | 0 | 1 | 2 | 4 | 5 | 6 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|
| Front, 0x40 | LF.c | LF.f | LF.t | RF.c | RF.f | RF.t | LM.c | LM.f | LM.t |
| Rear, 0x41 | LR.c | LR.f | LR.t | RR.c | RR.f | RR.t | RM.c | RM.f | RM.t |

Servo names: LF is left front, LM left middle, LR left rear, and the same for R; .c is the coxa, .f the femur, .t the tibia.

### The I2C chain
Each PCA9685 has the same 6-pin header at both ends: GND, OE, SCL, SDA, VCC, V+.
- Four wires (GND, SCL, SDA, VCC) run from the ESP32 to one end of the front board.
- Four more run from the front board's other end to the rear board.
- Bridge the rear board's A0 pads with solder, so it answers at 0x41.
- OE and V+ stay empty on both boards.
- Keep these wires short and away from the servo power pairs.

### The receiver's signal level (measure first)
The FS-R6B's signal level isn't published. 3.3 V pulses are fine for the ESP32-S3; 5 V pulses would damage it over time. Before any channel goes to the ESP32:
1. Power the receiver with 5 V from the MP1584. Switch the transmitter on and push the throttle all the way up.
2. Put the meter on DC volts between CH3's signal pin and −.
3. Read it:
   - **0.40 V or less:** 3.3 V pulses. Wire the six lines straight to their pins.
   - **0.50 V or more:** 5 V pulses. Each line goes through 2.2 kΩ to its pin, with 3.3 kΩ from the pin to GND (the signals diagram). This turns 5 V into 3.0 V.
   - **In between:** wire CH3 alone to GPIO 7 through a 4.7 kΩ resistor; that is safe for a test at either level. `rc` then shows CH3's width and the frame time. The pulse height is the reading × frame ÷ width: for example, 0.44 V × 15 ms ÷ 2.0 ms = 3.3 V. About 3.3 V: wire straight. About 5 V: use the dividers.

**Why this works:** the meter shows the average, and a 2 ms pulse every 18-22 ms averages about a tenth of its height.

### Temperature sensors
- **Wiring:** three DS18B20s in parallel on one line: all GNDs together, all DQs together, all VDDs together. One 4.7 kΩ goes from DQ to 3V3 at the ESP32's end.
- **Placement:** tape each one flat against its servo's case: the LM femur, the RM femur and one front femur (they run hottest). Run the wires along the legs with the servo leads.
- **The firmware:** it sits the robot down at 50 °C and lets it stand again below 45 °C. It uses the hottest sensor, so it needn't know which is which.
  - To label them anyway: `temp` lists their IDs. Warm one in your fingers and see which one climbs.
- **With no sensors**, the firmware allows only 60 s of standing or walking, earned back at a fifth of the time spent sitting.

### Battery divider
- 4.7 kΩ goes from battery + (after the fuse) to GPIO 10, and 1 kΩ from GPIO 10 to GND. A full 12.6 V reads 2.21 V at the pin.
- Check it with `vbat` against the meter. Then type the meter's reading, for example `vbat 12.18`, and the firmware corrects itself and saves it.
- **What it controls:**
  - warns below 10.8 V;
  - won't stand below 10.6 V;
  - sits at 10.3 V;
  - stays down until the pack reads 11.0 V again (charged or swapped).
- On USB alone it reads no battery and ignores all of this.

### The LED

| Colour | Meaning |
|---|---|
| Dim green | Sitting, ready |
| Blue blink | Receiver linked but not armed: put CH5 to sit once |
| Yellow | Standing up or sitting down |
| Green | Standing |
| Cyan | Walking |
| Purple | Show mode |
| White | Manual (bench poses) |
| White blink | Bench pulses (`servo`, `fit`) |
| Orange blink | Hot (45 °C) or battery low (10.8 V) |
| Yellow blink | Receiver lost while driving: it stops, and sits after 1.5 s |
| Red | Won't stand: `st` says why |
| Red blink | A servo board isn't answering |

## On the deck
Placement follows the CAD:
- the bucks on edge in the middle, heatsinks up;
- the front PCA9685 at the front and the rear one at the rear;
- the ESP32 along the left side and the receiver along the right;
- the MP1584 at the right front.

Zip-tie everything to the deck grid.

**Access:** with the shell on, use the Wi-Fi console ([calibration](calibration.md#the-wi-fi-console)). USB needs the shell off.

### Where the hubs go (open)
The deck's top is full in the CAD. The likely place is under the deck, in the 25 mm between the top plate and the deck, beside the coxa servos, where the servo leads arrive anyway. Sketch where you'd put them, with the cable runs, and the CAD can check it.

## Bring-up order
Each step is checked before the next one adds anything.
1. **Converters:** set the two bucks to 6.0 V and the MP1584 to 5.0 V, with nothing on their outputs.
2. **Hubs:** meter them (no short, then 6.0 V) with no servos plugged in.
3. **ESP32 alone, on USB** (5 V jumper out):
   - Flash it ([calibration](calibration.md#flash-the-firmware)).
   - `st` says both boards are MISSING; that's expected.
4. **PCA9685s:** the I2C chain, VCC from 3V3.
   - Reset the ESP32: no "didn't answer" line.
   - `scan` lists 0x40 (front board), 0x41 (rear board) and 0x70 (all-call).
5. **Receiver:**
   - Measure its level first.
   - Then wire the six lines, and run `rc live` while you move every stick and knob.
6. **Sensors:** `temp` lists three IDs and temperatures.
7. **Battery divider:** on the battery or the bench supply, `vbat`, then correct it with the meter's reading.
8. **Clock calibration,** then **the servos one at a time:** [calibration](calibration.md).
9. Unplug the XT60.
