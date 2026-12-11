"""Reality check of the Quick Robo study (2026-12-11).

The founder asked whether the first study (study.py) will hold in real life. This script re-runs both ₹10k
robots with what that study left out, and asks whether the answer (the hexapod walks smoother) survives:

- a "realistic" model built from the research of 2026-12-11 (docs/reality-check.md): analog MG996Rs (one drive
  pulse per 20 ms frame, 0.17 s/60 deg, 86 % torque), a build 20 % heavier than designed, flex in the printed
  parts, per-servo calibration error, XL4016 bucks that collapse near 9 A, lead and bus resistance, gear
  friction that holds a coasting servo;
- one factor at a time around it (servo type, mass, flex, calibration, power, floors, terrain, centre of
  mass, numerics, seeds, mixed batches, 20 kg femurs);
- heat: 30 minutes of continuous walking or standing with a two-node thermal model per servo;
- what the event needs that the first study never ran: turning, strafing, standing up from the floor;
- a gait sweep for each robot at the same 15 cm/s, so neither is judged on an untuned gait.

  python reality.py --out ../out/reality --jobs 4          # everything (Kaggle CPU kernel: kaggle_job.py)
  python reality.py --quick --out /tmp/r --jobs 1          # a few short runs, local smoke test
  python reality.py --report --out ../out/reality          # tables and charts from results.jsonl only
Results stream into results.jsonl, so an interrupted run resumes where it stopped.
"""
import argparse
import json
import os
import time
import traceback

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np

import params as P

# ---------------------------------------------------------------- the runs
BASE = {
    "H12": dict(robot="hex", gait="tripod", f=1.2, stride=0.05, seconds=10.0),
    "H16": dict(robot="hex", gait="tripod", f=1.6, stride=0.05, seconds=10.0),
    "HR": dict(robot="hex", gait="ripple", f=1.0, stride=0.05, seconds=10.0),
    "Q15": dict(robot="quad", gait="trot", f=1.5, stride=0.05, seconds=10.0),
    "Q20": dict(robot="quad", gait="trot", f=2.0, stride=0.06, seconds=10.0),
    "HS": dict(robot="hex", gait="stand", seconds=6.0),
    "QS": dict(robot="quad", gait="stand", seconds=6.0),
    "HSR": dict(robot="hex", gait="stand", seconds=6.0, relax=["coxa"]),
}
BASE_LABEL = {"H12": "Hexapod tripod 1.2 Hz", "H16": "Hexapod tripod 1.6 Hz", "HR": "Hexapod ripple 1.0 Hz",
              "Q15": "Quadruped trot 1.5 Hz", "Q20": "Quadruped trot 2.0 Hz", "HS": "Hexapod standing",
              "QS": "Quadruped standing", "HSR": "Hexapod standing, coxa servos off"}
WALKS = ("H12", "H16", "Q15", "Q20")
STANDS = ("HS", "QS")

TERRAIN_UNEVEN = dict(hfield=dict(n=1001, r=2.5, rms=0.0015, sigma=0.03))
TERRAIN_ROUGH = dict(hfield=dict(n=1001, r=2.5, rms=0.003, sigma=0.02))
OBSTACLES = dict(cables=[0.5, 1.0], cable_r=0.004, mat_x=1.4, mat_h=0.008)


def realistic(robot):
    """Best estimate of the real robots, from the 2026-12-11 research (see params.py and the module docstring)."""
    return dict(quality="real", mass_scale=1.2, flex=(30.0, 0.02),
                calib=dict(offset_deg=1.0, gain_sd=0.05,
                           gain_group=[0.003, -0.003] if robot == "hex" else [0.003, 0.003]),
                buck_limit_a=P.BUCK_LIMIT_REAL_A, r_lead=P.R_LEAD, r_bus=P.R_BUS_DIRECT, gear_fric=0.25)


def thermal(level="mid", ripple="slow"):
    return dict(P.THERMAL[level], T_amb=P.T_AMB, speedup=20.0, ripple=ripple)


# key, label, overrides (dict, or robot -> dict), bases
FACTORS = [
    ("servo_digital", "MG996R as a digital servo (the first study's 'typical')", dict(quality="typical"), WALKS + STANDS),
    ("servo_soft", "analog MG996R with a softer pulse stretcher", dict(quality="real_soft"), WALKS + STANDS),
    ("frame100", "PCA9685 at 100 Hz (analog servos pulse twice as often)", dict(frame_hz=100), WALKS + STANDS),
    ("mass_1.0", "mass as designed (no +20 %)", dict(mass_scale=1.0), WALKS + STANDS),
    ("mass_1.3", "mass +30 %", dict(mass_scale=1.3), WALKS + STANDS),
    ("flex_none", "rigid printed parts", dict(flex=None), WALKS + STANDS),
    ("flex_15", "floppy printed parts (15 N*m/rad)", dict(flex=(15.0, 0.015)), WALKS + STANDS),
    ("flex_100", "stiff printed parts (100 N*m/rad)", dict(flex=(100.0, 0.03)), WALKS + STANDS),
    ("calib_none", "perfect calibration", dict(calib=None), WALKS + STANDS),
    ("calib_2pt", "two-point calibration of every servo", dict(calib=dict(offset_deg=0.7, gain_sd=0.015)), WALKS + STANDS),
    ("calib_pca", "PCA9685 clocks not calibrated (+6 % / -4 %)",
     lambda r: dict(calib=dict(offset_deg=1.0, gain_sd=0.05, gain_group=[0.06, -0.04] if r == "hex" else [0.06, 0.06])),
     WALKS + STANDS),
    ("power_ideal", "ideal power (12 A bucks, no wiring), as in the first study",
     dict(buck_limit_a=12.0, r_lead=0.0, r_bus=0.0), WALKS + STANDS),
    ("power_pca", "servo power through the PCA9685 boards", dict(r_bus=P.R_BUS_PCA), WALKS + STANDS),
    ("power_20a", "20 A buck modules", dict(buck_limit_a=P.BUCK_LIMIT_20A_A), WALKS + STANDS),
    ("brake", "servo brakes its motor inside the dead band", dict(brake=True), WALKS + STANDS),
    ("fric_0", "no extra gear friction when coasting", dict(gear_fric=0.0), WALKS + STANDS),
    ("fric_04", "more gear friction when coasting (0.4)", dict(gear_fric=0.4), WALKS + STANDS),
    ("arm_low", "rotor inertia x0.5", dict(armature=0.0015), WALKS),
    ("arm_high", "rotor inertia x2", dict(armature=0.006), WALKS),
    ("floor_slip", "slippery floor (hexapod PLA tips 0.3, quadruped TPU 0.5)",
     lambda r: dict(foot_mu=0.3 if r == "hex" else 0.5), WALKS),
    ("feet_rubber", "rubber tips on the hexapod (0.9, like the quadruped's TPU)", dict(foot_mu=0.9), ("H12", "H16")),
    ("terrain_uneven", "uneven floor (1.5 mm RMS bumps)", dict(terrain=TERRAIN_UNEVEN), WALKS),
    ("terrain_rough", "rough floor (3 mm RMS bumps)", dict(terrain=TERRAIN_ROUGH), WALKS),
    ("obstacles", "two 8 mm cables and an 8 mm mat edge", dict(terrain=OBSTACLES), WALKS),
    ("com_fwd", "centre of mass 1.5 cm forward", dict(com_shift=0.015), WALKS + STANDS),
    ("dt_fine", "timestep 0.25 ms", dict(dt=0.00025), WALKS),
    ("contact_stiff", "stiffer foot contact", dict(solref=0.002), WALKS),
    ("contact_soft", "softer foot contact", dict(solref=0.008), WALKS),
    ("lash_ring", "gear teeth ring instead of stopping dead", dict(lash_damp=0.3), WALKS),
    ("femur20", "20 kg servos (DS3218MG) on the hexapod femurs", dict(servo_map={"femur": "DS3218MG"}),
     ("H12", "H16", "HR", "HS")),
] + [(f"mixed_{k}", f"a mixed batch #{k}", dict(quality="mixed", analog_share=0.85, speed_spread=(0.7, 1.0), batch_seed=k),
      WALKS + STANDS) for k in (1, 2, 3)] \
  + [(f"seed_{k}", f"seed {k}", dict(seed=k), WALKS + STANDS) for k in (2, 3, 4, 5)]

