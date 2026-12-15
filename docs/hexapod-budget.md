# Hexapod on a ₹10,000 budget

**Shopping list: [bom.md](bom.md).** 2026-12-10. The founder's brief: build the hexapod first, on an ESP32-S3 (not counted in the budget), with a 3D-printed body, for **₹10,000 all in**. The quadruped is parked.

> **Update, 2026-12-11 ([reality check](reality-check.md)): four changes to this build.**
> - **Bucks:** two "300 W 20 A" buck modules (₹350-500 each) instead of the XL4016s. The realistic hexapod pulls 13-15 A peaks per side, and an XL4016 collapses near 9 A.
> - **Bracket material:** PETG would hold its shape better, but the founder is printing in PLA (2026-12-11). So the servo pockets get air gaps and vents, and the firmware sits the robot down at 50 °C.
> - **Temperature sensors:** two NTCs or DS18B20s (~₹100) on the middle femur servos, so the firmware can sit the robot down before it overheats.
> - **Withdrawn cut:** the "one XL4016 instead of two" cut below.
>
> The firmware sits the robot down (leg servos off) whenever it isn't performing, and walks in short bursts.

## Servos: 18 × MG996R (plus 1-2 spares)

At ₹10k for everything, the servos get about ₹5.7-6k, about ₹300 each. Only the MG996R fits:

