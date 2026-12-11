"""Quick Robo ₹10k study: the quadruped (20 kg knees + MG996R hips) against the hexapod (18 x MG996R).

How fast does each one really walk, how hard do the servos work, and how much do they jitter? Run:
  python study.py --out ../out/sim            # every run, plots, videos, report (Kaggle, per standing order 8)
  python study.py --quick --no-video --out /tmp/q   # short local smoke test

Each run steps MuJoCo at 2 kHz with the hobby-servo model in servo.py: PCA9685 ticks, one frame of latency,
pot noise, dead band, backlash, the motor torque-speed line and the buck current limit. The ESP32 sends new
targets at 50 Hz from open-loop gaits (gaits.py). Nothing closes the loop on the IMU, so what you see is what
the servos and the mechanics do by themselves.
"""
import argparse
import json
import os
import time
from math import asin, atan2, degrees

import numpy as np
import mujoco

import gaits
import params as P
import robots
from servo import ServoBank

GROUPS = {"quad": ("roll", "pitch", "knee"), "hex": ("coxa", "femur", "tibia")}
LABEL = {"quad": "Quadruped", "hex": "Hexapod"}


def runs(quick=False):
    """Typical servos unless `quality` says otherwise. 'ideal' runs are references: the same robot on perfect
    servos, which shows how much of the shake comes from the servos and how much from the gait."""
    R = []
    add = lambda **k: R.append(k)
    sec_walk, sec_stand = (5.0, 3.0) if quick else (10.0, 6.0)
    add(name="quad_stand", robot="quad", gait="stand", seconds=sec_stand)
    add(name="quad_trot_1.5Hz", robot="quad", gait="trot", f=1.5, stride=0.05, seconds=sec_walk, video=True)
    add(name="quad_trot_2.0Hz", robot="quad", gait="trot", f=2.0, stride=0.06, seconds=sec_walk, video=True)
    add(name="hex_stand", robot="hex", gait="stand", seconds=sec_stand, video=not quick)
    add(name="hex_ripple_1.0Hz", robot="hex", gait="ripple", f=1.0, stride=0.05, seconds=sec_walk, video=True)
    add(name="hex_tripod_1.2Hz", robot="hex", gait="tripod", f=1.2, stride=0.05, seconds=sec_walk, video=True)
    if quick:
        return R
    add(name="quad_trot_2.5Hz", robot="quad", gait="trot", f=2.5, stride=0.07, duty=0.7, seconds=sec_walk, video=True)
    add(name="hex_wave_1.0Hz", robot="hex", gait="wave", f=1.0, stride=0.05, seconds=sec_walk)
    add(name="hex_tripod_1.6Hz", robot="hex", gait="tripod", f=1.6, stride=0.05, seconds=sec_walk, video=True)
    add(name="hex_tripod_2.0Hz", robot="hex", gait="tripod", f=2.0, stride=0.05, seconds=sec_walk)
    add(name="hex_tripod_1.2Hz_light", robot="hex", gait="tripod", f=1.2, stride=0.05, seconds=sec_walk, light=True)
    add(name="hex_stand_coxa_off", robot="hex", gait="stand", seconds=sec_stand, relax=["coxa"])
    add(name="hex_stand_coxa_off_poor", robot="hex", gait="stand", seconds=sec_stand, relax=["coxa"], quality="poor")
    add(name="quad_trot_2.0Hz_ideal", robot="quad", gait="trot", f=2.0, stride=0.06, seconds=sec_walk, quality="ideal")
    add(name="hex_tripod_1.2Hz_ideal", robot="hex", gait="tripod", f=1.2, stride=0.05, seconds=sec_walk, quality="ideal")
    add(name="hex_ripple_1.0Hz_ideal", robot="hex", gait="ripple", f=1.0, stride=0.05, seconds=sec_walk, quality="ideal")
    for qual in ("good", "poor"):                 # servo-quality brackets around "typical"
        add(name=f"quad_stand_{qual}", robot="quad", gait="stand", seconds=sec_stand, quality=qual)
        add(name=f"quad_trot_2.0Hz_{qual}", robot="quad", gait="trot", f=2.0, stride=0.06, seconds=sec_walk, quality=qual)
        add(name=f"hex_stand_{qual}", robot="hex", gait="stand", seconds=sec_stand, quality=qual)
        add(name=f"hex_ripple_1.0Hz_{qual}", robot="hex", gait="ripple", f=1.0, stride=0.05, seconds=sec_walk, quality=qual)
        add(name=f"hex_tripod_1.2Hz_{qual}", robot="hex", gait="tripod", f=1.2, stride=0.05, seconds=sec_walk, quality=qual)
    return R


