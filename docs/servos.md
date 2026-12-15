# Servos

2026-12-10. Numbers come from `design/servo_sizing.py`, the datasheets below and the [reel analysis](reel-analysis.md).

## Short answer

| Robot | Joints | Qty | Servo | Why |
|---|---|---|---|---|
| Quadruped | hip roll, hip pitch | 8 | **DS3218MG, 270°** | Same as the reel. Load ≤ 0.6 of stall |
| Quadruped | knee | 4 | **DS3225MG, 270°** | The trot loads the knees most: 0.66 of stall at 2 kg, against 0.76 on a DS3218 |
| Hexapod | femur | 6 | **DS3225MG, 270°** | The lone middle leg of a tripod carries half the robot: 0.62-0.74 of stall at 2.2-2.6 kg |
| Hexapod | coxa, tibia | 12 | **DS3218MG, 270°** | 0.3-0.5 of stall |
| Spares | | 4 | 2 × DS3218MG + 2 × DS3225MG | One spare per robot per type |

**That is two part numbers: 22 × DS3218MG and 12 × DS3225MG, all 270°, 34 servos with spares.** Both use the same 40 × 20 × 40.5 mm case, 25T spline and screw pattern, so one joint design fits both.

- **Why 270°:** the quadruped's get-up swings legs over the body (hip pitch needs more than 180°), and the hexapod lifts its front legs high. Running the PCA9685 at 100 Hz instead of 50 Hz gives 0.33° steps on a 270° servo, as fine as a 180° servo at 50 Hz. The DS3218 accepts 50-330 Hz.
- **Swaps that work:**
  - **DS3218 PRO** anywhere a DS3218MG is listed: stronger (23.5 kg·cm), faster (0.10 s/60°), about ₹130 more.
  - **SER0066 (Feetech FT6325M)** on the hexapod femurs, as in the reel, only on a rail near 7.4 V. On our shared 6 V rail it gives 20.5 kg·cm, less than a DS3225.
- **Don't use:** MG996R, MG995 or MG955 (about 10 kg·cm real). They are 1.1-1.9× overloaded here; the reel's hexapod burned MG996Rs before its upgrade.
- **When buying:** genuine DSSERVO units have a magenta (or older red) anodised aluminium mid-shell printed "20 KG" or "25 KG", and a top sticker with the model. Check that the listing is the **270°** version; 180° is the default on many listings.

