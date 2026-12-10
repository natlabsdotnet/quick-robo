"""Static joint-torque sizing for the two Quick Robo robots.

Source of truth for the servo numbers in docs/servos.md. Run: python3 design/servo_sizing.py

Geometry and mass are estimates from the reference reels (measured against the
40 mm aluminium mid-shell of the DS3218, M3 screw heads and the 1.28" round
display; see docs/reel-analysis.md), so every case runs over a low / mid / high
mass. Torques are quasi-static (gravity only) times a dynamic factor for gait
accelerations and foot impacts. Servos are compared at the servo-rail voltage,
interpolating the two datasheet points.

Units: lengths in metres, mass in kg, torque in kg*cm (hobby-servo units).
"""

from math import sqrt

G = 9.81
KGCM = 0.0980665  # N*m per kg*cm
RAIL_V = 6.0  # one buck-regulated servo rail; DS32xx max is 6.8 V

# Datasheet stall torque (kg*cm) at two voltages, and stall current (A) at the
# higher one. Sources in docs/servos.md.
SERVOS = {
    "MG996R": {"v": (4.8, 6.0), "t": (9.4, 11.0), "stall_a": 2.5, "vmax": 7.2},
    "DS3218MG": {"v": (5.0, 6.8), "t": (18.0, 21.5), "stall_a": 2.2, "vmax": 6.8},
    "DS3218 PRO": {"v": (5.0, 6.8), "t": (21.0, 23.5), "stall_a": None, "vmax": 6.8},
    "DS3225MG": {"v": (5.0, 6.8), "t": (21.0, 24.5), "stall_a": 2.3, "vmax": 6.8},
    "SER0066 (FT6325M)": {"v": (6.0, 7.4), "t": (20.5, 25.0), "stall_a": 3.5, "vmax": 8.4},
}


def stall_at(name, v=RAIL_V):
    s = SERVOS[name]
    (v0, v1), (t0, t1) = s["v"], s["t"]
    v = min(v, s["vmax"])
    return t0 + (t1 - t0) * (v - v0) / (v1 - v0)


def two_link_knee_offset(l1, l2, h):
    """Horizontal knee offset from the hip-foot line when the foot is straight
    below the hip at depth h (planar two-link leg)."""
    y = (l2**2 - l1**2 - h**2) / (2 * h)
    return sqrt(max(l1**2 - y**2, 0.0))


def quadruped(mass, l1, l2, h, roll_offset, dyn):
    """12-servo Spot-style quadruped: hip roll, hip pitch, knee per leg."""
    w = mass * G
    xk = two_link_knee_offset(l1, l2, h)
    cases = {}
    for name, legs_down in (("stand (4 legs)", 4), ("trot (2 legs)", 2)):
        f = w / legs_down
        cases[name] = {"hip_roll": f * roll_offset, "hip_pitch": f * 0.02, "knee": f * xk}
    # Getting up from a crouch: hip height 0.6 h, all four legs, accelerating.
    f = w / 4
    cases["stand-up from crouch"] = {"hip_roll": f * roll_offset, "hip_pitch": f * 0.03, "knee": f * two_link_knee_offset(l1, l2, 0.6 * h)}
    # Self-righting: the two ground-side legs lever the body over its long edge.
    # Rolling the body needs m*g*(half body height); legs push at ~0.6 of full leg length.
    half_body_h, lever = 0.05, 0.6 * (l1 + l2)
    f_push = w * half_body_h / lever / 2
    cases["self-right (roll over)"] = {"hip_roll": f_push * lever, "hip_pitch": f_push * lever, "knee": f_push * l2}
    return {c: {j: t * dyn / KGCM for j, t in v.items()} for c, v in cases.items()}, xk


def hexapod(mass, coxa, femur_reach, tibia_slant, dyn):
    """18-servo hexapod: coxa (yaw), femur (pitch), tibia (pitch) per leg.

    femur_reach: horizontal distance femur axis -> foot; tibia_slant: knee -> foot.
    In a tripod the lone middle leg on one side balances the front and rear legs
    on the other, so statically it carries half the weight and they carry a
    quarter each.
    """
    w = mass * G
    cases = {}
    for name, share in (("stand (6 legs)", 1 / 6), ("tripod, front/rear leg", 1 / 4), ("tripod, middle leg", 1 / 2), ("front pair raised (4 legs)", 0.3)):
        f = w * share
        cases[name] = {
            "coxa": 0.3 * f * (coxa + femur_reach),  # friction-limited sideways push
            "femur": f * femur_reach,
            "tibia": f * tibia_slant,
        }
    return {c: {j: t * dyn / KGCM for j, t in v.items()} for c, v in cases.items()}