SCENARIOS = [   # what the event needs that the first study never ran (realistic model)
    ("turn_hex", "Hexapod turning on the spot, 23 deg/s", dict(robot="hex", gait="tripod", f=1.2, yaw_step=0.167, seconds=10.0)),
    ("turn_quad", "Quadruped turning on the spot, 23 deg/s", dict(robot="quad", gait="trot", f=2.0, yaw_step=0.13, seconds=10.0)),
    ("arc_hex", "Hexapod walking a curve", dict(robot="hex", gait="tripod", f=1.6, stride=0.05, yaw_step=0.08, seconds=10.0)),
    ("arc_quad", "Quadruped walking a curve", dict(robot="quad", gait="trot", f=2.0, stride=0.06, yaw_step=0.065, seconds=10.0)),
    ("strafe_hex", "Hexapod walking sideways", dict(robot="hex", gait="tripod", f=1.2, stride_y=0.04, seconds=10.0)),
    ("strafe_quad", "Quadruped walking sideways", dict(robot="quad", gait="trot", f=2.0, stride_y=0.04, seconds=10.0)),
    ("standup_hex", "Hexapod standing up from the floor (2 s)",
     dict(robot="hex", gait="standup", standup=dict(z0=-0.016, T=2.0), seconds=4.0)),
    ("standup_quad", "Quadruped standing up from the floor (2 s)",
     dict(robot="quad", gait="standup", standup=dict(z0=-0.017, T=2.0), seconds=4.0)),
    ("standup_hex_heavy", "Hexapod standing up, +30 % mass",
     dict(robot="hex", gait="standup", standup=dict(z0=-0.016, T=2.0), seconds=4.0, mass_scale=1.3)),
    ("standup_quad_heavy", "Quadruped standing up, +30 % mass",
     dict(robot="quad", gait="standup", standup=dict(z0=-0.017, T=2.0), seconds=4.0, mass_scale=1.3)),
    ("standup_hex_fast", "Hexapod standing up in 1 s",
     dict(robot="hex", gait="standup", standup=dict(z0=-0.016, T=1.0), seconds=3.0)),
]

THERMAL_RUNS = (   # 90 s of simulation = 30 min of use (thermal time x20)
    [(b, "mid", "slow", {}) for b in ("H12", "H16", "HR", "Q15", "Q20", "HS", "QS", "HSR")]
    + [(b, lvl, "slow", {}) for b in ("H12", "Q15", "HS", "QS") for lvl in ("low", "high")]
    + [(b, "mid", "fast", {}) for b in ("H12", "HS")]
    + [(b, "mid", "slow", {"servo_map": {"femur": "DS3218MG"}}) for b in ("H12", "H16", "HS")]
)


def recommended(robot):
    """The realistic robot with the cheap fixes this check recommends: two-point calibration of every servo
    (and both PCA9685 clocks), 20 A buck modules on a thick bus, the PCA9685 at 100 Hz."""
    return dict(realistic(robot), calib=dict(offset_deg=0.7, gain_sd=0.015), buck_limit_a=P.BUCK_LIMIT_20A_A,
                frame_hz=100)


# one realistic factor added to the first study's model at a time: which of them breaks the quadruped's trot?
ADD_ONE = [
    ("analog", "analog drive (one pulse per frame), datasheet speed", dict(quality="real", speed_factor=1.0)),
    ("slow", "slower servo (0.17 s/60 deg), digital", dict(speed_factor=0.82)),
    ("realservo", "the realistic MG996R (analog, slower, 86 % torque)", dict(quality="real")),
    ("mass", "build 20 % heavier", dict(mass_scale=1.2)),
    ("flex", "printed parts flex (30 N*m/rad)", dict(flex=(30.0, 0.02))),
    ("calib", "calibration error (1 deg, 5 %)", lambda r: dict(calib=dict(offset_deg=1.0, gain_sd=0.05,
                                                              gain_group=[0.003, -0.003] if r == "hex" else [0.003, 0.003]))),
    ("power", "XL4016 at 9 A and the wiring", dict(buck_limit_a=P.BUCK_LIMIT_REAL_A, r_lead=P.R_LEAD, r_bus=P.R_BUS_DIRECT)),
    ("gearfric", "gear friction while coasting", dict(gear_fric=0.25)),
]