def build(robot, quality="typical", light=False):
    qof = lambda m: P.QUALITY[m][quality]
    if robot == "quad":
        xml, meta = robots.quadruped(qof)
    else:
        xml, meta = robots.hexapod(qof, body_mass=P.HEX_LIGHT_BODY_MASS if light else None)
    model = mujoco.MjModel.from_xml_string(xml)
    meta["qualities"] = [qof(m) for m in meta["models"]]
    return model, meta


def addresses(model, meta):
    j = meta["joints"]
    qm = np.array([model.joint(f"{n}_m").qposadr[0] for n in j])
    qb = np.array([model.joint(f"{n}_b").qposadr[0] for n in j])
    vm = np.array([model.joint(f"{n}_m").dofadr[0] for n in j])
    vb = np.array([model.joint(f"{n}_b").dofadr[0] for n in j])
    act = np.array([model.actuator(n).id for n in j])
    return qm, qb, vm, vb, act


def ik_selftest():
    """IK against MuJoCo's forward kinematics, both robots, nominal and shifted feet."""
    worst = 0.0
    for robot in ("quad", "hex"):
        model, meta = build(robot)
        data = mujoco.MjData(model)
        qm, qb, *_ = addresses(model, meta)
        for shift in ((0, 0, 0), (0.03, 0, 0.02), (-0.03, 0.01, 0.0), (0.0, -0.015, -0.02)):
            g = gaits.Gait(robot, "stand")
            g.feet = {k: v + np.array(shift) for k, v in g.feet.items()}
            ang = g.joint_targets(0.0, meta["joints"])
            data.qpos[:] = 0
            data.qpos[3] = 1.0
            data.qpos[qm] = ang
            mujoco.mj_kinematics(model, data)
            for leg, foot in zip(meta["legs"], meta["feet"]):
                err = np.linalg.norm(data.site(foot).xpos - g.feet[leg])
                worst = max(worst, err)
    assert worst < 1e-4, f"IK self-test failed: {worst * 1000:.3f} mm"
    return worst


def band_rms(x, fs, lo, hi):
    """RMS of x (n, ...) between lo and hi Hz along axis 0."""
    x = x - x.mean(axis=0)
    X = np.fft.rfft(x, axis=0)
    f = np.fft.rfftfreq(x.shape[0], 1 / fs)
    X[(f < lo) | (f > hi)] = 0
    return np.sqrt(np.mean(np.fft.irfft(X, n=x.shape[0], axis=0) ** 2, axis=0))


def euler(quat):
    w, x, y, z = quat
    roll = atan2(2 * (w * x + y * z), 1 - 2 * (x * x + y * y))
    pitch = asin(max(-1.0, min(1.0, 2 * (w * y - z * x))))
    yaw = atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))
    return roll, pitch, yaw


