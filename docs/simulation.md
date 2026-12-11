# Simulation: the two ₹10k robots, speed and jitter

2026-12-11. The founder asked: "build both in simulation with exact constraints so i can see how much jitter or speed we are dealing with".

> **Read this with the [reality check](reality-check.md) (2026-12-11).** That check found what this study left out and corrected it. It also found three flaws here:
> - its "typical" MG996R was a digital servo, but most sold today are analog;
> - the "load" of the poor (analog) units read the full-torque drive pulses, not the average;
> - the 8-80 Hz measures leaked some gait motion at 1.0, 1.5 and 2.5 Hz.

Code: `sim/` (MuJoCo 3.17). Results: `out/sim/` (`report.md`, charts, `results.json`, videos). Run it with `python sim/kaggle_job.py run` (on Kaggle, standing order 8), or `sim/study.py --quick --no-video` locally for a smoke test.

## What is modelled

**Robots** (the ₹10k designs; the CAD replaces these numbers later):

| | Quadruped | Hexapod |
|---|---|---|
| Servos | 8 × MG996R (hip roll, hip pitch), 4 × DS3218MG (knees) | 18 × MG996R |
| Size | body 30 × 9 cm, legs 10 + 11 cm, hip height 15 cm | coxa 4.5, femur 8, tibia 14 cm; feet 11.5 cm from the coxa axis; body 10 cm up |
| Mass | 1.56 kg (itemised in `sim/params.py`) | 2.05 kg (1.85 kg light variant) |
| Feet | TPU, μ 0.9 | hard PLA tips, μ 0.45 |
| Power | 2 × XL4016 at 6.0 V (front / rear) | 2 × XL4016 at 6.0 V (left / right) |

**Servos** (`sim/servo.py`). What every servo has:
- datasheet stall torque, no-load speed and stall current, interpolated to the rail voltage;
- the datasheet dead band (MG996R 5 µs, DS3218 3 µs);
- PCA9685 4.88 µs ticks at 50 Hz (0.44° steps on a 180° servo) and one frame of command latency;
- a motor torque that falls linearly with speed;
- gear friction and reflected rotor inertia;
- gear **backlash as a real gap**, with the potentiometer on the output side;
- a noisy, quantised potentiometer;
- the buck converters' 12 A limit, which drops the rail voltage.

The servo internals aren't published, so they are bracketed by three units:

| Unit | MG996R | DS3218MG |
|---|---|---|
| good | datasheet torque, 1.0° lash, quiet pot, 200 Hz loop | 0.4° lash, 330 Hz with damping |
| typical | 85 % torque, 1.5° lash, noisier pot, kicks harder | 95 % torque, 0.6° lash |
| poor | 75 % torque, 2.5° lash, analog-style pulse drive | 90 % torque, 1.0° lash |

An **ideal** run (same motor and gears, no slack, noise or dead band) is the reference: it shows how much of the shake comes from the servos and how much from the gait.

**Gaits** (`sim/gaits.py`): open loop at 50 Hz, the way the firmware would start.
- Feet follow a cycloid in swing and move at constant speed in stance.
- **There is no IMU feedback**, so the numbers are what the mechanics and servos give before any balance tuning.
- The quadruped trots at duty 0.65 (four feet down briefly between steps); duty 0.55 rocked and slipped to half speed.
- The hexapod uses tripod, ripple and wave gaits.

## Results (Kaggle run 2026-12-11, `out/sim/report.md` has every number)