def followup_runs():
    R = []

    def add(name, group, cfg, **tags):
        c = dict(cfg)
        c.update(name=name, group=group, **tags)
        R.append(c)

    for key, label, ov in ADD_ONE:
        for b in WALKS:
            cfg = BASE[b]
            o = ov(cfg["robot"]) if callable(ov) else ov
            add(f"addone_{key}_{b}", "addone", dict(cfg, **o), base=b, factor=key)
    for key, label, cfg in SCENARIOS:                 # re-run with the body-frame speed measure
        if key.startswith(("turn", "arc", "strafe")):
            add(key, "scenario", dict(realistic(cfg["robot"]), **cfg))
    for b in ("H12", "H16", "HR", "HS", "HSR"):
        cfg = BASE[b]
        add(f"rec_{b}", "rec", dict(cfg, **recommended("hex")), base=b)
        add(f"rec_femur20_{b}", "rec", dict(cfg, **recommended("hex"), servo_map={"femur": "DS3218MG"}), base=b, femur20=True)
    for b in ("Q15", "Q20", "QS"):
        cfg = BASE[b]
        add(f"rec_{b}", "rec", dict(cfg, **recommended("quad")), base=b)
    for b in ("H12", "HS", "Q15", "QS"):              # heat of the recommended builds, 30 min
        cfg = BASE[b]
        c = dict(cfg, **recommended(cfg["robot"]))
        c.update(thermal=thermal(), seconds=90.0)
        add(f"thermal_rec_{b}", "thermal", c, base=b, level="mid", ripple="slow", rec=True)
        if cfg["robot"] == "hex":
            c2 = dict(c, servo_map={"femur": "DS3218MG"})
            add(f"thermal_rec_femur20_{b}", "thermal", c2, base=b, level="mid", ripple="slow", rec=True, femur20=True)
            c3 = dict(c, mass_scale=1.0)
            add(f"thermal_rec_light_{b}", "thermal", c3, base=b, level="mid", ripple="slow", rec=True, light_build=True)
    # optimistic heat bound: a digital servo whose motor current is smooth (fast PWM)
    c = dict(BASE["H12"], **realistic("hex"))
    c.update(quality="typical", thermal=thermal("mid", "fast"), seconds=90.0)
    add("thermal_digital_smooth_H12", "thermal", c, base="H12", level="mid", ripple="fast", digital=True)
    c = dict(BASE["HS"], **realistic("hex"))
    c.update(quality="typical", thermal=thermal("mid", "fast"), seconds=90.0)
    add("thermal_digital_smooth_HS", "thermal", c, base="HS", level="mid", ripple="fast", digital=True)
    return R


def sweeps():
    """Each robot's gait tuned for the same 15 cm/s: frequency, duty, step height and body height."""
    R = []
    for f in (1.5, 2.0, 2.5):
        for duty in (0.6, 0.65, 0.7, 0.75):
            for sh in (0.02, 0.03, 0.04):
                for hgt in (0.13, 0.15):
                    R.append(dict(name=f"sweep_quad_f{f}_d{duty}_s{sh}_h{hgt}", robot="quad", gait="trot", f=f,
                                  duty=duty, stride=round(0.15 * duty / f, 4), step_h=sh, height=hgt, seconds=8.0))
    for gait, duty in (("tripod", 0.5), ("ripple", 2 / 3)):
        for f in (1.2, 1.6, 2.0):
            for sh in (0.02, 0.03, 0.04):
                for hgt in (0.09, 0.10):
                    R.append(dict(name=f"sweep_hex_{gait}_f{f}_s{sh}_h{hgt}", robot="hex", gait=gait, f=f,
                                  stride=round(0.15 * duty / f, 4), step_h=sh, height=hgt, seconds=8.0))
    return R


def all_runs(quick=False):
    R = []

    def add(name, group, cfg, **tags):
        c = dict(cfg)
        c.update(name=name, group=group, **tags)
        R.append(c)

    for b, cfg in BASE.items():
        add(f"orig_{b}", "orig", cfg, base=b)                                       # the first study's model
        add(f"real_{b}", "real", dict(cfg, **realistic(cfg["robot"])), base=b)       # the realistic model
    if quick:
        for c in R:
            c["seconds"] = min(c["seconds"], 4.0)
        add("quick_thermal_H16", "thermal", dict(BASE["H16"], **realistic("hex"), thermal=thermal(), seconds=6.0), base="H16",
            level="mid", ripple="slow")
        add("quick_standup_hex", "scenario", dict(SCENARIOS[6][2], **realistic("hex")))
        return R
    for key, label, ov, bases in FACTORS:
        for b in bases:
            cfg = BASE[b]
            o = ov(cfg["robot"]) if callable(ov) else ov
            c = dict(cfg, **realistic(cfg["robot"]))
            c.update(o)
            if c.get("flex") is None:
                c.pop("flex", None)
            if c.get("calib") is None:
                c.pop("calib", None)
            add(f"{key}_{b}", "factor", c, base=b, factor=key)
    for key, label, cfg in SCENARIOS:
        c = dict(realistic(cfg["robot"]), **cfg)
        add(key, "scenario", c)
    for b, lvl, ripple, extra in THERMAL_RUNS:
        cfg = BASE[b]
        c = dict(cfg, **realistic(cfg["robot"]), **extra)
        c.update(thermal=thermal(lvl, ripple), seconds=90.0)
        tag = "_femur20" if extra.get("servo_map") else ""
        add(f"thermal_{b}_{lvl}_{ripple}{tag}", "thermal", c, base=b, level=lvl, ripple=ripple, femur20=bool(tag))
    for s in sweeps():
        c = dict(s, **realistic(s["robot"]))
        add(s["name"], "sweep", c)
    return R


# ---------------------------------------------------------------- running
def run_one(cfg):
    import study                                     # each worker imports MuJoCo once
    t0 = time.time()
    try:
        m, L, meta = study.simulate(cfg)
    except Exception:
        return dict(name=cfg["name"], group=cfg["group"], error=traceback.format_exc())
    m.update({k: cfg[k] for k in ("group", "base", "factor", "level", "ripple", "femur20", "rec", "light_build", "digital")
              if k in cfg})
    m["mass"] = float(sum(study.build_cfg(cfg, cfg.get("seed", 1))[0].body_mass))
    m["sim_s"] = cfg["seconds"]
    m["cpu_s"] = round(time.time() - t0, 1)
    if "Tw" in L and len(L["Tw"]):                   # a light trace for the heat chart: hottest servo per group
        th = cfg["thermal"]
        idx = np.linspace(0, len(L["t"]) - 1, 360).astype(int)
        names = meta["joints"]
        m["thermal_trace"] = dict(minutes=(L["t"][idx] * th["speedup"] / 60).round(3).tolist())
        for grp in study.GROUPS[cfg["robot"]]:
            j = [i for i, nme in enumerate(names) if nme.endswith(grp)]
            m["thermal_trace"][grp] = L["Tw"][idx][:, j].max(1).round(2).tolist()
            m["thermal_trace"][grp + "_case"] = L["Th"][idx][:, j].max(1).round(2).tolist()
    if cfg["group"] in ("real", "orig", "rec") and cfg.get("base") in ("H12", "H16", "Q15", "Q20", "HS", "QS"):
        m["heat_joint_w"] = dict(zip(meta["joints"], L["heat_s"][L["t"] >= 2.5].mean(0).round(3).tolist()))
    return m


