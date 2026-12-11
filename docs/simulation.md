# Simulation: the two ₹10k robots, speed and jitter

2026-12-11. The founder asked: "build both in simulation with exact constraints so i can see how much jitter or speed we are dealing with".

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

## Results

See `out/sim/report.md` for every number. The summary follows.

Related: [budget-10k](budget-10k.md) · [servos](servos.md) · [hexapod-budget](hexapod-budget.md)
