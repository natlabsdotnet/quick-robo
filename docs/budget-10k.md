# Which robot walks well for ₹10,000?

2026-12-10. The founder's question: "i want a decent walk speed without jitters, which one is possible under 10k? the hexapod or the quadruped with better servos". The budget is ₹10k all in, excluding the ESP32-S3, with a 3D-printed body.

> **Update, 2026-12-11: the simulation reverses this. Build the hexapod.** Both designs in MuJoCo with the servos' real limits ([simulation](simulation.md)):
> - the hexapod walks 2-2.5× smoother;
> - it is faster at comfortable servo loads (15 against 11.4 cm/s);
> - it reaches the same ~20 cm/s top speed;
> - it keeps walking whatever the servo quality.
>
> Its one jitter problem, the coxa servos buzzing while standing, is fixed in firmware. The quadruped's open-loop trot shakes 24 °/s even on perfect servos, and its MG996R hip pitches are the weak joint. The static reasoning below is kept for the record.

## Answer (static sizing, superseded): the quadruped, with the strong servos only on the knees

A quadruped with 12 good servos doesn't fit: 12 × 20 kg servos cost ₹11-14k before anything else. But its load sits on 4 joints, the knees. So **4 × 20 kg servos on the knees and 8 × MG996R on the hips**, on a robot about 80 % of the reel's size, fits ₹10k. It trots about twice as fast as the ₹10k hexapod, with its hardest-working joints at half their stall torque.

The ₹10k hexapod has to run all 18 joints on MG996R. Its heavy joints are the 6 femurs. To walk at a decent speed (tripod gait), they sit at 0.74-0.83 of stall: the heat and buzz the reel's creator complained about. They only run smoothly in a slow ripple gait.

| ₹10k option | Walk | Worst servo load (÷ stall) | Jitter risk |
|---|---|---|---|
| **Quadruped ~80 %, 1.4-1.5 kg: 20 kg knees + MG996R hips** | trot **15-24 cm/s** | knees **0.45-0.48**; hips ≤ 0.54 walking, 0.56-0.60 in get-up bursts | **low** |
| Hexapod, 18 × MG996R, 1.8-2.0 kg, tripod | **12 cm/s** | femurs **0.74-0.83** | high |
| Same hexapod, ripple gait | **7.5 cm/s** | femurs 0.56-0.62 | moderate |
| Quadruped at full size with 12 × 20 kg servos | trot ~20 cm/s | knees 0.66-0.76 | low, but ₹14k+ |

**How the numbers were found:**
- **Loads:** from `design/servo_sizing.py` (the quadruped at legs 10 + 11 cm, hip height 15 cm; the hexapod at a femur reach of 7 cm).
- **Speed:** stride ÷ stance time.
- **Servo speed** isn't the difference: MG996R and DS3218 both do about 0.14 s/60° at 6 V. The differences are torque headroom and precision (3 µs against 5 µs dead band, better potentiometers).

## The quadruped build (proposal)
- **Size:** body ~32 cm, legs 10 + 11 cm, hip height ~15 cm, ≤ 1.5 kg. The reel's layout and look, a little smaller.
- **Joints:** 20 kg servos on the 4 knees; MG996R on the 4 hip rolls and 4 hip pitches. The feet sit close under the hip-roll axis (~3 cm outboard), which keeps the hip-roll MG996Rs at ~0.36 of stall while walking.
- **Range:** the MG996R's ~180° limits how far the legs swing over the body, so the scripted get-up leans on hip roll. It works, but is less dramatic than the reel.
- **Gaits:** trot for speed; crawl for slow, careful demos.
- **Electronics:** one PCA9685 (12 channels), an MPU6050 IMU (fall detection and trot trim), the FlySky CT6B through its FS-R6B receiver. The proposed mapping: right stick walk and strafe, left stick turn, throttle body height, SW.A stand/sit, VR(A) speed.

| Item | Qty | ~₹ |
|---|---|---|
| 20 kg digital servo, knees (a generic one ~₹900 with GST, or a DS3218MG at ~₹1,185) | 4 | 3,600 / 4,740 |
| MG996R, hips | 8 + 1 spare | 2,700 |
| PCA9685 | 1 | 230 |
| XL4016 8 A buck, set to 6.0 V | 2 | 600 |
| Mini 5 V buck (MP1584) | 1 | 60 |
| MPU6050 IMU | 1 | 150 |
| 3S 1500-2200 mAh LiPo, XT60 | 1 | 1,300-1,500 |
| 695ZZ bearings | 12 | 250 |
| XT60, switch, fuse, wire, 1000 µF caps | | 400 |
| M3/M5 screws, heat-set inserts | | 400 |
| **Total** | | **≈ ₹9,900** with generic knees, **≈ ₹10,700** with DS3218MG knees |

- **Recommended:** the DS3218MG on the knees, the joint where jitter shows. The extra ~₹700 comes back by dropping to one XL4016 (−₹300) and a 1500 mAh pack (−₹200 to −₹300).
- **Assumed on hand:** filament (~0.8 kg), a LiPo charger and the FS-R6B receiver.
- **Time:** about 3 days (CAD ~1 day, printing ~18-22 h, assembly ~1 day, trot and get-up tuning ~1 day).

## If the hexapod stays the choice
It's buildable on ₹10k ([hexapod-budget](hexapod-budget.md)), but plan for the slow ripple gait (~7.5 cm/s), with the tripod in short bursts, and expect some buzz from clone MG996Rs. It becomes smooth at a decent tripod speed only with 20 kg femurs, which takes the total to ~₹12.5-13k.

Related: [servos](servos.md) · [build](build.md) · [hexapod-budget](hexapod-budget.md) · [plan](plan.md)