def run(a):
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(a.out, "results.jsonl")
    done = set()
    if os.path.exists(path):
        for line in open(path):
            try:
                r = json.loads(line)
                if "error" not in r:
                    done.add(r["name"])
            except json.JSONDecodeError:
                pass
    runs = followup_runs() if a.set == "followup" else all_runs(a.quick) + ([] if a.quick else followup_runs())
    seen = set()
    runs = [c for c in runs if not (c["name"] in seen or seen.add(c["name"]))]
    todo = [c for c in runs if c["name"] not in done and (not a.only or any(s in c["name"] for s in a.only.split(",")))]
    todo.sort(key=lambda c: -c["seconds"])           # long runs first, so the pool ends evenly
    print(f"{len(todo)} runs to do ({len(done)} already done) on {a.jobs} workers", flush=True)
    t0 = time.time()
    with open(path, "a") as f:
        if a.jobs > 1:
            from multiprocessing import Pool
            with Pool(a.jobs, maxtasksperchild=20) as pool:
                it = pool.imap_unordered(run_one, todo)
                for i, m in enumerate(it, 1):
                    f.write(json.dumps(m) + "\n")
                    f.flush()
                    print(f"[{time.time() - t0:6.0f}s {i}/{len(todo)}] {m['name']}" + (" ERROR" if "error" in m else
                          f" v={m.get('speed_cms', 0):.1f} shake={m.get('vibration_dps', 0):.1f} cpu={m.get('cpu_s')}s"), flush=True)
        else:
            for i, c in enumerate(todo, 1):
                m = run_one(c)
                f.write(json.dumps(m) + "\n")
                f.flush()
                print(f"[{time.time() - t0:6.0f}s {i}/{len(todo)}] {m['name']}" + (" ERROR " + m["error"][-300:] if "error" in m else
                      f" v={m.get('speed_cms', 0):.1f} shake={m.get('vibration_dps', 0):.1f} cpu={m.get('cpu_s')}s"), flush=True)
    report(a)


# ---------------------------------------------------------------- report
def load(out):
    R = {}
    for line in open(os.path.join(out, "results.jsonl")):
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        R[r["name"]] = r
    return R


def worst(r, key="load_p95"):
    g = r.get("groups", {})
    if not g:
        return None, None
    k = max(g, key=lambda x: g[x][key])
    return k, g[k][key]


def hottest(r):
    g = r.get("groups", {})
    if not g:
        return None, 0.0
    k = max(g, key=lambda x: g[x]["heat_slow_w_max"])
    return k, g[k]["heat_slow_w_max"]


def fmt(x, nd=1):
    return "–" if x is None else f"{x:.{nd}f}"


def row_walk(r):
    if r is None:
        return "| – " * 9 + "|"
    if r.get("error"):
        return "| error " + "| " * 8 + "|"
    wk, wl = worst(r)
    hk, hw = hottest(r)
    fell = " **fell**" if r.get("fell") else ""
    return (f"| {fmt(r.get('speed_cms'))} / {fmt(r.get('speed_cmd_cms'))}{fell} | {fmt(r.get('wobble_deg'), 2)}° | "
            f"{fmt(r.get('tremor_deg'), 3)}° | {fmt(r.get('vibration_dps'))} | {fmt(r.get('hum_dps'))} | {wk} {fmt(wl, 2)} | "
            f"{hk} {fmt(hw, 1)} W | {fmt(r.get('current_mean_a'))} A | {fmt(r.get('rail_min_v'), 2)} V |")


def row_stand(r):
    if r is None or r.get("error"):
        return "| – | – | – | – | – | – |"
    g = r.get("groups", {})
    jk = max(g, key=lambda x: g[x]["jitter_deg_max"])
    hk, hw = hottest(r)
    return (f"| {fmt(r.get('tremor_deg'), 3)}° | {fmt(r.get('hum_dps'))} | {jk} {g[jk]['jitter_deg_max']:.2f}°, {g[jk]['buzz_per_s']:.0f}/s | "
            f"{hk} {hw:.1f} W | {fmt(r.get('current_mean_a'))} A | {fmt(r.get('height_mm'), 0)} mm |")


