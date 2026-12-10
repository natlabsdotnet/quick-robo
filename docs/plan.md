# Build plan and time estimate

2026-12-10. The event is about 2026-12-16: six days, one Bambu A1.

> **Update, same day:** the founder chose the hexapod first, on a ₹10k budget ([hexapod-budget](hexapod-budget.md)): about 4 days, with about 2 days of slack. The quadruped is parked. The two-robot plan below stays for reference.

The CAD, the firmware and the laptop software are written on our side while the parts print. Assembly, wiring and tuning are hands-on. How each robot is built: [build](build.md).

## Short answer

| | Printing (A1) | Hands-on (assembly, wiring, tuning) | Calendar |
|---|---|---|---|
| **Quadruped**: walks, scripted get-up | ~20-24 h | ~14-19 h | **~3 days** |
| **Hexapod**: walks, live face, talks via the laptop | ~30-35 h | ~15-19 h | **~4 days** |
| **Both** | **~50-60 h: the critical path** | ~30-38 h | **~6 days: the whole window, no slack** |
| Learned (RL) get-up like the reel | + 2-5 GPU-h per training run | + 10-15 h | + 2-3 days: after the event |

Both robots fit in six days only if the parts are on hand by day 2 and the printer never stops. The safe call: the quadruped is the must-have, the hexapod the stretch. For the hexapod, a second printer or a print shop for its shell (or the aluminium-frame fallback in [build](build.md#risks-and-what-we-do-about-them)) removes most of the risk.

The reference: the reel's hexapod took its creator 97 days part-time. Its bare body alone is ~29.5 h of printing.

## Critical path
1. **Parts on hand by day 2:** servos above all ([servos](servos.md)), packs, buck converters, ESP32s, PCA9685s, IMU, display.
2. **CAD:** the quadruped on day 1 so it prints that night; the hexapod by day 2.
3. **The printer:** ~50-60 h for both, so it has to run around the clock from day 1. Print in assembly order: structure first, shells last.
4. **Software in parallel:** firmware and the laptop's voice stack get written and simulated while the parts print, so bring-up is calibration and tuning, not coding.

## Day by day (both robots)

| Day | Date | Printer | Quadruped | Hexapod |
|---|---|---|---|---|
| 0 | 12-10/11 | | Go-ahead; parts ordered; CAD starts | |
| 1 | 12-11 | Quadruped structure (~15 h, overnight) | CAD done; firmware skeleton, IK and gaits in simulation | CAD |
| 2 | 12-12 | Quadruped shells (~7 h), then hexapod structure (~24 h) | Parts in: bench-test servos, set the bucks to 6.0 V, wire the power bus; assemble the legs | CAD done; face code on the bare display; voice stack on the laptop |
| 3 | 12-13 | Hexapod structure | Assemble, calibrate, stand, crawl, trot | Bench-test 18 servos, wire the deck |
| 4 | 12-14 | Hexapod shell and face (~9 h) | Scripted get-up; demo moves | Assemble the legs and body |
| 5 | 12-15 | Spares (legs, claw tips) | Polish; battery runtime test | Calibrate, tripod gait, gamepad; voice + face + emotes together |
| 6 | 12-16 | | Pack | Pack |

## If we fall behind
- **Hexapod body:** switch to the aluminium frame or the personal-use print of the reel's base ([build](build.md#risks-and-what-we-do-about-them)); keep our shell, face and claws.
- **Quadruped get-up:** fewer cases (from the side only), slower.
- **Voice:** the laptop's own mic and speaker instead of a speaker in the shell.
- **Last resort:** take the quadruped finished and the hexapod as a walking demo without the voice.

## Event kit
- Spares: two servos of each type, horns and screws, a set of the parts that break first (lower legs, claw tips).
- Three or four charged packs, the charger, a LiPo bag. If flying, LiPos go in hand luggage only; a 3S 3000 mAh pack is ~33 Wh, under the 100 Wh limit.
- The laptop with the voice stack running offline, and a phone hotspot for the robot link.

Related: [build](build.md) · [servos](servos.md) · [reel analysis](reel-analysis.md) · [README](../README.md)
