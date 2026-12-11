# Quick Robo

Quick robots from NatLabs: small machines on hobby servos, built in days, not months. Each one starts from a reference (a reel, a sketch). We analyse it, size the servos, design our own version in CAD and build it on a Bambu A1.

## Robots

| Robot | Reference | Servos | Status |
|---|---|---|---|
| **Hexapod**: talking "Rocky"-style spider with a round eye screen | [reel](https://www.instagram.com/reel/Dfhx7ztN-jJ/) | 18 × MG996R on a compact build (₹10k budget); full-size option: 6 × DS3225MG + 12 × DS3218MG | **The pick** (2026-12-10; confirmed by simulation and a reality check, 2026-12-11): ESP32-S3, printed body, FlySky CT6B. CAD next |
| **Quadruped**: Spot-style, walks and gets back up after a fall | [reel](https://www.instagram.com/reel/DgaCb0jtQCn/) | 8 × DS3218MG (hips) + 4 × DS3225MG (knees), 270° | Analysed 2026-12-10; parked |

## Docs
- [Reel analysis](docs/reel-analysis.md): the two reference robots, frame by frame.
- [Servos](docs/servos.md): what they use, what we need, torque sizing, power.
- [Build](docs/build.md): how each robot is built: joints, electronics, firmware, get-up, Rocky's voice, reusable code, risks.
- [Plan](docs/plan.md): the 6-day plan and time estimate (both robots).
- [Which robot for ₹10k](docs/budget-10k.md): the static sizing first picked the quadruped with 20 kg knees; the simulation and the reality check overturned that, and the hexapod is the pick.
- [Simulation](docs/simulation.md): both ₹10k designs in MuJoCo with the servos' real limits: speed, servo load, jitter ([report](out/sim/report.md)).
- [Reality check](docs/reality-check.md): what that simulation left out (servo heat, analog MG996Rs, calibration, real buck limits, a heavier build, turning, standing up, floors), a realistic model, and the bench tests that settle the rest ([report](out/reality/report.md)).
- [Hexapod on ₹10k](docs/hexapod-budget.md): the hexapod's budget build: servos, budget, ESP32-S3 and controller notes.
- [Hexapod BOM](docs/bom.md): the shopping list, with the reality-check changes.

## Layout
| Path | What |
|---|---|
| `design/` | Sizing scripts. `servo_sizing.py` is the source of the torque numbers |
| `sim/` | MuJoCo models of both robots with a hobby-servo model; `kaggle_job.py run` runs the study on Kaggle |
| `out/sim/` | Study results: report, charts, numbers (videos stay local) |
| `out/reality/` | Reality-check results (`sim/reality.py`): report, charts, every run in `results.jsonl` |
| `docs/` | Analysis, servo choice, plan |
| `quadruped/`, `hexapod/` | CAD and firmware (coming) |
| `reference/` | The reference reels and frames: local only, not committed |

Run the sizing: `python3 design/servo_sizing.py`

Printable files (STL, STEP, 3MF) are not in this repo yet; what gets published is still to be decided.