| Typical servos | Speed (sim / commanded) | Body shake | Body rock | Hardest servo, p95 of stall |
|---|---|---|---|---|
| Quadruped trot 1.5 Hz | 11.4 / 11.5 cm/s | 21 °/s | 0.8° | hip pitch (MG996R) 0.70 |
| Quadruped trot 2.0 Hz | **19.3** / 18.5 cm/s | 24 °/s | 0.7° | hip pitch 0.80 |
| Quadruped trot 2.5 Hz | 21.5 / 25.0 cm/s | 41 °/s | 1.8° | hip pitch 0.90 |
| Hexapod ripple 1.0 Hz | 7.3 / 7.5 cm/s | 9 °/s | 0.2° | femur 0.51 |
| Hexapod tripod 1.2 Hz | 11.4 / 12.0 cm/s | 9 °/s | 0.1° | femur 0.55 |
| Hexapod tripod 1.6 Hz | **15.0** / 16.0 cm/s | 10 °/s | 0.2° | femur 0.66 |
| Hexapod tripod 2.0 Hz | 21.2 / 20.0 cm/s | 13 °/s | 0.2° | femur 0.89 |

**Standing still**, worst joint wobble and drive reversals per second (the buzz you hear):

| | good servos | typical | poor |
|---|---|---|---|
| Quadruped | 0.02°, 0/s | 0.03°, 1/s | 0.82° (hip roll), 13/s |
| Hexapod | 0.33° (coxa), 10/s | 0.64° (coxa), 11/s | 1.58° (coxa), 14/s |

### What it means
1. **Top speed is about the same:** both reach ~20 cm/s with their hardest servo at ~0.8-0.9 of stall. At comfortable loads (≤ 0.7) the **hexapod is faster**: 15 cm/s against the quadruped's 11.4 cm/s.
2. **The hexapod walks far smoother:** 9-13 °/s of body shake against the quadruped's 21-24 °/s, and a tenth of the rock.
   - The ideal-servo references split the cause. The hexapod on perfect servos shakes 3.5 °/s, so its MG996Rs add ~60 % of its small shake.
   - The quadruped shakes 24 °/s even on perfect servos: its shake comes from the open-loop trot (two feet down, impacts), not the servos.
3. **The quadruped's MG996R hip pitch, not the knee, is its weak joint.** Every swing has to accelerate that servo's own reflected rotor inertia (~0.003 kg·m², more than the whole leg).
4. **The hexapod's real jitter problem is standing still:** its unloaded coxa servos hunt back and forth inside their gear backlash (0.64°, 11 reversals/s on typical MG996Rs).
   - Fix, simulated: the firmware stops the coxa PWM while the robot stands still. Body shake drops from 5.6 to 1.5 °/s, and the legs settle within ~1°.
   - With poor clones the legs wander ~14°, so buy decent MG996Rs.
5. **The hexapod is robust; the quadruped's trot is fragile.**
   - The hexapod walks at its commanded speed with good, typical, poor and ideal servos alike.
   - The quadruped trot falls to half speed at duty 0.55, and to 9.6 cm/s with stiffer (ideal) servos or with poor clones, which rock it 4.4° with the hip rolls saturated 30 % of the time. An IMU balance loop would help it most; that is tuning time the six days don't have.
6. **Power:** 5.5-10 A per robot while walking, peaks ≤ 10.4 A per buck on typical servos. Poor servos sag the rail to ~5.1 V.

**Verdict:** under ₹10k, for a decent walk without jitter, **the hexapod (18 × MG996R)** wins.
- Walk the tripod at 1.2-1.6 Hz (11-15 cm/s); use 2.0 Hz (21 cm/s) in bursts.
- Relax the coxa servos when standing.
- Buy decent MG996Rs.

This reverses the static sizing in [budget-10k](budget-10k.md), which picked the quadruped for two reasons that don't hold:
- it put half the hexapod's weight on the middle leg (this geometry gives 41 %);
- it couldn't see the quadruped's swing dynamics or how fragile an open-loop trot is.

### Limits
- **Gaits are open loop.** An IMU loop would improve the quadruped the most.
- **Servo internals are estimated** and bracketed (good / typical / poor).
- **Geometry and masses are the design targets.** Re-run with the CAD's exact masses.
- **Test conditions:** a flat floor, no cable drag.
- **Videos** (local, `out/sim/*.mp4`): the floor shows some distant aliasing; cosmetic.

Related: [budget-10k](budget-10k.md) · [servos](servos.md) · [hexapod-budget](hexapod-budget.md)