def report(a):
    R = load(a.out)
    L = []
    w = L.append
    w("# Reality check: will the ₹10k study hold in real life?\n")
    w("Made by `sim/reality.py` (2026-12-11). Model changes and sources: [docs/reality-check.md](../../docs/reality-check.md).\n")
    errs = [r for r in R.values() if r.get("error")]
    if errs:
        w(f"**{len(errs)} runs failed:** " + ", ".join(r["name"] for r in errs) + "\n")
    w("Walks are measured over whole gait cycles after the stride ramp. *Rock*: body roll and pitch RMS (the visible "
      "wobble, gait motion included). *Tremor*: body roll and pitch RMS between 3 and 20 Hz (visible twitching). *Shake*: "
      "gyro RMS 8-80 Hz, the first study's measure. *Hum*: gyro RMS 35-120 Hz, the buzz of analog servos pulsing at the frame "
      "rate, which you hear and feel rather than see. *Load*: torque averaged over one 20 ms frame, as a share of stall at "
      "6 V, 95th percentile, worst joint. *Heat*: the hottest servo's mean heat, motor driven in on/off pulses.\n")

    w("## 1. The first study's model against the realistic model\n")
    w("| Run | Model | Speed cm/s (sim / cmd) | Rock | Tremor 3-20 Hz | Shake 8-80 Hz °/s | Hum 35-120 Hz °/s | Worst load p95 | Hottest servo | Current | Rail min |")
    w("|---|---|---|---|---|---|---|---|---|---|---|")
    for b in ("H12", "H16", "HR", "Q15", "Q20"):
        for grp, lab in (("orig", "first study"), ("real", "**realistic**")):
            w(f"| {BASE_LABEL[b]} | {lab} " + row_walk(R.get(f"{grp}_{b}")))
    w("")
    w("| Standing | Model | Tremor 3-20 Hz | Hum °/s | Worst joint wobble, drive reversals | Hottest servo | Current | Body height |")
    w("|---|---|---|---|---|---|---|---|")
    for b in ("HS", "HSR", "QS"):
        for grp, lab in (("orig", "first study"), ("real", "**realistic**")):
            w(f"| {BASE_LABEL[b]} | {lab} " + row_stand(R.get(f"{grp}_{b}")))
    w("")

    if any(n.startswith("addone_") for n in R):
        w("### Which real-world factor breaks the quadruped's trot?\n")
        w("The first study's model with one realistic factor added at a time (speed, rock, tremor).\n")
        w("| Added to the first study's model | Quad trot 1.5 Hz | Quad trot 2.0 Hz | Hex tripod 1.2 Hz | Hex tripod 1.6 Hz |")
        w("|---|---|---|---|---|")

        def c3(r):
            if r is None or r.get("error"):
                return "–"
            return (f"{r['speed_cms']:.1f} cm/s, {r['wobble_deg']:.2f}°, {r['tremor_deg']:.3f}°"
                    + (" **fell**" if r.get("fell") else ""))
        w("| nothing (the first study) | " + " | ".join(c3(R.get(f"orig_{b}")) for b in ("Q15", "Q20", "H12", "H16")) + " |")
        for key, label, ov in ADD_ONE:
            w(f"| {label} | " + " | ".join(c3(R.get(f"addone_{key}_{b}")) for b in ("Q15", "Q20", "H12", "H16")) + " |")
        w("| all of them (the realistic model) | " + " | ".join(c3(R.get(f"real_{b}")) for b in ("Q15", "Q20", "H12", "H16")) + " |")
        w("")

    w("## 2. One factor at a time, around the realistic model\n")
    w("Each row changes one thing. Hexapod tripod 1.6 Hz against quadruped trot 2.0 Hz (the two \"decent speed\" walks), "
      "and the slower pair, tripod 1.2 Hz against trot 1.5 Hz. *Hex smoother?* = less rock and less tremor (or the "
      "quadruped fell).\n")
    w("| Factor | Hex 1.6 Hz: speed, rock, tremor | Quad 2.0 Hz: speed, rock, tremor | Hex 1.2 Hz: speed, rock, tremor | Quad 1.5 Hz: speed, rock, tremor | Hex smoother? |")
    w("|---|---|---|---|---|---|")

    def cell(r):
        if r is None:
            return "–"
        if r.get("error"):
            return "error"
        f = " **fell**" if r.get("fell") else ""
        return f"{fmt(r.get('speed_cms'))} cm/s, {fmt(r.get('wobble_deg'), 2)}°, {fmt(r.get('tremor_deg'), 3)}°{f}"

    def smoother(h, q):
        if not h or not q or h.get("error") or q.get("error"):
            return None
        hs, qs = h.get("tremor_deg", 1e9), q.get("tremor_deg", 1e9)
        hr, qr = h.get("wobble_deg", 1e9), q.get("wobble_deg", 1e9)
        if h.get("fell"):
            return False
        if q.get("fell"):
            return True
        return hs < qs and hr < qr

    tally = []
    rows = [("realistic model", "real")] + [(lab, key) for key, lab, ov, bases in FACTORS if "H16" in bases or "H12" in bases]
    for lab, key in rows:
        rs = {b: R.get(f"{key}_{b}") for b in WALKS}
        s1, s2 = smoother(rs["H16"], rs["Q20"]), smoother(rs["H12"], rs["Q15"])
        verdict = " / ".join("yes" if s else ("no" if s is False else "–") for s in (s1, s2))
        tally += [s for s in (s1, s2) if s is not None]
        w(f"| {lab} | {cell(rs['H16'])} | {cell(rs['Q20'])} | {cell(rs['H12'])} | {cell(rs['Q15'])} | {verdict} |")
    w("")
    if tally:
        w(f"**The hexapod is smoother (less shake and less rock) in {sum(tally)} of {len(tally)} comparisons.**\n")

    w("### Standing still, one factor at a time\n")
    w("| Factor | Hexapod: tremor, hum, worst joint wobble and reversals, hottest servo | Quadruped: same |")
    w("|---|---|---|")

    def scell(r):
        if r is None or r.get("error"):
            return "–"
        g = r["groups"]
        jk = max(g, key=lambda x: g[x]["jitter_deg_max"])
        hk, hw = hottest(r)
        return (f"tremor {r['tremor_deg']:.3f}°, hum {r['hum_dps']:.0f} °/s, {jk} {g[jk]['jitter_deg_max']:.2f}° "
                f"{g[jk]['buzz_per_s']:.0f}/s, {hk} {hw:.1f} W")

    for lab, key in [("realistic model", "real")] + [(lab, key) for key, lab, ov, bases in FACTORS if "HS" in bases]:
        w(f"| {lab} | {scell(R.get(f'{key}_HS'))} | {scell(R.get(f'{key}_QS'))} |")
    w("")

    w("## 3. Heat: 30 minutes of continuous use\n")
    w(f"Two-node model per servo (winding, case), {P.T_AMB:.0f} °C air. Limits: winding {P.T_WINDING_LIMIT:.0f} °C, "
      f"case {P.T_CASE_LIMIT:.0f} °C (the MG996R's rated ambient; PLA brackets soften from 55-60 °C). Thermal parameters "
      "low / mid / high bracket the unknown cooling. *Pulsed* = the analog drive's on/off current (expected); "
      "*smooth* = a high-frequency PWM drive (optimistic).\n")
    w("| Run | Cooling | Drive | Hottest servo after 30 min: winding / case | Minutes to winding 100 °C | Minutes to case 55 °C | Speed fresh / hot |")
    w("|---|---|---|---|---|---|---|")
    for r in sorted([r for r in R.values() if r.get("group") == "thermal" and not r.get("error")],
                    key=lambda r: (r["base"], bool(r.get("digital")), bool(r.get("rec")), bool(r.get("femur20")),
                                   bool(r.get("light_build")), r["level"], r["ripple"])):
        th = r.get("thermal", {})
        g = th.get("groups", {})
        if not g:
            continue
        hk = max(g, key=lambda x: g[x]["winding_end_c"])
        tw = [g[k]["min_to_winding_100"] for k in g if g[k]["min_to_winding_100"] is not None]
        tc = [g[k]["min_to_case_limit"] for k in g if g[k]["min_to_case_limit"] is not None]
        name = BASE_LABEL[r["base"]]
        if r.get("digital"):
            name += ", digital servos, smooth current (optimistic)"
        if r.get("rec"):
            name += ", **recommended build**"
        if r.get("femur20"):
            name += ", 20 kg femurs"
        if r.get("light_build"):
            name += ", as light as designed"
        sp = (f"{th['speed_fresh_cms']:.1f} / {th['speed_hot_cms']:.1f}" if "speed_fresh_cms" in th else "–")
        w(f"| {name} | {r['level']} | {'pulsed' if r['ripple'] == 'slow' else 'smooth'} | {hk} {g[hk]['winding_end_c']:.0f} / "
          f"{g[hk]['case_end_c']:.0f} °C | {fmt(min(tw), 1) if tw else 'never'} | {fmt(min(tc), 1) if tc else 'never'} | {sp} |")
    w("")
    duty = duty_cycles(R)
    if duty:
        w("### How long can it walk before it must rest?\n")
        w("The hottest servo over a 60-minute session of repeated 5-minute cycles: walk for part of each cycle, then sit "
          "with the body on the floor and the leg servos switched off (no heat). The table gives the most walking per cycle "
          f"that keeps the winding under {P.T_WINDING_LIMIT:.0f} °C and the servo case under the bracket's limit: "
          f"{P.T_CASE_LIMIT:.0f} °C for PLA brackets (PLA softens from 55-60 °C), {P.T_CASE_LIMIT_PETG:.0f} °C for PETG "
          "brackets (softens near 80 °C). A fan blowing over the legs is the low-cooling bracket. Heat comes from the 10 s runs.\n")
        w("| Build and walk | PLA brackets | PETG brackets | PETG brackets + fan |")
        w("|---|---|---|---|")
        for lab, cols in duty.items():
            w(f"| {lab} | " + " | ".join(cols.get(l, "–") for l in ("pla", "petg", "petg_fan")) + " |")
        w("")

    w("## 4. What the event needs that the first study never ran\n")
    w("| Scenario | Result | Worst load p95 (max) | Current mean (peak per buck) | Rail min |")
    w("|---|---|---|---|---|")
    for key, label, cfg in SCENARIOS:
        r = R.get(key)
        if r is None or r.get("error"):
            w(f"| {label} | {'error' if r else '–'} | | | |")
            continue
        if "standup" in r:
            s = r["standup"]
            gk = max(s["groups"], key=lambda x: s["groups"][x]["load_p99"])
            res = f"{'stood up' if s['ok'] else '**did not stand up**'}: {s['height_end_mm']:.0f} of {s['target_mm']:.0f} mm"
            w(f"| {label} | {res} | {gk} {s['groups'][gk]['load_p99']:.2f} ({s['groups'][gk]['load_max']:.2f}) | "
              f"{s['current_peak_a']:.1f} A total ({s['buck_peak_a']:.1f}) | {fmt(r.get('rail_min_v'), 2)} V |")
            continue
        wk, wl = worst(r)
        fwd = r.get("speed_body_cms", r["speed_cms"])
        side = r.get("speed_body_y_cms", r["speed_y_cms"])
        if "turn" in key:
            res = f"yaw {r['yaw_rate_dps']:.1f} of {r['yaw_rate_cmd_dps']:.1f} °/s, creeps {fwd:.1f} cm/s"
        elif "strafe" in key:
            res = f"sideways {side:.1f} of {r['speed_y_cmd_cms']:.1f} cm/s, yaw {r['yaw_rate_dps']:.1f} °/s"
        else:
            res = f"forward {fwd:.1f} of {r['speed_cmd_cms']:.1f} cm/s, yaw {r['yaw_rate_dps']:.1f} of {r['yaw_rate_cmd_dps']:.1f} °/s"
        res += f", rock {r['wobble_deg']:.2f}°, tremor {r['tremor_deg']:.3f}°" + (" **fell**" if r.get("fell") else "")
        g = r["groups"]
        w(f"| {label} | {res} | {wk} {wl:.2f} ({g[wk]['load_max']:.2f}) | {r['current_mean_a']:.1f} A ({r['buck_peak_a']:.1f}) | "
          f"{r['rail_min_v']:.2f} V |")
    w("")

    w("## 5. Each robot's best gait at 15 cm/s\n")
    sw = [r for r in R.values() if r.get("name", "").startswith("sweep_") and not r.get("error")]
    for robot, lab in (("quad", "Quadruped"), ("hex", "Hexapod")):
        rs = [r for r in sw if r["robot"] == robot and not r.get("fell") and r.get("speed_cms", 0) >= 12.0]
        rs.sort(key=lambda r: r["wobble_deg"] + 5 * r["tremor_deg"])
        n_all = len([r for r in sw if r["robot"] == robot])
        n_fell = len([r for r in sw if r["robot"] == robot and r.get("fell")])
        allr = [r for r in sw if r["robot"] == robot]
        lo, hi = (min(r["speed_cms"] for r in allr), max(r["speed_cms"] for r in allr)) if allr else (0, 0)
        if rs:
            w(f"**{lab}:** {n_all} gaits tried, {n_fell} fell, {len(rs)} reached at least 12 cm/s (all: {lo:.1f} to {hi:.1f} cm/s). "
              "The five smoothest of those:\n")
        else:
            rs = sorted([r for r in allr if not r.get("fell")], key=lambda r: -r["speed_cms"])
            w(f"**{lab}:** {n_all} gaits tried, {n_fell} fell, **none reached 12 cm/s** (all: {lo:.1f} to {hi:.1f} cm/s). "
              "The five fastest:\n")
        w("| Gait | Speed | Rock | Tremor | Hum | Worst load p95 | Hottest servo |")
        w("|---|---|---|---|---|---|---|")
        for r in rs[:5]:
            wk, wl = worst(r)
            hk, hw = hottest(r)
            w(f"| {r['name'].replace('sweep_', '')} | {r['speed_cms']:.1f} cm/s | {r['wobble_deg']:.2f}° | {r['tremor_deg']:.3f}° | "
              f"{r['hum_dps']:.0f} °/s | {wk} {wl:.2f} | {hk} {hw:.1f} W |")
        w("")
    if any(n.startswith("rec_") for n in R):
        w("## 6. The recommended build\n")
        w("The realistic robot with the cheap fixes: two-point calibration of every servo and both PCA9685 clocks, 20 A "
          "buck modules on a thick bus, the PCA9685 at 100 Hz. Then the same with 20 kg servos (DS3218MG) on the six femurs.\n")
        w("| Run | Build | Speed cm/s (sim / cmd) | Rock | Tremor 3-20 Hz | Shake 8-80 Hz °/s | Hum 35-120 Hz °/s | Worst load p95 | Hottest servo | Current | Rail min |")
        w("|---|---|---|---|---|---|---|---|---|---|---|")
        for b in ("H12", "H16", "HR", "Q15", "Q20"):
            for name, lab in ((f"real_{b}", "realistic"), (f"rec_{b}", "**recommended**"), (f"rec_femur20_{b}", "recommended + 20 kg femurs")):
                if name in R:
                    w(f"| {BASE_LABEL[b]} | {lab} " + row_walk(R.get(name)))
        w("")
        w("| Standing | Build | Tremor 3-20 Hz | Hum °/s | Worst joint wobble, drive reversals | Hottest servo | Current | Body height |")
        w("|---|---|---|---|---|---|---|---|")
        for b in ("HS", "HSR", "QS"):
            for name, lab in ((f"real_{b}", "realistic"), (f"rec_{b}", "**recommended**"), (f"rec_femur20_{b}", "recommended + 20 kg femurs")):
                if name in R:
                    w(f"| {BASE_LABEL[b]} | {lab} " + row_stand(R.get(name)))
        w("")
    open(os.path.join(a.out, "report.md"), "w").write("\n".join(L) + "\n")
    try:
        charts(R, a.out)
    except Exception:
        traceback.print_exc()
    print("report ->", os.path.join(a.out, "report.md"))