def simulate(cfg, out=None, video=False, seed=1):
    robot, quality = cfg["robot"], cfg.get("quality", "typical")
    model, meta = build(robot, quality, cfg.get("light", False))
    data = mujoco.MjData(model)
    qm, qb, vm, vb, act = addresses(model, meta)
    joints = meta["joints"]
    n = len(joints)
    bank = ServoBank(meta["models"], meta["qualities"], meta["groups"], seed=seed)
    g = gaits.Gait(robot, cfg["gait"], cfg.get("f", 1.0), cfg.get("stride", 0.0), duty=cfg.get("duty"))
    height = meta["height"]
    foot_r = P.QUAD["foot_r"] if robot == "quad" else P.HEX["foot_r"]

    ang0 = g.joint_targets(0.0, joints)
    data.qpos[2] = height + foot_r + 0.002
    data.qpos[3] = 1.0
    data.qpos[qm] = ang0
    mujoco.mj_forward(model, data)
    pending = bank.angle_to_pulse(ang0)
    bank.receive(pending)
    tau_nom = bank.stall_torque(P.RAIL_V)

    steps_per_frame = int(round(1 / (P.FRAME_HZ * P.PHYS_DT)))
    sample_every = int(round(1 / (P.SAMPLE_HZ * P.PHYS_DT)))
    nsteps = int(cfg["seconds"] / P.PHYS_DT)
    log = {k: [] for k in ("t", "pos", "rpy", "gyro", "acc", "q", "target", "load", "i_group", "v_group")}
    fell_at = None
    writer = renderer = None
    if video and out:
        import imageio
        renderer = mujoco.Renderer(model, height=480, width=640)
        writer = imageio.get_writer(os.path.join(out, f"{cfg['name']}.mp4"), fps=30, quality=7, macro_block_size=8)
        next_frame = 0.0
    relax = None
    if cfg.get("relax"):
        relax = np.array([i for i, nme in enumerate(joints) if any(nme.endswith(r) for r in cfg["relax"])])
    rev0 = None
    t_window = (g.t_start + P.RAMP_S + 1.0) if cfg["gait"] != "stand" else 1.0

    for k in range(nsteps):
        t = data.time
        if k % steps_per_frame == 0:
            bank.receive(pending)                           # last frame's command arrives now
            pending = bank.angle_to_pulse(g.joint_targets(t, joints))
        q_out = data.qpos[qm] + data.qpos[qb]
        w_m = data.qvel[vm]
        tau, cur, i_group = bank.step(t, q_out, w_m, w_m + data.qvel[vb])
        if relax is not None and t > 1.0:                # firmware stops the PWM to these servos: motor off
            tau[relax] = 0.0
        data.ctrl[act] = tau
        mujoco.mj_step(model, data)
        if rev0 is None and t >= t_window:
            rev0 = bank.reversals.copy()
        if k % sample_every == 0:
            rpy = euler(data.qpos[3:7])
            log["t"].append(t)
            log["pos"].append(data.qpos[0:3].copy())
            log["rpy"].append(rpy)
            log["gyro"].append(data.sensor("gyro").data.copy())
            log["acc"].append(data.sensor("accel").data.copy())
            log["q"].append(q_out.copy())
            log["target"].append(bank.target.copy())
            log["load"].append(np.abs(tau) / tau_nom)
            log["i_group"].append(i_group.copy())
            log["v_group"].append(bank.v_group.copy())
            tilt = degrees(np.arccos(np.clip(np.cos(rpy[0]) * np.cos(rpy[1]), -1, 1)))
            if fell_at is None and (tilt > 45 or data.qpos[2] < 0.45 * height):
                fell_at = t
        if writer is not None and t >= next_frame:
            renderer.update_scene(data, camera="track")
            writer.append_data(overlay(renderer.render(), cfg, log))
            next_frame += 1 / 30
        if fell_at is not None and t > fell_at + 0.5:
            break
    if writer is not None:
        writer.close()
        renderer.close()

    L = {k: np.array(v) for k, v in log.items()}
    m = metrics(cfg, meta, L, bank, rev0, t_window, fell_at, g)
    return m, L, meta


def overlay(img, cfg, log):
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return img
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    t = np.array(log["t"])
    x = np.array(log["pos"])[:, 0] if log["pos"] else np.zeros(1)
    v = 0.0
    if len(t) > 500:
        v = (x[-1] - x[-500]) / (t[-1] - t[-500]) * 100
    label = f"{LABEL[cfg['robot']]}  {cfg['gait']}" + (f" {cfg['f']} Hz" if cfg["gait"] != "stand" else "")
    q = cfg.get("quality", "typical")
    lines = [label, f"servos: {q}   speed {v:4.1f} cm/s   t {t[-1] if len(t) else 0:4.1f} s"]
    d.rectangle((8, 8, 330, 52), fill=(20, 20, 20))
    for i, s in enumerate(lines):
        d.text((16, 14 + 18 * i), s, fill=(240, 240, 240))
    return np.asarray(im)


