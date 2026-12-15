# Hexapod BOM (market run, 2026-12-11)

The ₹10k hexapod: 18 × MG996R on a compact, 3D-printed body, an ESP32-S3, and the founder's FlySky FS-CT6B with its FS-R6B receiver. It includes the [reality check](reality-check.md)'s changes: 20 A bucks, temperature sensors, spare servos, and servo power on its own bus.

**Already on hand (founder):** FS-CT6B + FS-R6B, PLA filament (~1.1 kg), the ESP32-S3 (outside the budget). **Also needed:** a LiPo balance charger, a soldering iron (for heat-set inserts), a multimeter.

## Must buy

**No display (2026-12-13).** The founder dropped the GC9A01 round display ("we won't have a screen"), so the shell has no eye and the row is gone (−₹400).


| Item | Qty | ~₹ | Why / check |
|---|---|---|---|
| MG996R servo, 180°, metal gear, all from one batch | 21 (18 + 3 spares) | 270-450 each | Screen them all and keep the best 18 ([bench tests](reality-check.md#bench-tests-what-no-simulation-can-settle)) |
| PCA9685 16-channel servo driver board | 2 | 250 each | One at the front, one at the rear (9 servos each); signal only, servo power bypasses its terminal |
| "300 W 20 A" DC-DC step-down buck (CC/CV) | 2 | 350-500 each | One per servo board at 6.0 V, front and rear. An XL4016 collapses near 9 A; the hexapod peaks at 13-15 A per nine servos |
| MP1584 mini buck, 5 V | 2 (1 spare) | 60 each | ESP32-S3, PCA9685 logic, receiver, sensors |
| 3S LiPo 2200 mAh, 25-30C, XT60 | 1 (2 better) | 1,500 each | About an hour per pack if the robot sits between demos |
| DS18B20 temperature sensor (TO-92) | 3 | 70 each | On the middle femur servos: the firmware sits the robot down at 50 °C (PLA brackets) |
| XT60 connector pairs | 3 | 50 each | |
| Inline blade-fuse holder + 25 A blade fuses | 1 + 3 | 100 | Main fuse at the battery |
| Silicone wire: 14 AWG red + black (1 m each), 18 AWG red + black (2 m each) | | 250 | 14 AWG battery → bucks; 18 AWG servo buses |
| 1000 µF 16 V electrolytic capacitors, plus one 470 µF | 6 + 1 | 100 | One per leg pair on the servo buses |
| Perfboard 7 × 9 cm + male pin-header strips (1 × 40) | 3 + 6 | 200 | Two servo power hubs (thick V+/GND rails, signal from the PCA9685) |
| Dupont jumpers, F-F and M-F | 1 pack each | 150 | |
| Servo extension leads, 20 cm | 6 | 120 | For the legs whose leads fall short |
| M3 × 6 / × 8 / × 10 screws | 36 + 18 / 5 / 6 | ~100 | Servo tabs (2 per servo) + horn screws / deck, shell / plates ([hexapod-cad](hexapod-cad.md#hardware-per-robot)). The founder has these already |
| M3 brass heat-set inserts, 5 mm (and 4 mm) | 9 (+ 2) | ~50 | Body only. Measure their outside diameter: the CAD's holes are 4.2 mm |
| Grease, a little blue threadlocker | 1 each | 250 | The 18 printed pivot pins; optionally a drop on each horn screw, which goes into the servo's metal shaft |
| Resistor kit (4.7 kΩ, 1 kΩ, 2.2 kΩ, 3.3 kΩ needed) | 1 | 100 | Sensor pull-up, battery divider, receiver signal protection ([electronics](electronics.md)) |
| Heat-shrink, zip ties, Velcro battery strap, double-sided foam tape | | 250 | |
| **Total** | | **≈ ₹11k** | at ~₹300 a servo |

The reality-check fixes add about ₹1k over the ₹10k plan: three spares, the 20 A bucks, the sensors and the hubs. To stay nearer ₹10k, buy the servos near ₹270 and take two spares instead of three.

**Printed horns and fewer screws (2026-12-13).** The founder has no 25T aluminium horns, and not many screws or inserts. So:
- the horns are printed, with the spline built in;
- the pins press in;
- each servo takes 2 self-tapped screws.

The robot now needs 47 screws and 11 inserts, plus 18 horn screws: v1 needed 178 screws and 106 inserts. The horns' row is gone, about ₹1.2-2k, and the total is re-added at about ₹11k (the old ₹11-12k ran low). Details: [hexapod-cad](hexapod-cad.md#the-joint-used-18-times).

**Changed during the market run (2026-12-11):**
- **No bearings and nothing M5** (not available). Each joint turns on a printed shoulder pin, clamped by an M3 × 10 into a 5 mm insert. Since 2026-12-13 the pin presses in instead.
- **The founder's M3 stock** (6, 8 and 10 mm screws; 4 and 5 mm inserts; nuts) covers every joint.
- **The 25T aluminium horns** became part of the design. They were replaced by printed horns on 2026-12-13.

## Strongly recommended

| Item | Qty | ~₹ | Why |
|---|---|---|---|
| Servo tester (3-channel) | 1 | 200 | Test every MG996R at the counter: a full sweep; reject gritty, clicking or jittery units |
| Second 3S 2200 mAh LiPo | 1 | 1,500 | Swap packs at the event |
| 40 mm 5 V fan | 2 | 80 each | With PLA brackets, roughly doubles the walking time before the servos get hot |

## At the shop
- The servo tabs take M3 × 6, self-tapped into the printed ledges (2026-12-13; they went into inserts before): the tab holes are about 4.3-4.6 mm and an M3 head covers them.
- The LiPo should read about 11.1-11.5 V (storage charge).
- Each buck should have both trim pots, voltage and current limit. Set 6.0 V and the current limit to maximum before any servo is connected.

**Front and rear, not per side (2026-12-15).** The servo boards, bucks and hubs now pair up front and rear, as the CAD's deck places the boards: the front set drives LF, RF and LM, the rear set LR, RR and RM. Wiring: [electronics](electronics.md).

Related: [hexapod-budget](hexapod-budget.md) · [reality check](reality-check.md) · [build](build.md) · [electronics](electronics.md)