| Servo | ~₹ each (India, 2026-12) | 18 of them | Fits ₹10k all-in? |
|---|---|---|---|
| **MG996R, 180°, metal gear** | 270-450 ([Robomart](https://robomart.com/mg996r-digital-metal-gear-servo-motor?tag=Metal) ₹270, [Indian Hobby Center](https://indianhobbycenter.com/products/mg996r-tower-pro-servo-180-degree) ₹319, [Probots](https://probots.co.in/mg996r-13kg-metal-gear-servo-180.html) ₹449) | ~5,400 | **yes** |
| Generic 20 kg digital (e.g. [Robosap](https://robosap.in/product-category/motors/servo-motors/), ₹760 + GST) | ~900 | ~16,000 | no |
| DS3218MG ([Evelta](https://evelta.com/ds3218-6v-20kg-cm-180deg-1-293-rc-digital-servo-motor-waterproof-ip66/)) | ~1,185 | ~21,000 | no |

The MG996R only works on a hexapod **designed for it** ([sizing](servos.md#can-it-be-done-with-mg996r)). At the reel's size its femurs would sit at 1.3× stall. So this build changes three things:
- **Compact legs:** feet about 11-12 cm from the coxa axis (femur reach 6-7 cm instead of 10). To keep the Rocky look, the femurs rise steeply to high "knees" and the long claw tibias come down nearly vertical. Tall and spidery, but with a short lever, and a near-vertical tibia carries almost no torque.
- **≤ 2.0 kg all up:** the servos alone are 990 g. No Raspberry Pi on board, a 2200 mAh pack, a thin shell.
- **Ripple gait by default** (four feet down): femur load about 0.6 of stall at 2.0 kg. The fast tripod gait runs at about 0.8 of stall, so only in short bursts. Lifting both front legs ("I know the air ducts") is fine for a few seconds.

**Choose the seller over the cheapest price.** MG996R clones vary a lot: some deliver 8 kg·cm, some jitter. Bench-test all of them on arrival, before fitting a single horn. Keep the spares for the event.

## The rest of the build (approximate)

| Item | Qty | ~₹ |
|---|---|---|
| MG996R | 18 + 1 spare | 5,700 |
| PCA9685 16-channel servo board ([Robocraze](https://robocraze.com/products/pca9685-16-channel-12-bit-servo-motor-driver) ~₹228) | 2 (front and rear) | 460 |
| XL4016 8 A buck, set to 6.0 V ([Robozar](https://www.robozar.com/public/products/xh-m404-xl4016-dc-dc-converter-with-display) ~₹260) | 2 (one per servo board) | 600 |
| Mini 5 V buck (MP1584) for the ESP32-S3 and logic | 1 | 60 |
| 3S 2200 mAh LiPo, XT60 | 1 | ~1,500 |
| 695ZZ bearings (one opposite each servo horn) | 18 | ~400 |
| XT60 pair, switch, blade fuse + holder, silicone wire, 2 × 1000 µF caps, servo extension leads | | ~450 |
| M3/M5 screws, M3 heat-set inserts | | ~450 |
| ~~GC9A01 1.28" round display: Rocky's face~~ dropped 2026-12-13: no screen | ~~1~~ | ~~400~~ |
| **Total** | | **≈ ₹10,000** |

Assumptions and cuts:
- **Filament** (~1.1 kg of PLA) and a **LiPo balance charger** are assumed on hand. With no charger, a 3S 18650 pack (three cells, a BMS and a 12.6 V charger) costs about the same as the LiPo plus charger.
- **Cuts if prices land higher:**
  - one PCA9685 instead of two, driving 2 servos straight from the S3's LEDC (−₹230);
  - printed bushings instead of bearings (−₹400, faster wear);
  - ~~one XL4016 instead of two (−₹300, only with the ripple gait)~~ withdrawn 2026-12-11: the bucks need more headroom, not less ([reality check](reality-check.md)).
- **If the ₹10k is for servos alone:** put 20 kg servos on the 6 femurs (DS3218MG, or a generic 20 kg) and MG996R on the other 12 (~₹9-10.7k). That keeps the reel's size and tripod gait.

## ESP32-S3 notes
- **Gamepads:** the S3 has no Bluetooth Classic, so PS4, PS5 and Switch Pro pads can't pair. The founder's RC transmitter (below) avoids this; a phone joystick served by the S3 over Wi-Fi stays as a free backup.
- Servos run through the two PCA9685 boards on I²C at **50 Hz** (safest for MG996R clones).
- ~~**The face:** GC9A01 on SPI with TFT_eSPI or LovyanGFX.~~ Dropped 2026-12-13: Rocky has no screen.
- If the S3 board has a camera (an S3-CAM or XIAO Sense), "What do you see?" costs nothing extra.

## Controller: the founder's FlySky FS-CT6B

A 6-channel 2.4 GHz transmitter (FlySky's first-generation AFHDS). It needs its matching receiver, the **FS-R6B** (usually sold with it; if not on hand, about ₹600-900 extra). Newer AFHDS 2A receivers such as the FS-iA6B don't bind to the CT6B.
- **Wiring:** the R6B gives 6 ordinary servo-pulse outputs (1000-2000 µs, ~50 Hz), one wire per channel. The ESP32-S3 reads them with MCPWM capture (the S3 has 6 capture channels) or GPIO interrupts. Power the receiver from the 5 V logic rail. **Measure the signal level before connecting:** S3 pins take 3.3 V max. Above that, put a 2.2 kΩ / 3.3 kΩ divider on each line.
- **Proposed mapping:**

| Channel | Control | Hexapod |
|---|---|---|
| CH1 | right stick, left-right | strafe |
| CH2 | right stick, up-down | forward / back |
| CH3 | left stick, up-down (throttle: doesn't spring back) | body height (stays where it's left) |
| CH4 | left stick, left-right | turn |
| CH5 | SW.A | stand / sit (sit = relax the servos) |
| CH6 | VR(A) knob | speed, or an emote picker |

- **Assignments** for the switches and knobs on CH5/CH6, and reversing, are set with the CT6B's PC software (T6config) over its USB cable. The CT6B has no screen. With only 6 channels, emotes (wave, raise the front legs, talk) are picked with the knob and fired with a switch, or come from the laptop.
- **Signal loss:** test it before the event. With the robot on a stand, switch the transmitter off and watch what the receiver outputs. If it holds the last stick positions, the robot would keep walking. In that case the firmware also needs a deliberate "stop" position (sticks centred plus a switch) and the walking speed stays low.

## Rocky's voice: ₹0
It runs on the laptop: push-to-talk (a laptop key, or a spare transmitter switch relayed by the S3) → faster-whisper → a small local LLM through Ollama with the Rocky prompt → Piper TTS → the laptop's speaker or a Bluetooth speaker you already own. Mood and emote commands go to the S3 over Wi-Fi. Details: [build](build.md#rockys-brain-on-the-laptop).

## Time (hexapod only)
CAD ~1 day, printing ~25-30 h, assembly and wiring ~1 day, calibration, gait, face and voice ~1-1.5 days: **about 4 days**, which leaves ~2 days of slack in the six-day window.

Related: [servos](servos.md) · [build](build.md) · [plan](plan.md) · [reel analysis](reel-analysis.md)