def metrics(cfg, meta, L, bank, rev0, t_window, fell_at, g):
    t = L["t"]
    w = t >= t_window
    if fell_at is not None:
        w &= t < fell_at
    fs = P.SAMPLE_HZ
    res = dict(name=cfg["name"], robot=cfg["robot"], gait=cfg["gait"], f=cfg.get("f"), stride=cfg.get("stride"),
               duty=(g.duty if cfg["gait"] != "stand" else None),
               quality=cfg.get("quality", "typical"), light=cfg.get("light", False), fell=fell_at is not None,
               fell_at=fell_at, mass=None)
    if w.sum() < fs // 4:                             # fell before the window started (or too short)
        res.update(speed_cms=0.0, speed_cmd_cms=g.speed_cmd() * 100)
        return res
    tw = t[w]
    pos, rpy = L["pos"][w], L["rpy"][w]
    dur = tw[-1] - tw[0]
    res["speed_cmd_cms"] = g.speed_cmd() * 100
    res["speed_cms"] = (pos[-1, 0] - pos[0, 0]) / dur * 100
    res["drift_cm_per_m"] = abs(pos[-1, 1] - pos[0, 1]) / max(abs(pos[-1, 0] - pos[0, 0]), 1e-3) * 100 if cfg["gait"] != "stand" else 0.0
    res["yaw_drift_deg"] = degrees(abs(rpy[-1, 2] - rpy[0, 2]))
    res["height_mm"] = float(np.mean(pos[:, 2]) * 1000)
    res["height_cmd_mm"] = meta["height"] * 1000
    res["wobble_deg"] = float(np.degrees(np.sqrt(np.mean((rpy[:, :2] - rpy[:, :2].mean(0)) ** 2))))
    q = np.degrees(L["q"][w])
    tgt = np.degrees(L["target"][w])
    load = L["load"][w]
    names = meta["joints"]
    res["groups"] = {}
    for grp in GROUPS[cfg["robot"]]:
        idx = [i for i, nme in enumerate(names) if nme.endswith(grp)]
        lj = load[:, idx]
        if cfg["gait"] == "stand":
            jit = np.sqrt(np.mean((q[:, idx] - q[:, idx].mean(0)) ** 2, axis=0))
        else:
            jit = band_rms(q[:, idx], fs, 12.0, 80.0)
        err = np.sqrt(np.mean((q[:, idx] - tgt[:, idx]) ** 2, axis=0))
        buzz = (bank.reversals[idx] - (rev0[idx] if rev0 is not None else 0)) / dur
        res["groups"][grp] = dict(
            servo=meta["models"][idx[0]],
            load_p50=float(np.percentile(lj, 50)), load_p95=float(np.percentile(lj, 95)), load_max=float(lj.max()),
            over_80pct=float(np.mean(lj > 0.8)),
            jitter_deg_mean=float(jit.mean()), jitter_deg_max=float(jit.max()),
            track_err_deg=float(err.mean()), buzz_per_s=float(buzz.mean()))
    gy = np.degrees(L["gyro"][w])
    res["vibration_dps"] = float(np.linalg.norm(band_rms(gy, fs, 8.0, 80.0)))
    res["gyro_rms_dps"] = float(np.linalg.norm(np.sqrt(np.mean((gy - gy.mean(0)) ** 2, axis=0))))
    ig, vg = L["i_group"][w], L["v_group"][w]
    res["current_mean_a"] = float(ig.sum(1).mean())
    res["buck_peak_a"] = float(ig.max())
    res["buck_over_rated"] = float(np.mean(ig.max(1) > P.BUCK_RATED_A))
    res["rail_min_v"] = float(vg.min())
    return res


def run_all(a):
    os.makedirs(a.out, exist_ok=True)
    print("IK self-test, worst foot error (mm):", f"{ik_selftest() * 1000:.4f}", flush=True)
    results, traces = [], {}
    for cfg in runs(a.quick):
        if a.only and not any(s in cfg["name"] for s in a.only.split(",")):
            continue
        t0 = time.time()
        m, L, meta = simulate(cfg, a.out, video=cfg.get("video", False) and not a.no_video)
        model, _ = build(cfg["robot"], cfg.get("quality", "typical"), cfg.get("light", False))
        m["mass"] = float(sum(model.body_mass))
        results.append(m)
        if cfg.get("video") or cfg["gait"] == "stand":
            traces[cfg["name"]] = dict(t=L["t"], q=L["q"], target=L["target"], load=L["load"], joints=meta["joints"],
                                       pos=L["pos"], i_group=L["i_group"])
        brief = {k: (round(v, 3) if isinstance(v, float) else v) for k, v in m.items() if k != "groups"}
        print(f"[{time.time() - t0:5.1f}s] {brief}", flush=True)
        for grp, gm in m.get("groups", {}).items():
            print(f"      {grp:6s} {gm['servo']:9s} load p95 {gm['load_p95']:.2f} max {gm['load_max']:.2f} "
                  f">0.8 {gm['over_80pct'] * 100:4.1f}%  jitter {gm['jitter_deg_mean']:.3f}/{gm['jitter_deg_max']:.3f} deg  "
                  f"err {gm['track_err_deg']:.2f} deg  buzz {gm['buzz_per_s']:.1f}/s", flush=True)
    json.dump(results, open(os.path.join(a.out, "results.json"), "w"), indent=1)
    np.savez_compressed(os.path.join(a.out, "traces.npz"),
                        **{f"{k}__{f}": v[f] for k, v in traces.items() for f in ("t", "q", "target", "load", "pos", "i_group")})
    json.dump({k: v["joints"] for k, v in traces.items()}, open(os.path.join(a.out, "trace_joints.json"), "w"))
    if not a.no_plots:
        try:
            import plots
            plots.make_all(results, traces, a.out)
        except Exception:                          # keep the results and videos even if a chart breaks
            import traceback
            traceback.print_exc()
    return results


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "sim"))
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--no-video", action="store_true")
    ap.add_argument("--no-plots", action="store_true")
    ap.add_argument("--only", help="comma-separated substrings of run names")
    run_all(ap.parse_args())