def table(title, results, joints):
    print(f"\n{title}")
    print(f"  {'case':28s}" + "".join(f"{j:>12s}" for j in joints))
    for case, tq in results.items():
        print(f"  {case:28s}" + "".join(f"{tq[j]:10.1f}kc" for j in joints))


def verdict(results, joints, picks):
    print("  worst case vs stall at the rail (ratio = required / stall; keep under ~0.7):")
    for j in joints:
        need = max(r[j] for r in results.values())
        cells = "  ".join(f"{s} {need / stall_at(s):.2f}" for s in picks)
        print(f"    {j:10s} {need:5.1f} kc | {cells}")


def main():
    print(f"Quick Robo servo sizing. kc = kg*cm, dynamic factor included. Servo rail {RAIL_V} V.")
    print("Stall torque at the rail:")
    for s in SERVOS:
        print(f"  {s:18s} {stall_at(s):5.1f} kc")

    # Quadruped: body ~37 x 12 cm, legs ~12 + 13 cm, hip height ~18 cm, 1.6-2.4 kg
    for label, m in (("low", 1.6), ("mid", 2.0), ("high", 2.4)):
        res, xk = quadruped(mass=m, l1=0.12, l2=0.13, h=0.18, roll_offset=0.055, dyn=1.75)
        table(f"QUADRUPED, {label} mass {m} kg (knee offset {xk * 100:.1f} cm at 18 cm hip height, dyn x1.75)", res, ("hip_roll", "hip_pitch", "knee"))
        verdict(res, ("hip_roll", "hip_pitch", "knee"), ("MG996R", "DS3218MG", "DS3218 PRO", "DS3225MG"))

    # Hexapod: coxa ~5 cm, foot ~15 cm out from the coxa axis at rest (the reference
    # creator's REST_REACH = 150 mm), so ~10 cm femur reach; tibia slant ~5 cm; 2.2-3.2 kg.
    # Slow, statically stable tripod gait: dynamic factor 1.3.
    for label, m in (("low", 2.2), ("mid", 2.6), ("high", 3.2)):
        res = hexapod(mass=m, coxa=0.05, femur_reach=0.10, tibia_slant=0.05, dyn=1.3)
        table(f"HEXAPOD, {label} mass {m} kg (femur reach 10 cm, dyn x1.3)", res, ("coxa", "femur", "tibia"))
        verdict(res, ("coxa", "femur", "tibia"), ("MG996R", "DS3218MG", "SER0066 (FT6325M)", "DS3225MG"))

    mg996r_variants()


def mg996r_variants():
    """What it takes to build each robot on MG996R (founder's question, 2026-12-10).

    Hexapod gaits by the worst single-leg share of body weight: tripod 0.5 (the
    lone middle leg), ripple ~0.375 (four feet down), wave ~0.3 (five feet down).
    """
    mg = stall_at("MG996R")
    print(f"\nMG996R VARIANTS (ratio = load / MG996R stall {mg:.1f} kc at the rail)")
    for label, m, coxa, reach, slant in (("hexapod, reel size", 2.2, 0.05, 0.10, 0.05),
                                         ("hexapod, compact", 1.8, 0.045, 0.07, 0.035)):
        for gait, share in (("tripod", 0.5), ("ripple", 0.375), ("wave", 0.3)):
            f = m * G * share
            loads = {"coxa": 0.3 * f * (coxa + reach), "femur": f * reach, "tibia": f * slant}
            cells = "  ".join(f"{j} {t * 1.3 / KGCM / mg:.2f}" for j, t in loads.items())
            print(f"  {label:20s} {m} kg, femur reach {reach * 100:.0f} cm, {gait:6s}: {cells}")
    for label, m, l1, l2, h in (("quadruped, reel size", 2.0, 0.12, 0.13, 0.18),
                                ("quadruped, ~70 % mini", 1.3, 0.09, 0.09, 0.13)):
        res, _ = quadruped(mass=m, l1=l1, l2=l2, h=h, roll_offset=0.045, dyn=1.75)
        worst = {j: max(r[j] for r in res.values()) / mg for j in ("hip_roll", "hip_pitch", "knee")}
        print(f"  {label:20s} {m} kg, legs {l1 * 100:.0f}+{l2 * 100:.0f} cm, worst case: "
              + "  ".join(f"{j} {v:.2f}" for j, v in worst.items()))


if __name__ == "__main__":
    main()
