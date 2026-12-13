# Reality check: will the simulation hold in real life?

2026-12-11. The founder asked: "are you completely sure the simulation that you run will stand irl too? did you take EVERY thing into consideration that will happen irl and ran the simulation based on that?"

**Short answer: no.** No simulation captures everything, and the first one ([simulation](simulation.md)) left out things that matter. So we checked it three ways:
- researched real measurements of the parts;
- had the code audited by a reviewer who had not seen our conclusions;
- built a second, "realistic" model with what was missing, and re-ran both robots in about 400 runs (`sim/reality.py`, results in `out/reality/`).

## What we found

1. **The verdict holds, more strongly.**
   - The hexapod is smoother than the quadruped in all 72 comparisons (36 conditions × 2 speed pairs).
   - With realistic parts, the quadruped's open-loop trot stops making progress (−3 to +4 cm/s across five seeds). None of 72 tuned trot gaits reached 12 cm/s.
   - The hexapod still walks 10-17 cm/s.
2. **The real hexapod will twitch more than the first simulation showed.**
   - Analog MG996Rs kick their motors in 20 ms pulses.
   - Visible body tremor comes out at 0.6-1.0°, against ~0.1° in the first study. Body rock is 0.7-1.0°.
   - Expect a 50 Hz hum you can hear.
3. **Heat is the real risk, and the first simulation ignored it.**
   - Each femur servo turns ~4-5 W into heat while walking, and up to ~7 W while standing: the six feet fight each other through calibration error.
   - The model reaches 55 °C on the servo case (or 100 °C in the winding) after ~3-5 minutes of continuous use: 1-6 minutes across the cooling brackets.
   - Hobbyists report MG996Rs overheating after 15-20 minutes of holding a pose, so the model is probably pessimistic.
   - The conclusion is the same either way: the robot cannot stand or walk non-stop at the event. It must sit, leg servos off, between short demos.
4. **The XL4016 bucks are undersized.** The realistic hexapod pulls 13-15 A peaks per side. An XL4016 collapses near 9 A, so the rail dips to 3.6-4 V, low enough to reset servos. 20 A modules hold 6.0 V.
5. **Calibration matters.**
   - Uncalibrated PCA9685 clocks halve the hexapod's speed at 1.6 Hz.
   - Per-servo calibration error is what makes it hot and buzzy when standing: two-point calibration cuts a standing femur from 6.9 to 3.8 W.


## What the first study left out

| | First study | What the research found | Realistic model |
|---|---|---|---|
| **How an MG996R drives its motor** | a digital servo, updating its drive 200 times a second | Teardowns of MG995/MG996R clones find the analog AA51880 chip. It gives the motor one stretched, full-voltage pulse per 20 ms input pulse and lets it coast in between. "Digital" is marketing on most units [1][2][3] | one pulse per frame, its length growing with the error (full frame at 5°, at least 3 ms); bracket: a softer stretcher (8°, 1 ms) |
| **Speed and torque** | 0.14 s/60°; typical unit at 85 % of 11 kg·cm | Listings give 0.17-0.20 s at 6 V [4]. Buyer bench tests: about 10 kg·cm at 6.5 V; weak clones 7-8 [5][6] | 0.17 s, 86 % (9.5 kg·cm) |
| **Heat** | not modelled | MG996Rs overheat, smoke and burn out in hexapods and arms; holding a pose for 15-20 minutes is enough. The driver transistors often die first [7][8][9]. A pulsed drive turns roughly load × V²/R into heat, 3-4 times what a smooth current would | two-node heat model per servo (winding, case); hot copper and magnets weaken the servo; cooling bracketed from 20-22 mm motor datasheets [10][11] |
| **Mass** | design targets 2.05 kg (hexapod), 1.56 kg (quadruped) | Itemised budget: about 2.45 and 1.84 kg (+20 %). Horns, bearings, ~150 screws and inserts, XL4016 heatsinks (44-49 g each) | ×1.2 (bracket ×1.0-1.3) |
| **Calibration** | every servo perfect | Horns only seat in 14.4° steps; travel per µs varies ±10 % between units [3]. Trimming by eye leaves about 1° | 1° offset and 5 % gain error per servo, random |
| **PCA9685 clock** | exact | The internal oscillator runs 23-27 MHz; boards measured +4 % and +8 % fast, i.e. 6-10° off at the centre until calibrated [12][13] | calibrated (±0.3 % per board); variant: not calibrated |
| **Buck converters** | 12 A hard limit per XL4016 | The XL4016's switch limit is 10 A typical, so the output collapses near 9 A. "12 A peak" is a module-listing claim. About 5 A continuously without a fan [14][15] | 9 A limit; variant: 20 A modules |
| **Wiring** | none | A 30 cm 26 AWG servo lead plus crimps is about 0.11 Ω; servo power through a PCA9685 board adds about 0.05 Ω (its FET and traces) [16][17] | 0.11 Ω per lead, 0.02 Ω bus; variant through the boards |
| **Flex in printed parts** | rigid beyond gear slack | Gear train, spline, horn and PLA brackets: roughly 10-30 N·m/rad (code audit) | 30 N·m/rad in series with every joint (bracket 15-100) |
| **Gear friction** | constant 0.06 N·m | rises with the load; back-driving a loaded gear train takes real torque | +25 % of the torque through the gears while the motor coasts (bracket 0-40 %) |
| **What the event needs** | straight walking, standing | turning, walking sideways, standing up from the floor, cables, mats, uneven or slippery floors | all added |
| **Measures** | shake 8-80 Hz | Analog servos hum at the frame rate (heard and felt, not seen). Two bugs: spectral leakage at 1.0, 1.5 and 2.5 Hz; "load" read the instantaneous drive pulses | tremor 3-20 Hz (visible) and hum 35-120 Hz (audible) apart; whole gait cycles; load averaged over a 20 ms frame |