def max_walk_share(p0, th, cycle_min=5.0, session_min=60.0, case_limit=P.T_CASE_LIMIT):
    """Largest share of each cycle the hottest servo (heat p0 W while walking, nothing while sitting) can walk
    and stay under the winding and case limits over the session. Heat rises ~1/kt as the magnets warm."""
    best = None
    for share in np.arange(0.05, 1.0001, 0.05):
        Tw = Th = P.T_AMB
        peak_w = peak_c = P.T_AMB
        for k in range(int(session_min * 60)):
            on = (k % int(cycle_min * 60)) < share * cycle_min * 60
            kt = 1.0 + P.A_MAG * (Th - 25.0)
            p = p0 / kt if on else 0.0
            q = (Tw - Th) / th["R_wh"]
            Tw += (p - q) / th["C_w"]
            Th += (q - (Th - P.T_AMB) / th["R_ha"]) / th["C_h"]
            peak_w, peak_c = max(peak_w, Tw), max(peak_c, Th)
        if peak_w <= P.T_WINDING_LIMIT and peak_c <= case_limit:
            best = share
    return best


def duty_cycles(R, cycle_min=5.0):
    """Offline duty-cycle table: realistic and recommended builds, three cooling brackets."""
    out = {}
    rows = [(f"real_{b}", f"{BASE_LABEL[b]}, realistic") for b in ("H12", "H16", "HR", "Q15", "Q20")]
    rows += [(f"rec_{b}", f"{BASE_LABEL[b]}, recommended build") for b in ("H12", "H16", "HR", "Q15", "Q20")]
    rows += [(f"rec_femur20_{b}", f"{BASE_LABEL[b]}, recommended build + 20 kg femurs") for b in ("H12", "H16", "HR")]
    for name, lab in rows:
        r = R.get(name)
        if not r or r.get("error"):
            continue
        hk, p0 = hottest(r)
        cols = {}
        for col, lvl, lim in (("pla", "mid", P.T_CASE_LIMIT), ("petg", "mid", P.T_CASE_LIMIT_PETG),
                              ("petg_fan", "low", P.T_CASE_LIMIT_PETG)):
            s = max_walk_share(p0, P.THERMAL[lvl], cycle_min, case_limit=lim)
            cols[col] = (f"{s * cycle_min * 60:.0f} s of {cycle_min:.0f} min" if s else "under 15 s")
        out[f"{lab} ({hk} {p0:.1f} W)"] = cols
    return out


