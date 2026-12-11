# Quick Robo ₹10k study: simulated speed, servo load and jitter

Made by `sim/study.py` (MuJoCo, 2 kHz). The servo model (`sim/servo.py`) uses each servo's datasheet torque, speed, current and dead band. On top of that: PCA9685 4.88 µs ticks at 50 Hz, one frame of command latency, potentiometer noise and quantisation, gear backlash as a real gap, and the XL4016 bucks' current limit. Servo internals that aren't published are bracketed as good / typical / poor units (`sim/params.py`). Gaits are open loop, with no IMU feedback.

Masses: quadruped 1.56 kg, hexapod 2.05 kg (light variant 1.85 kg).

![speed](speed.png)

![servo load](servo_load.png)

![standing jitter](standing_jitter.png)

![shake](shake.png)

## Typical servos

| Run | Servos | Speed cm/s (sim / cmd) | Body rock | Shake °/s | Standing jitter (worst, buzz) | Worst servo load p95 | Current |
|---|---|---|---|---|---|---|---|
| Quadruped standing | typical | – | – | 0.5 | 0.03° pitch, 1/s | 0.21 | 2.4 A |
| Quadruped trot 1.5 Hz | typical | **11.4** / 11.5 | 0.8° | 21 | – | 0.70 pitch (peak 1.11, 2% > 0.8) | 5.5 A, peak 6.1 |
| Quadruped trot 2.0 Hz | typical | **19.3** / 18.5 | 0.7° | 24 | – | 0.80 pitch (peak 1.20, 5% > 0.8) | 6.0 A, peak 6.8 |
| Hexapod standing | typical | – | – | 5.6 | 0.64° coxa, 11/s | 0.24 | 4.6 A |
| Hexapod ripple 1.0 Hz | typical | **7.3** / 7.5 | 0.2° | 9 | – | 0.51 femur (peak 1.04, 0% > 0.8) | 6.7 A, peak 6.7 |
| Hexapod tripod 1.2 Hz | typical | **11.4** / 12.0 | 0.1° | 9 | – | 0.55 femur (peak 0.82, 0% > 0.8) | 7.2 A, peak 8.0 |
| Quadruped trot 2.5 Hz | typical | **21.5** / 25.0 | 1.8° | 41 | – | 0.90 pitch (peak 1.20, 8% > 0.8) | 6.9 A, peak 8.3 |
| Hexapod wave 1.0 Hz | typical | **6.5** / 6.0 | 0.4° | 20 | – | 0.76 tibia (peak 1.20, 4% > 0.8) | 8.2 A, peak 9.5 |
| Hexapod tripod 1.6 Hz | typical | **15.0** / 16.0 | 0.2° | 10 | – | 0.66 femur (peak 1.15, 2% > 0.8) | 8.4 A, peak 9.1 |
| Hexapod tripod 2.0 Hz | typical | **21.2** / 20.0 | 0.2° | 13 | – | 0.89 femur (peak 1.20, 7% > 0.8) | 10.2 A, peak 10.4 |
| Hexapod tripod 1.2 Hz (1.8 kg) | typical | **11.7** / 12.0 | 0.1° | 9 | – | 0.49 femur (peak 0.80, 0% > 0.8) | 6.9 A, peak 8.2 |
| Hexapod standing (coxa servos off) | typical | – | – | 1.5 | 0.40° coxa, 4/s | 0.24 | 4.6 A |

## Servo-quality brackets and ideal-servo references

| Run | Servos | Speed cm/s (sim / cmd) | Body rock | Shake °/s | Standing jitter (worst, buzz) | Worst servo load p95 | Current |
|---|---|---|---|---|---|---|---|
| Quadruped trot 2.0 Hz | ideal | **9.6** / 18.5 | 2.2° | 24 | – | 0.60 pitch (peak 1.07, 1% > 0.8) | 5.5 A, peak 5.9 |
| Hexapod tripod 1.2 Hz | ideal | **11.6** / 12.0 | 0.1° | 3 | – | 0.43 femur (peak 0.95, 0% > 0.8) | 6.9 A, peak 8.9 |
| Hexapod ripple 1.0 Hz | ideal | **7.6** / 7.5 | 0.1° | 4 | – | 0.46 femur (peak 1.20, 1% > 0.8) | 6.3 A, peak 7.6 |
| Quadruped standing | good | – | – | 0.4 | 0.02° pitch, 0/s | 0.17 | 2.4 A |
| Quadruped trot 2.0 Hz | good | **19.7** / 18.5 | 0.7° | 22 | – | 0.89 pitch (peak 1.20, 6% > 0.8) | 6.4 A, peak 7.6 |
| Hexapod standing | good | – | – | 4.0 | 0.33° coxa, 10/s | 0.20 | 4.2 A |
| Hexapod ripple 1.0 Hz | good | **7.6** / 7.5 | 0.1° | 10 | – | 0.48 femur (peak 1.04, 0% > 0.8) | 7.1 A, peak 7.1 |
| Hexapod tripod 1.2 Hz | good | **11.9** / 12.0 | 0.1° | 9 | – | 0.50 femur (peak 0.85, 0% > 0.8) | 7.8 A, peak 9.9 |
| Quadruped standing | poor | – | – | 14.9 | 0.82° roll, 13/s | 0.97 | 3.7 A |
| Quadruped trot 2.0 Hz | poor | **9.6** / 18.5 | 4.3° | 63 | – | 1.20 roll (peak 1.20, 30% > 0.8) | 9.0 A, peak 11.6 |
| Hexapod standing | poor | – | – | 21.7 | 1.58° coxa, 14/s | 1.03 | 7.1 A |
| Hexapod ripple 1.0 Hz | poor | **7.1** / 7.5 | 1.1° | 32 | – | 1.20 femur (peak 1.20, 26% > 0.8) | 11.9 A, peak 14.1 |
| Hexapod tripod 1.2 Hz | poor | **13.1** / 12.0 | 0.7° | 27 | – | 1.20 coxa (peak 1.20, 24% > 0.8) | 12.4 A, peak 14.0 |
| Hexapod standing (coxa servos off) | poor | – | – | 14.0 | 1.42° coxa, 1/s | 1.02 | 11.7 A |

## Traces

![trace_hex_stand_LF_coxa.png](trace_hex_stand_LF_coxa.png)

![trace_hex_tripod_1.2Hz_LM_femur.png](trace_hex_tripod_1.2Hz_LM_femur.png)

![trace_quad_stand_LF_pitch.png](trace_quad_stand_LF_pitch.png)

![trace_quad_trot_2.0Hz_LF_knee.png](trace_quad_trot_2.0Hz_LF_knee.png)

![trace_quad_trot_2.0Hz_LF_pitch.png](trace_quad_trot_2.0Hz_LF_pitch.png)

Videos: [hex_ripple_1.0Hz.mp4](hex_ripple_1.0Hz.mp4), [hex_stand.mp4](hex_stand.mp4), [hex_tripod_1.2Hz.mp4](hex_tripod_1.2Hz.mp4), [hex_tripod_1.6Hz.mp4](hex_tripod_1.6Hz.mp4), [quad_trot_1.5Hz.mp4](quad_trot_1.5Hz.mp4), [quad_trot_2.0Hz.mp4](quad_trot_2.0Hz.mp4), [quad_trot_2.5Hz.mp4](quad_trot_2.5Hz.mp4)