The audit also found two more bugs, both now fixed:
- servos switched off ("relaxed") were still counted as drawing current and buzzing;
- torque did not fall to zero as the rail voltage did.

With every new option off, the model reproduces the first study's trajectories to 4·10⁻⁸. The one exception is the relaxed-servo run, where the bug fix applies.

## Results (`out/reality/report.md` has every number)

### The first study's model against the realistic one

| Typical walk | Model | Speed (sim / commanded) | Rock | Visible tremor | Hottest servo | Rail dips to |
|---|---|---|---|---|---|---|
| Hexapod tripod 1.2 Hz | first study | 11.4 / 12.0 cm/s | 0.15° | 0.09° | femur 4.1 W | 6.0 V |
| | **realistic** | 10.6 / 12.0 cm/s | 0.69° | 0.61° | femur 5.3 W | 4.0 V |
| Hexapod tripod 1.6 Hz | first study | 15.0 / 16.0 cm/s | 0.16° | 0.12° | femur 4.6 W | 6.0 V |
| | **realistic** | 13.9 / 16.0 cm/s | 0.95° | 0.99° | femur 4.8 W | 3.6 V |
| Quadruped trot 1.5 Hz | first study | 11.3 / 11.5 cm/s | 0.84° | 0.60° | hip pitch 3.9 W | 6.0 V |
| | **realistic** | **−2.2** / 11.5 cm/s | 3.56° | 1.73° | hip pitch 4.8 W | 5.1 V |
| Quadruped trot 2.0 Hz | first study | 19.3 / 18.5 cm/s | 0.66° | 0.68° | hip pitch 4.1 W | 6.0 V |
| | **realistic** | **3.0** / 18.5 cm/s | 3.03° | 2.09° | hip pitch 5.2 W | 4.9 V |

*Rock* is the body's roll and pitch RMS, gait motion included. *Tremor* is the same between 3 and 20 Hz: the twitching you see. Across five random seeds the realistic hexapod at 1.6 Hz walks 13.9-17.1 cm/s, and the quadruped at 2.0 Hz −3.0 to +1.5 cm/s. Differences smaller than that are noise.

### One change at a time

![rock](../out/reality/robustness_rock.png)

![tremor](../out/reality/robustness_tremor.png)

