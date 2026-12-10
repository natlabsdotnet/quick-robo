# Quick Robo

Quick robots from NatLabs: small machines on hobby servos, built in days, not months. Each one starts from a reference (a reel, a sketch). We analyse it, size the servos, design our own version in CAD and build it on a Bambu A1.

## Robots

| Robot | Reference | Servos | Status |
|---|---|---|---|
| **Quadruped**: Spot-style, walks and gets back up after a fall | [reel](https://www.instagram.com/reel/DgaCb0jtQCn/) | 8 × DS3218MG (hips) + 4 × DS3225MG (knees), 270° | Analysed and planned 2026-12-10. CAD next |
| **Hexapod**: talking "Rocky"-style spider with a round eye screen | [reel](https://www.instagram.com/reel/Dfhx7ztN-jJ/) | 6 × DS3225MG (femurs) + 12 × DS3218MG (coxa, tibia), 270° | Analysed and planned 2026-12-10. CAD next |

## Docs
- [Reel analysis](docs/reel-analysis.md): the two reference robots, frame by frame.
- [Servos](docs/servos.md): what they use, what we need, torque sizing, power.
- [Build](docs/build.md): how each robot is built: joints, electronics, firmware, get-up, Rocky's voice, reusable code, risks.
- [Plan](docs/plan.md): the 6-day plan and time estimate.

## Layout
| Path | What |
|---|---|
| `design/` | Sizing scripts. `servo_sizing.py` is the source of the torque numbers |
| `docs/` | Analysis, servo choice, plan |
| `quadruped/`, `hexapod/` | CAD and firmware (coming) |
| `reference/` | The reference reels and frames: local only, not committed |

Run the sizing: `python3 design/servo_sizing.py`

Printable files (STL, STEP, 3MF) are not in this repo yet; what gets published is still to be decided.