# ---------------------------------------------------------------- charts (dataviz palette, one axis per chart)
HEX_C, QUAD_C, INK, MUTED, GRID, REF = "#f47230", "#257de0", "#191919", "#666666", "#e6e6e6", "#8c8c8c"


def _style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def _label_ys(ys, gap):
    """Spread label positions apart by at least `gap`, keeping their order."""
    order = sorted(range(len(ys)), key=lambda i: ys[i])
    out = list(ys)
    for k in range(1, len(order)):
        a, b = order[k - 1], order[k]
        if out[b] - out[a] < gap:
            out[b] = out[a] + gap
    return out


def _dot_rows(R, rows, metric, xlabel, title, path):
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9.5, 0.32 * len(rows) + 1.8), dpi=150)
    _style(ax)
    first = {}
    for i, (lab, key) in enumerate(rows):
        y = len(rows) - 1 - i
        for b, c in (("H16", HEX_C), ("Q20", QUAD_C)):
            if key in ("seed", "mixed"):
                vals = [R[n][metric] for n in R if n.startswith(f"{key}_") and n.endswith(f"_{b}") and not R[n].get("error")]
                if key == "seed" and f"real_{b}" in R:
                    vals.append(R[f"real_{b}"][metric])
                if vals:
                    ax.plot([min(vals), max(vals)], [y, y], color=c, linewidth=3, alpha=0.5, solid_capstyle="round")
                continue
            r = R.get(f"{key}_{b}")
            if r and not r.get("error"):
                ax.plot(r[metric], y, "o", color=c, markersize=6, markerfacecolor="white" if r.get("fell") else c)
                first.setdefault(b, (r[metric], y))
    for b, c, lab in (("H16", HEX_C, "hexapod, tripod 1.6 Hz"), ("Q20", QUAD_C, "quadruped, trot 2.0 Hz")):
        if b in first:
            x, y = first[b]
            ax.annotate(lab, (x, y), xytext=(0, 9), textcoords="offset points", ha="center", color=c, fontsize=8.5)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([lab for lab, _ in rows][::-1], fontsize=8.5, color=INK)
    ax.set_xlabel(xlabel, color=MUTED, fontsize=9)
    ax.set_title(title, loc="left", fontsize=10.5, color=INK)
    ax.set_ylim(-0.7, len(rows) - 0.1)
    ax.set_xlim(left=0)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def charts(R, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rows = [("realistic model", "real")] + [(lab, key) for key, lab, ov, bases in FACTORS
                                            if "H16" in bases and not key.startswith(("seed_", "mixed_"))]
    rows += [("seeds 2-5 (range)", "seed"), ("mixed batches (range)", "mixed")]
    _dot_rows(R, rows, "wobble_deg", "Body rock, roll and pitch RMS (°)",
              "Body rock, one change at a time (realistic model)", os.path.join(out, "robustness_rock.png"))
    _dot_rows(R, rows, "tremor_deg", "Body tremor, roll and pitch RMS at 3-20 Hz (°)",
              "Visible tremor, one change at a time (realistic model)", os.path.join(out, "robustness_tremor.png"))
    _dot_rows(R, rows, "speed_cms", "Walking speed (cm/s)",
              "Speed, one change at a time (realistic model)", os.path.join(out, "robustness_speed.png"))

    # heat over time, capped where a real servo would already be damaged
    lines = [("thermal_H12_mid_slow", "Hexapod walking, tripod 1.2 Hz", HEX_C, "-"),
             ("thermal_HS_mid_slow", "Hexapod standing", HEX_C, "--"),
             ("thermal_rec_femur20_H12", "Hexapod, recommended + 20 kg femurs, walking", HEX_C, ":"),
             ("thermal_Q15_mid_slow", "Quadruped walking, trot 1.5 Hz", QUAD_C, "-"),
             ("thermal_QS_mid_slow", "Quadruped standing", QUAD_C, "--")]
    T_MAX, X_MAX = 150.0, 15.0
    fig, ax = plt.subplots(figsize=(9.5, 5.2), dpi=150)
    _style(ax)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.axhline(P.T_WINDING_LIMIT, color=REF, linewidth=1)
    ax.text(X_MAX, P.T_WINDING_LIMIT - 3, f"winding limit {P.T_WINDING_LIMIT:.0f} °C ", color=MUTED, fontsize=8.5,
            ha="right", va="top")
    ends, labels = [], []
    for name, lab, c, ls in lines:
        r = R.get(name)
        if not r or "thermal_trace" not in r:
            continue
        tr = r["thermal_trace"]
        grp = max((k for k in tr if k != "minutes" and not k.endswith("_case")), key=lambda k: max(tr[k]))
        m = np.array(tr["minutes"])
        T = np.array(tr[grp])
        keep = m <= X_MAX
        m, T = m[keep], T[keep]
        cut = np.argmax(T >= T_MAX) if (T >= T_MAX).any() else len(T)
        ax.plot(m[:cut + 1], np.minimum(T[:cut + 1], T_MAX), color=c, linestyle=ls, linewidth=2)
        if cut < len(T):                               # left the chart: label where it leaves
            ends.append((m[cut], T_MAX))
        else:
            ends.append((m[-1], T[-1]))
        labels.append((f"{lab} ({grp})", c))
    ys = _label_ys([e[1] for e in ends], 6.0)
    for (x, y0), y, (lab, c) in zip(ends, ys, labels):
        ax.text(x + 0.15, y, lab, color=c, fontsize=8, va="center")
    ax.set_xlim(0, X_MAX + 7.5)
    ax.set_ylim(25, T_MAX + 8)
    ax.set_xlabel("Minutes of continuous use", color=MUTED, fontsize=9)
    ax.set_ylabel("Hottest servo winding (°C)", color=MUTED, fontsize=9)
    ax.set_title("Servo heat, realistic model, mid cooling, 30 °C air", loc="left", fontsize=10.5, color=INK)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "heat.png"))
    plt.close(fig)

    # minutes until the first limit (case 55 °C or winding 100 °C): mid cooling dot, low..high range
    rows = [("Hexapod walking, tripod 1.2 Hz", "H12", {}), ("Hexapod standing", "HS", {}),
            ("Hexapod, recommended build, walking", "H12", {"rec": True}),
            ("Hexapod, recommended + 20 kg femurs, walking", "H12", {"rec": True, "femur20": True}),
            ("Hexapod, recommended build, standing", "HS", {"rec": True}),
            ("Quadruped walking, trot 1.5 Hz", "Q15", {}), ("Quadruped standing", "QS", {}),
            ("Quadruped, recommended build, walking", "Q15", {"rec": True})]

    def first_limit(r):
        g = r["thermal"]["groups"]
        ts = [v for k in g for v in (g[k]["min_to_case_limit"], g[k]["min_to_winding_100"]) if v is not None]
        return min(ts) if ts else r["thermal"]["minutes"]

    th = [r for r in R.values() if r.get("group") == "thermal" and not r.get("error") and r.get("thermal")]
    fig, ax = plt.subplots(figsize=(9.5, 0.45 * len(rows) + 1.6), dpi=150)
    _style(ax)
    shown = []
    for i, (lab, b, want) in enumerate(rows):
        y = len(rows) - 1 - i
        sel = [r for r in th if r["base"] == b and bool(r.get("rec")) == bool(want.get("rec"))
               and bool(r.get("femur20")) == bool(want.get("femur20")) and not r.get("light_build")
               and not r.get("digital") and r["ripple"] == "slow"]
        mid = [first_limit(r) for r in sel if r["level"] == "mid"]
        rng = [first_limit(r) for r in sel]
        c = HEX_C if b.startswith("H") else QUAD_C
        if len(rng) > 1:
            ax.plot([min(rng), max(rng)], [y, y], color=c, linewidth=3, alpha=0.45, solid_capstyle="round")
        if mid:
            ax.plot(mid[0], y, "o", color=c, markersize=7)
            ax.text(mid[0], y + 0.22, f"{mid[0]:.1f} min", color=c, fontsize=8, ha="center")
            shown.append(lab)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows][::-1], fontsize=8.5, color=INK)
    ax.set_xlabel("Minutes of continuous use until the hottest servo's case reaches 55 °C or its winding 100 °C",
                  color=MUTED, fontsize=9)
    ax.set_title("How long before the servos are too hot (dot: mid cooling; bar: fan to enclosed)",
                 loc="left", fontsize=10.5, color=INK)
    ax.set_xlim(left=0)
    ax.set_ylim(-0.6, len(rows) - 0.2)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "heat_minutes.png"))
    plt.close(fig)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "reality"))
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2)))
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--only", help="comma-separated substrings of run names")
    ap.add_argument("--report", action="store_true", help="only re-make report.md and the charts")
    ap.add_argument("--set", default="all", choices=("all", "followup"), help="followup: only the follow-up runs")
    a = ap.parse_args()
    if a.report:
        report(a)
    else:
        run(a)