Each row changes one thing in the realistic model: servo type, mass, flex, calibration, power, gear friction, rotor inertia, floors, terrain, centre of mass, simulation settings, random seeds, mixed servo batches. The hexapod stays left (smoother) in every row. What moves it most:
- **Uncalibrated PCA9685 clocks** are the worst single change: the hexapod at 1.6 Hz drops to 7 cm/s and rocks 1.3°.
- **Calibration:**
  - perfect calibration: 16.8 cm/s, 0.69° rock;
  - two-point calibration of every servo comes close: 16.3 cm/s, 0.70°.
- **100 Hz frames:** analog servos pulse twice as often; tremor falls by a third to two fifths, with the same speed and heat.
- **20 kg servos on the femurs:** tremor drops 50-64 %.
- **A digital MG996R** (the first study's assumption): tremor drops two thirds. Most units sold are analog, so don't count on it.

### Heat

![heat](../out/reality/heat.png)

![minutes](../out/reality/heat_minutes.png)

Heat comes from the femur servos on the hexapod, and from the hip pitch (walking) and knee (standing) on the quadruped.

Minutes of continuous use until the hottest servo's case passes 55 °C (PLA brackets soften) or its winding passes 100 °C. Cooling is mid; the range in brackets runs from a fan over the legs to servos closed in printed pockets:

| | Realistic build | Recommended build (below) | Recommended + 20 kg femurs |
|---|---|---|---|
| Hexapod walking (tripod 1.2 Hz) | 4.5 min (1.4-5.7) | 5.6 min | 8.3 min |
| Hexapod standing | 2.7 min (1.1-4.7) | 5.9 min | 8.1 min |
| Quadruped walking (trot 1.5 Hz) | 3.3 min (1.2-5.0) | 5.4 min | – |
| Quadruped standing | 4.6 min (1.8-5.9) | 5.9 min | – |

**How much it can walk.** The hottest servo was run through an hour of repeated 5-minute cycles: walk, then sit with the body on the floor and the leg servos off. The table gives the most walking per cycle that stays inside the limits:

| Walk, then sit | PLA brackets (case ≤ 55 °C) | PETG brackets (case ≤ 70 °C) | PETG + a fan over the legs |
|---|---|---|---|
| Hexapod tripod 1.2 Hz, recommended build | 45 s of every 5 min | 60 s | 105 s |
| Hexapod ripple 1.0 Hz, recommended build | 45 s | 75 s | 120 s |
| Hexapod tripod 1.2 Hz, recommended + 20 kg femurs | 90 s | 135 s | 195 s |
| Quadruped trot 1.5 Hz, recommended build | 45 s | 75 s | 135 s |

**Why standing is as bad as walking.**
- The six feet are on the floor together, and each servo's small calibration error makes the legs push against each other.
- An analog servo holding a load pulses its motor at full voltage, so nearly all of its power becomes heat.
- Two-point calibration cuts a standing femur from 6.9 to 3.8 W. Sitting cuts it to zero.

**How much to trust the minutes.**
- The cooling is estimated from motor datasheets, because no thermal data exists for the MG996R.
- Hobbyists report MG996Rs overheating after 15-20 minutes of holding a pose, so the model may be 2-3 times pessimistic. Bench test 1 tells you which.
- Until then, plan on short walks and fit the temperature sensors.


### What the event needs that the first study never ran

| Scenario (realistic model) | Hexapod | Quadruped |
|---|---|---|
| Turning on the spot, 23 °/s commanded | 20.7 °/s, stays in place, rock 0.6° | 24 °/s, but backs away at 6.6 cm/s, rock 2.0° |
| Walking a curve | 16.4 of 16 cm/s forward, turning 17 °/s, rock 1.0° | 4.6 of 18.5 cm/s; turns at 23 °/s instead of 11.5 |
| Walking sideways | 9.8 of 9.6 cm/s, straight, rock 0.7° | 11.9 of 12.3 cm/s, but spins at 14 °/s, rock 3.0° |
| Standing up from the floor in 2 s | stands; femurs at 0.83 of stall; draws 23 A (14 A on one buck), so the XL4016 rail dips to 3.9 V | stands; knees at 0.59 of stall; 13.5 A |
| The same, 30 % heavier | stands (femurs 0.86) | stands (knees 0.62) |
| Uneven floor (1.5 / 3 mm RMS bumps) | 12.4-12.6 cm/s, rock 1.1-1.3° | its trot fails anyway |
| Two 8 mm cables and an 8 mm mat edge | crosses them; 13.9 cm/s | – |
| Slippery floor (PLA tips at μ 0.3) | 15.2 cm/s | 2.3 cm/s |

The hexapod handles everything the event needs. Stand it up slowly: 3-4 s, legs staggered.

### Each robot's best gait at 15 cm/s

Each robot's gait was swept for the same commanded 15 cm/s: frequency, duty, step height and body height, on the realistic model.
- **Quadruped:** 72 gaits. None reached 12 cm/s; the fastest made 9.1 cm/s while rocking 2.9°.
- **Hexapod:** 36 gaits, all walking, 12.3-17.2 cm/s. The smoothest is tripod 1.2 Hz with a 2-3 cm step (13-14 cm/s, rock 0.7°); the fastest are ripple 1.6-2.0 Hz with small steps (16-17 cm/s, rock 1.1-1.6°).

### Why the quadruped's trot fails

The first study's model, with one real-world factor added at a time (speed, body rock):

| Added on its own | Quadruped trot 2.0 Hz | Quadruped trot 1.5 Hz | Hexapod tripod 1.6 Hz |
|---|---|---|---|
| nothing (the first study) | 19.3 cm/s, 0.66° | 11.3 cm/s, 0.84° | 15.0 cm/s, 0.16° |
| analog MG996R drive | **1.8 cm/s, 3.49°** | 7.9 cm/s, 1.94° | 16.1 cm/s, 1.01° |
| calibration error | **8.0 cm/s, 2.91°** | 9.4 cm/s, 2.32° | 12.5 cm/s, 0.58° |
| flex in the printed parts | 12.4 cm/s, 1.19° | 9.1 cm/s, 0.81° | 15.1 cm/s, 0.22° |
| slower servo, 20 % heavier, real bucks, gear friction | 18.5-19.5 cm/s | 11.1-11.6 cm/s | 15.0-15.2 cm/s |
| all of them | 3.0 cm/s, 3.03° | −2.2 cm/s, 3.56° | 13.9 cm/s, 0.95° |

The trot balances on two diagonal feet at a time. Each analog drive pulse and each calibration error tips the body, and with no IMU to catch it the trot stalls. The hexapod always has three feet down, so the same errors only make it shake. A walking quadruped on these parts would need IMU balance control, which five days don't allow.

### The recommended build

The realistic model with the cheap fixes from the list below: two-point calibration of every servo and both PCA9685 clocks, 20 A bucks on a thick bus, 100 Hz frames.

| Hexapod | Speed | Rock | Visible tremor | Rail dips to | Hottest servo |
|---|---|---|---|---|---|
| Tripod 1.2 Hz, realistic | 10.6 cm/s | 0.69° | 0.61° | 4.0 V | femur 5.3 W |
| Tripod 1.2 Hz, **recommended** | 11.6 cm/s | 0.34° | 0.32° | 6.0 V | femur 4.6 W |
| Tripod 1.2 Hz, recommended + 20 kg femurs | 12.1 cm/s | 0.21° | 0.14° | 6.0 V | femur 2.7 W |
| Tripod 1.6 Hz, realistic | 13.9 cm/s | 0.95° | 0.99° | 3.6 V | femur 4.8 W |
| Tripod 1.6 Hz, **recommended** | 15.6 cm/s | 0.54° | 0.62° | 6.0 V | femur 5.1 W |
| Tripod 1.6 Hz, recommended + 20 kg femurs | 15.7 cm/s | 0.24° | 0.19° | 6.0 V | femur 2.9 W |
| Standing, **recommended** | – | – | 0.14° | 6.0 V | femur 4.9 W |

- **Hexapod:** with the fixes it walks at its commanded speed and twitches half as much.
- **20 kg femurs** halve the tremor again and the femurs' heat, but they put the build over budget.
- **The 100 Hz frames** cut walking tremor but add about 10 % heat while standing, because an analog servo drives on every pulse. That is fine if the robot sits when idle.
- **Quadruped:** with the same fixes it trots 9.3 cm/s at 1.5 Hz with 1.2° of rock, and still stalls at 2.0 Hz.

## What to change in the build

Ranked by value for the event:

1. **Sit when idle (firmware, ₹0).**
   - Whenever it isn't performing: body down on the floor and the leg-servo pulses off.
   - It is the biggest single fix for heat, buzz and battery.
   - Stand up slowly (3-4 s, legs staggered), never in 1-2 s.
2. **Walk in bursts (firmware, ₹0).** Start at about a minute of walking per 5 minutes; stretch it only as far as the temperature sensors allow.
3. **Two temperature sensors (about ₹100).**
   - NTC thermistors or DS18B20s, taped to the two middle femur servos (the hottest).
   - The firmware sits the robot down at 55 °C with PLA brackets, 65 °C with PETG.
4. **PETG for the servo brackets (₹0 extra).** Print every part that holds a servo (the coxa, femur and tibia pockets) in PETG; PLA softens at the temperatures the servo cases reach.
5. **Power (about +₹200-400).**
   - Two "300 W 20 A" buck modules (₹350-500 each) instead of the XL4016s; or add a third XL4016, with a fan.
   - Servo power on an 18 AWG bus straight to the servo headers, not through the PCA9685 boards' terminals.
   - 1000 µF per leg pair, and a fuse per buck.
6. **Calibration (firmware plus about 30 minutes, ₹0).**
   - Measure each PCA9685's 50 Hz frame with an ESP32 capture pin and set its oscillator frequency.
   - Then calibrate every servo at two angles, not just its centre.
   - Uncalibrated clocks halve the speed at 1.6 Hz. Two-point calibration nearly halves a standing femur's heat (6.9 → 3.8 W) and stops the standing tibia hunting (3.5° → 0.7°); its effect on walking tremor is small (8-16 %).
7. **Screen the servos (₹0, buy 2-3 spares):** keep the best 18 of 20-21 (bench test 2).
8. **100 Hz frames (firmware, ₹0, after the bench check):** a third to two fifths less tremor while walking.
9. **A small fan over the legs (about ₹100-200, optional):** nearly doubles the walking time per cycle.
10. **20 kg femurs (optional; +₹3.6-5.3k for six DS3218MG or a generic 20 kg servo, over budget):** halves the tremor again and doubles the walking time.



## Bench tests: what no simulation can settle

The heat numbers rest on estimated cooling, because nobody publishes thermal data for the MG996R. Run these on day 1, when the servos arrive, before printing the legs. You need a multimeter (or a USB/inline power meter on the 6 V line), a luggage or kitchen scale, a stopwatch, and ideally a cheap IR thermometer.

The bench sketch [`firmware/bench/bench.ino`](../firmware/bench/bench.ino) (ESP32-S3 and one PCA9685) runs tests 1, 2, 3 and 6 from the serial monitor; its header gives the wiring.

1. **Heat, the decisive test (15 min).**
   - Setup: clamp one MG996R and hang 0.25 kg on a 10 cm arm (about 2.5 kg·cm, a standing femur's load).
   - Record: the 6 V current and the case temperature, every minute.
   - What it tells you:
     - About 0.5-0.7 A that keeps flowing, and a case past 55 °C within ~10 minutes: the model is right, and the rest rules below apply.
     - About 0.15-0.3 A and a case that stays warm: the servo drives smoothly. Heat is much less of a problem.
2. **Screen every servo (10 min for 19).**
   - Check: the centre pulse; travel between 1000 and 2000 µs; stall current at 6 V (about 2.5 A is a real MG996R, 1.3-1.5 A a weak clone); metal gears.
   - Keep the best 18, with the most even travel, on the legs.
3. **Signal off.** Stop the pulses to a loaded servo. Analog units should go limp; some MCU clones hold. The firmware's "relax" depends on this.
4. **Receiver.**
   - Measure the FS-R6B's output high level: it must stay under 3.6 V for the ESP32-S3.
   - Switch the transmitter off: do the outputs hold, stop, or jump to failsafe?
   - Set the failsafe so that losing the link makes the robot sit.
5. **Power.** Load the buck at 6 V with 8-10 A for 5 minutes; watch the voltage and the heatsink temperature.
   - The load: three 12 V 55 W car headlight bulbs in parallel (about 9 A at 6 V; they get very hot), or a resistor of about 0.7 Ω rated 60 W or more, on a heatsink.
   - Never stalled servos: at about 15 W each, they burn out within minutes.
6. **PCA9685 clock.** Measure the 50 Hz frame with an ESP32 capture pin and set `setOscillatorFrequency` for each board.

On the robot:
7. Stand 5 minutes: listen for buzz, feel the femurs, read the rail current.
8. Walk 3 minutes at tripod 1.2 Hz: feel the femurs and tibias, and watch the rail voltage on the dips.

## What is still not modelled
- **Cooling:** estimated, not measured. Bench test 1 settles it.
- **The analog chip's pulse stretcher:** its gain and minimum pulse aren't published, so they are bracketed.
- **Flex:** only about each joint's own axis; no sideways bending of the tibias, no shaft tilt in the servo's bushing.
- **The floor:** rigid. Carpet's softness and pile are not modelled; uneven floors, cables and mats are.
- **Electrical noise:** ground bounce and interference on the signal lines can't be simulated. The wiring rules below are the defence.
- **Control:** gaits are open loop, with no IMU feedback, the way the firmware will start.

## Sources
1. Hackaday.io teardown of MG995/MG996 clones (AA51880 inside): https://hackaday.io/project/6748/log/21421
2. AA51880 datasheet (pulse stretcher, drive "turned on or off with each input pulse"): https://mikrocontroller.net/attachment/534207/AA51880.pdf
3. Pololu, servo control in detail (analog drive, 80-100° per 1000 µs, signal loss): https://www.pololu.com/blog/17/servo-control-interface-in-detail
4. HobbyKing MG996R listing (0.20 s/60°): https://hobbyking.com/towerpro-mg996r-10kg-servo-10kg-0-20sec-55g.html
5. MG996R datasheet: https://people.ece.cornell.edu/land/courses/ece4760/FinalProjects/f2017/kmv48_rp625/kmv48_rp625/kmv48_rp625/MG996RTowerPro.pdf
6. Protosupplies MG996 measurements (stall 1.3-1.5 A, 180 ± 10°): https://protosupplies.com/product/servo-motor-mg996-180-degree-rotation/
7. RobotShop forum, servo overheating: https://community.robotshop.com/forum/t/servo-overheating/29079
8. Synthiam, MG996Rs going on fire: https://synthiam.com/Community/Questions/3d-Printed-Six-Robot-Servos-Going-On-Fire-4803
9. Arduino forum, arm servos overheating (blown MOSFET): https://forum.arduino.cc/t/robotic-arm-servos-overheating/524454 and 18 × MG996R power: https://forum.arduino.cc/t/power-requirements-for-18-mg996r-servos/1157351
10. Maxon A-max 22 (thermal resistances and time constants): https://www.maxongroup.com/medias/sys_master/root/9399156408350/Cataloge-Page-EN-180.pdf
11. Faulhaber 2224 SR: https://docs.rs-online.com/6ce6/0900766b813e67c4.pdf
12. Adafruit PCA9685 library PR #66 (oscillator measured +4.3 %): https://github.com/adafruit/Adafruit-PWM-Servo-Driver-Library/pull/66
13. Pimoroni forum (+7.7 %): https://forums.pimoroni.com/t/pca9685-is-there-a-know-variability-in-its-internal-clock/4287
14. XL4016 datasheet (10 A switch limit): https://static.chipdip.ru/lib/173/DOC013173704.pdf
15. ResearchCell XL4016 module review (efficiency, temperature): https://www.researchcell.com/electronics/xl4016e1-buck-converter-module-review-300w-9a
16. Adafruit PCA9685 board power path: https://learn.adafruit.com/16-channel-pwm-servo-driver/hooking-it-up and AOD417 FET: https://www.aosmd.com/res/datasheets/AOD417.pdf
17. Wire resistance: https://en.wikipedia.org/wiki/American_wire_gauge; crimp contacts: https://forum.pololu.com/t/current-limitations-for-0-1-crimp-pins/12224

Related: [simulation](simulation.md) · [hexapod-budget](hexapod-budget.md) · [budget-10k](budget-10k.md) · [build](build.md)