## What the reels use
- **Quadruped:** 12 × DSServo DS3218 (the "20 KG / DSSERVO" mid-shell is readable in the frames). MG or PRO, 180° or 270°: not visible.
- **Hexapod:** 6 × DFRobot SER0066 on the femurs and 12 × DS3218MG on the coxa and tibia joints (the creator's caption and write-up). Before that, 18 × MG996R, which vibrated, slipped and burned out.

## Datasheet figures

| | DS3218MG | DS3218 PRO | DS3225MG | SER0066 / FT6325M | MG996R |
|---|---|---|---|---|---|
| Voltage | 4.8-6.8 V | 4.8-6.8 V | 4.8-6.8 V | 5-8.4 V | 4.8-7.2 V |
| Stall torque | 18 @ 5 V, 21.5 @ 6.8 V | 21 @ 5 V, 23.5 @ 6.8 V | 21 @ 5 V, 24.5 @ 6.8 V | 20.5 @ 6 V, 25 @ 7.4 V | 9.4 @ 4.8 V, 11 @ 6 V |
| **At our 6.0 V rail** | **19.9** | **22.4** | **22.9** | **20.5** | **11.0** |
| Speed (s/60°) | 0.16 / 0.14 | 0.12 / 0.10 | 0.15 / 0.13 | 0.185 / 0.151 | 0.17 / 0.14 |
| Stall current | 1.8 A @ 5 V, 2.2 A @ 6.8 V | n/a | 1.9 A @ 5 V, 2.3 A @ 6.8 V | 3.0 A @ 6 V, 3.5 A @ 7.4 V | 2.5 A @ 6 V |
| Case, mass | 40 × 20 × 40.5 mm, 60 g | same | same, 60 g | 55 × 20 × 43 mm, 67 g | 40.7 × 19.7 × 42.9 mm, 55 g |
| Range | 180° or 270° | 180° or 270° | 180° or 270° | 360°, 12-bit magnetic encoder | ~180° |
| Pulse | 500-2500 µs, 3 µs dead band | same | same | 500-2500 µs, ≤4 µs | 5 µs dead band |

Torque in kg·cm. The DS3218 case is 54.5 mm across the mounting tabs, 49.5 mm between hole centres, 45.5 mm tall with the spline. DSServo publishes a 3D model of the DS3218, which the CAD will use.

## Torque sizing

Quasi-static loads times a dynamic factor (×1.75 for the quadruped's trot, ×1.3 for the hexapod's slow tripod), against stall torque at a 6.0 V rail. Keep the ratio under about 0.7.

**Quadruped** (body ~37 × 12 cm, legs 12 + 13 cm, hip height 18 cm):

| Mass | Worst knee load | DS3218MG | DS3225MG | MG996R |
|---|---|---|---|---|
| 1.6 kg | 12.1 kg·cm (trot) | 0.61 | 0.53 | 1.10 |
| 2.0 kg | 15.2 kg·cm | 0.76 | 0.66 | 1.38 |
| 2.4 kg | 18.2 kg·cm | 0.91 | 0.79 | 1.65 |

Hips peak at 7-12 kg·cm (trot, and rolling the body over during a get-up): 0.4-0.6 of a DS3218. **Target mass ≤ 2.0 kg.**

**Hexapod** (coxa 5 cm, foot 15 cm out from the coxa axis, tibia slant 5 cm). In a tripod the single middle leg on one side balances the front and rear legs on the other, so it carries half the weight:

| Mass | Middle-leg femur load | DS3218MG | SER0066 @ 6 V | DS3225MG | MG996R |
|---|---|---|---|---|---|
| 2.2 kg | 14.3 kg·cm | 0.72 | 0.70 | 0.62 | 1.30 |
| 2.6 kg | 16.9 kg·cm | 0.85 | 0.82 | 0.74 | 1.54 |
| 3.2 kg | 20.8 kg·cm | 1.04 | 1.01 | 0.91 | 1.89 |

Coxa 6-9 kg·cm, tibia 7-10 kg·cm. **Target mass ≤ 2.3 kg** (no Raspberry Pi on board: the voice runs on a laptop). A ripple or wave gait (four or five feet down) cuts the femur load for long demos.

## Can it be done with MG996R?

The MG996R gives about 11 kg·cm at 6 V on paper (clones often 8-10), with a 5 µs dead band, about 180° of travel and 50 Hz frames only. It costs about ₹250-400 against about ₹1,200 for a DS3218MG. Ratio = worst joint load / MG996R stall (`mg996r_variants()` in the sizing script):

| Build | Worst ratio | Verdict |
|---|---|---|
| Hexapod, reel size (2.2 kg, femur reach 10 cm), tripod | femur 1.30 | No |
| Hexapod, reel size, ripple (four feet down) | femur 0.98 | No |
| Hexapod, reel size, wave (five feet down) | femur 0.78 | Barely; runs hot |
| **Hexapod, compact (1.8 kg, femur reach 7 cm), ripple** | **femur 0.56** | **Yes** |
| Hexapod, compact, tripod | femur 0.74 | Short bursts only |
| Quadruped, reel size (2.0 kg, legs 12 + 13 cm) | knee 1.38 (trot), hips 0.80 (get-up) | No |
| **Quadruped, ~70 % mini (1.3 kg, legs 9 + 9 cm)** | **knee 0.64, hips 0.52** | **Yes** |

- **Hexapod on MG996R: yes, if it's designed for them.** That means:
  - shorter femurs (feet ~12 cm from the coxa axis instead of 15) and ≤ 1.8 kg. The 18 servos alone weigh 990 g, so no Pi, a small pack and a light shell;
  - a ripple gait by default, with the tripod only in short bursts and the front legs raised only briefly;
  - expect jitter and heat, and keep 4-6 spare servos.
- **The middle way for the hexapod:** DS3225MG on the 6 femurs only, MG996R on the 12 coxa and tibia joints (0.59-0.65 in a tripod at reel size, less with near-vertical tibias). It keeps the reel's size and tripod gait and saves roughly ₹10k. The MG996R joints may still jitter, the reel creator's main complaint.
- **Quadruped on MG996R: not at the reel's size.** It would barely stand and would cook its knees in a trot. Only a ~70 % mini works (legs 9 + 9 cm, a ~28 cm body, ≤ 1.3 kg). The MG996R's ~180° travel also limits swinging the legs over the body, so its get-up leans on hip roll: slower and less dramatic than the reel.
- **With any MG996R:**
  - bench-test every unit (clones vary a lot) and buy ~25 % spares;
  - run their PCA9685 at 50 Hz;
  - keep the same 6 V power design (2.5 A stall, about the same as a DS3218);
  - design the CAD for the servo actually used: the MG996R is 42.9 mm tall against 40.5 mm, so the joint axes move.

## Power

- **Servo rail: 6.0 V**, from buck converters on a **3S LiPo** (the bucks need 2-3 V of headroom; 2S sags too close to 6 V). The DS32xx limit is 6.8 V; 6.0-6.4 V keeps margin.
- **Current:** walking draws ~5-8 A (quadruped) or ~6-10 A (hexapod). A get-up or a stumble can briefly ask 15-25 A. Worst case, all servos stalled: ~30 A for the quadruped, ~40 A for the hexapod. Size the bucks for **≥ 20 A total per robot**: two ≥ 10 A modules, one per front/rear half (quadruped) or per servo board (hexapod: front and rear, since 2026-12-15).
- **Wiring:** a main switch and a 30-40 A blade fuse at the pack. 16 AWG from the bucks to a servo power bus; never route servo current through the PCA9685 board's traces. A 1000-2200 µF low-ESR capacitor on each rail.
- **Logic** (ESP32, PCA9685 logic, IMU, display) on its own 5 V 3 A buck with a common ground, so a servo stall can't brown out the controller.
- **Power-up:** start the PWM first, then switch the servo rail on. Rate-limit every move, so no command makes all servos jump at once (the reel's hexapod set a servo board on fire that way).
- **Runtime estimates:**
  - Quadruped on 3S 2200 mAh: ~25 min; on 3000 mAh: ~35 min.
  - Hexapod on 3S 3000 mAh: ~20 min; on 5000 mAh: ~35 min.
  - Bring spare packs, and give both robots a sit pose: holding a stance for hours cooks hobby servos.

## Sources
- DS3218: [DSSERVO datasheet](https://www.dsservo.com/d_file/DS3218%20datasheet.pdf), [3D model](https://www.dsservo.com/d_file/DS3218.rar), [Evelta DS3218](https://evelta.com/ds3218-6v-20kg-cm-180deg-1-293-rc-digital-servo-motor-waterproof-ip66/) (₹1,184.92 incl. GST), [Evelta DS3218 PRO](https://evelta.com/ds3218-pro-6v-20kg-cm-180deg-1-236-digital-servo-motor-waterproof-ip66/) (₹1,315.76), [Probots DS3218 PRO](https://probots.co.in/servo-ds3218-pro-20kg-180-degrees-high-torque-high-speed-digital-steering-gear.html)
- DS3225: [datasheet copy](https://bzbuas.com/wp-content/uploads/2023/02/DS3225.pdf), [Abra DS3225-270](https://abra-electronics.com/electromechanical/motors/servo-motors/ds3225-270.html)
- SER0066 / FT6325M: [DFRobot SER0066](https://www.dfrobot.com/product-2789.html), [DigiKey India](https://www.digikey.in/en/products/detail/dfrobot/SER0066/23028634) (₹2,048.96), [Feetech FT6325M](https://www.feetechrc.com/74v-25-kgcm-digital-360-degree-magnetic-coding-aluminum-medium-shell-steel-gear-iron-core-steering-gear), [DFRobot SER0067 (35 kg)](https://www.dfrobot.com/product-2790.html)
- MG996R: [TowerPro datasheet](https://people.ece.cornell.edu/land/courses/ece4760/FinalProjects/f2017/kmv48_rp625/kmv48_rp625/kmv48_rp625/MG996RTowerPro.pdf), [Arduino forum on real torque](https://forum.arduino.cc/t/6dof-robotic-arm-kit-mg996r-servo-dont-work-properly/1226054), [powering 12 DS3218](https://forum.arduino.cc/t/powering-12-ds3218-servos-at-once/1415585)
- The hexapod creator's [build write-up](https://community.dfrobot.com/makelog-318903.html)

Related: [reel analysis](reel-analysis.md) · [build](build.md) · [plan](plan.md)
