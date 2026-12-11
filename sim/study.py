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
import zlib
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
    return build_cfg(dict(robot=robot, quality=quality, light=light))


def quality_picker(cfg, seed=1):
    """quality_of(model, joint) for a run. One quality for every servo, or "mixed": a real batch, where each
    servo lands somewhere between the good and the poor unit, independently per parameter (seeded by run and
    joint), and one MG996R in seven drives its motor analog-style."""
    q = cfg.get("quality", "typical")
    extra = {"brake": True} if cfg.get("brake") else {}
    if "speed_factor" in cfg:
        extra["speed_factor"] = cfg["speed_factor"]
    if q != "mixed":
        return lambda m, j=None: dict(P.QUALITY[m][q], **extra)
    cache = {}

    def pick(m, j):
        if j not in cache:
            r = np.random.default_rng([seed, cfg.get("batch_seed", 0), zlib.crc32(j.encode())])
            g, p = P.QUALITY[m]["good"], P.QUALITY[m]["poor"]
            d = {k: g[k] + (p[k] - g[k]) * r.uniform()
                 for k in ("torque_factor", "backlash_deg", "pot_sd", "pot_q", "e_full", "u_min", "kd")}
            pulse = m == "MG996R" and r.uniform() < cfg.get("analog_share", 0.15)
            d["mode"], d["hz"] = ("pulse", 50) if pulse else (g["mode"], g["hz"])
            d["deadband_us"] = P.SERVOS[m]["deadband_us"] * r.uniform(0.8, 1.6)
            if cfg.get("speed_spread"):                  # 0.14-0.20 s/60 deg across a batch
                d["speed_factor"] = r.uniform(*cfg["speed_spread"])
            cache[j] = d
        return dict(cache[j], **extra)
    return pick


TERRAIN_ELEV = 0.03      # m, height-field scale in the MJCF; the bumps fill part of it


def make_terrain(model, h, seed):
    """Smooth random bumps (Gaussian-filtered noise) with RMS height h["rms"] and correlation length
    h["sigma"]; flat within 0.3 m of the start, so the robot settles before it meets them."""
    n, r = h["n"], h["r"]
    rng = np.random.default_rng(seed + 77)
    z = rng.normal(size=(n, n))
    sig = h["sigma"] / (2 * r / (n - 1))
    ks = np.arange(-int(3 * sig), int(3 * sig) + 1)
    k = np.exp(-0.5 * (ks / sig) ** 2)
    k /= k.sum()
    z = np.apply_along_axis(lambda v: np.convolve(v, k, mode="same"), 0, z)
    z = np.apply_along_axis(lambda v: np.convolve(v, k, mode="same"), 1, z)
    z = (z - z.mean()) / z.std() * h["rms"]
    z -= z.min()
    c = np.linspace(-r, r, n)
    X, Y = np.meshgrid(c, c)
    z *= np.clip((np.hypot(X, Y) - 0.30) / 0.15, 0.0, 1.0)
    z = np.minimum(z, TERRAIN_ELEV)
    adr = model.hfield_adr[0]
    model.hfield_data[adr: adr + n * n] = (z / TERRAIN_ELEV).ravel().astype(np.float32)
    return float(z.max())


def build_cfg(cfg, seed=1):
    """MjModel + meta for one run: the robot, its servo qualities and the reality-check options in cfg
    (flex, foot_mu, bucks, terrain, armature, mass_scale, dt, solref, light)."""
    robot = cfg["robot"]
    qof = quality_picker(cfg, seed)
    opts = {k: cfg[k] for k in ("flex", "foot_mu", "bucks", "armature", "servo_map") if k in cfg}
    if cfg.get("terrain"):
        opts["terrain"] = dict(cfg["terrain"])
        if "hfield" in cfg["terrain"]:
            opts["terrain"]["hfield"] = dict(cfg["terrain"]["hfield"], elev=TERRAIN_ELEV)
    if robot == "quad":
        xml, meta = robots.quadruped(qof, opts=opts)
    else:
        xml, meta = robots.hexapod(qof, body_mass=P.HEX_LIGHT_BODY_MASS if cfg.get("light") else None, opts=opts)
    model = mujoco.MjModel.from_xml_string(xml)
    if cfg.get("mass_scale"):                       # a heavier (or lighter) build, every part alike
        model.body_mass[1:] *= cfg["mass_scale"]
        model.body_inertia[1:] *= cfg["mass_scale"]
    if cfg.get("dt"):
        model.opt.timestep = cfg["dt"]
    if cfg.get("solref"):
        model.geom_solref[:, 0] = cfg["solref"]
    if cfg.get("terrain", {}).get("hfield"):
        meta["terrain_max_mm"] = make_terrain(model, cfg["terrain"]["hfield"], seed) * 1000
    if cfg.get("com_shift"):                         # battery or electronics placed off-centre (m, forward)
        model.body_ipos[model.body("base").id, 0] += cfg["com_shift"]
    if cfg.get("lash_damp") is not None:             # gear teeth that ring instead of stopping dead
        for j in meta["joints"]:
            model.jnt_solref[model.joint(f"{j}_b").id, 1] = cfg["lash_damp"]
    mujoco.mj_setConst(model, mujoco.MjData(model))
    meta["qualities"] = [qof(m, j) for m, j in zip(meta["models"], meta["joints"])]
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


def band_angle_rms(rate, fs, lo, hi):
    """RMS angle (rate integrated in the frequency domain) between lo and hi Hz, per column."""
    x = rate - rate.mean(axis=0)
    X = np.fft.rfft(x, axis=0)
    f = np.fft.rfftfreq(x.shape[0], 1 / fs)
    keep = (f >= lo) & (f <= hi) & (f > 0)
    A = np.zeros_like(X)
    A[keep] = X[keep] / (2j * np.pi * f[keep])[:, None]
    return np.sqrt(np.mean(np.fft.irfft(A, n=x.shape[0], axis=0) ** 2, axis=0))


def frame_avg(x, k):
    """Trailing mean over k samples along axis 0: the torque a servo delivers over one 20 ms frame. Analog
    servos drive in full-torque pulses, so the instantaneous torque says little about the load."""
    c = np.cumsum(np.vstack([np.zeros((1,) + x.shape[1:]), x]), axis=0)
    out = np.empty_like(x)
    i = np.arange(1, len(x) + 1)
    lo = np.maximum(i - k, 0)
    out[:] = (c[i] - c[lo]) / (i - lo)[:, None]
    return out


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
    robot = cfg["robot"]
    seed = cfg.get("seed", seed)
    model, meta = build_cfg(cfg, seed)
    data = mujoco.MjData(model)
    dt = model.opt.timestep
    qm, qb, vm, vb, act = addresses(model, meta)
    joints = meta["joints"]
    n = len(joints)
    bopts = {k: cfg[k] for k in ("calib", "buck_limit_a", "r_lead", "r_bus", "thermal", "frame_hz") if k in cfg}
    bank = ServoBank(meta["models"], meta["qualities"], meta["groups"], seed=seed, opts=bopts)
    gkw = {k: cfg[k] for k in ("duty", "step_h", "height", "stride_y", "yaw_step", "standup") if k in cfg}
    g = gaits.Gait(robot, cfg["gait"], cfg.get("f", 1.0), cfg.get("stride", 0.0), **gkw)
    height = meta["height"] = cfg.get("height", meta["height"])
    spec = P.QUAD if robot == "quad" else P.HEX
    foot_r = spec["foot_r"]

    ang0 = g.joint_targets(0.0, joints)
    if cfg["gait"] == "standup":                    # lying on its belly, feet just off the floor
        data.qpos[2] = spec["body_size"][2] / 2 + 0.002
    else:
        data.qpos[2] = height + foot_r + 0.002
    data.qpos[3] = 1.0
    data.qpos[qm] = ang0
    mujoco.mj_forward(model, data)
    pending = bank.angle_to_pulse(ang0)
    bank.receive(pending)
    tau_nom = bank.stall_torque(P.RAIL_V)

    frame_hz = cfg.get("frame_hz", P.FRAME_HZ)
    steps_per_frame = int(round(1 / (frame_hz * dt)))
    sample_every = int(round(1 / (P.SAMPLE_HZ * dt)))
    nsteps = int(cfg["seconds"] / dt)
    keys = ["t", "pos", "rpy", "gyro", "acc", "q", "target", "tau", "i_group", "v_group", "heat_s", "heat_f"]
    tau_acc, n_acc = np.zeros(n), 0
    log = {k: [] for k in keys + (["Tw", "Th"] if cfg.get("thermal") else [])}
    t_check = g.t_start + g.standup["T"] + 0.5 if cfg["gait"] == "standup" else 0.0   # no fall check while rising
    fell_at = None
    writer = renderer = None
    if video and out:
        import imageio
        renderer = mujoco.Renderer(model, height=480, width=640)
        writer = imageio.get_writer(os.path.join(out, f"{cfg['name']}.mp4"), fps=30, quality=7, macro_block_size=8)
        next_frame = 0.0
    gear_fric = cfg.get("gear_fric", 0.0)
    fric0 = model.dof_frictionloss[vm].copy()
    relax = None
    if cfg.get("relax"):
        relax = np.array([i for i, nme in enumerate(joints) if any(nme.endswith(r) for r in cfg["relax"])])
    rev0 = None
    t_window = (g.t_start + P.RAMP_S + 1.0) if g.walking() else (g.t_start if cfg["gait"] == "standup" else 1.0)

    for k in range(nsteps):
        t = data.time
        if k % steps_per_frame == 0:
            bank.receive(pending)                           # last frame's command arrives now
            pending = bank.angle_to_pulse(g.joint_targets(t, joints))
        q_out = data.qpos[qm] + data.qpos[qb]
        w_m = data.qvel[vm]
        if relax is not None and t > 1.0 and not bank.disabled[relax].all():
            bank.disabled[relax] = True                  # firmware stops the pulses to these servos: they go limp
        if gear_fric:                                    # back-driving a coasting gear train: friction grows with the
            model.dof_frictionloss[vm] = fric0 + gear_fric * np.abs(data.qfrc_constraint[vb]) * ~bank.driving   # load
        tau, cur, i_group = bank.step(t, q_out, w_m, w_m + data.qvel[vb], dt)
        data.ctrl[act] = tau
        tau_acc += tau
        n_acc += 1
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
            log["tau"].append(tau_acc / n_acc)
            tau_acc, n_acc = np.zeros(n), 0
            log["i_group"].append(i_group.copy())
            log["v_group"].append(bank.v_group.copy())
            log["heat_s"].append(bank.heat_slow.copy())
            log["heat_f"].append(bank.heat_fast.copy())
            if cfg.get("thermal"):
                log["Tw"].append(bank.Tw.copy())
                log["Th"].append(bank.Th.copy())
            tilt = degrees(np.arccos(np.clip(np.cos(rpy[0]) * np.cos(rpy[1]), -1, 1)))
            if fell_at is None and t >= t_check and (tilt > 45 or data.qpos[2] < 0.45 * height):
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
    L["load"] = np.abs(frame_avg(L["tau"], int(round(P.SAMPLE_HZ / frame_hz)))) / tau_nom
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
               duty=(g.duty if g.walking() else None),
               quality=cfg.get("quality", "typical"), light=cfg.get("light", False), fell=fell_at is not None,
               fell_at=fell_at, mass=None)
    if w.sum() < fs // 4:                             # fell before the window started (or too short)
        res.update(speed_cms=0.0, speed_cmd_cms=g.speed_cmd() * 100)
        return res
    if g.walking():                                   # whole gait cycles only: band metrics then see no leakage
        t0 = t[w][0]
        ncyc = int((t[w][-1] - t0) * g.f + 1e-9)
        if ncyc >= 2:
            w &= t < t0 + ncyc / g.f
    tw = t[w]
    pos, rpy = L["pos"][w], L["rpy"][w]
    dur = tw[-1] - tw[0]
    dur_rev = max((fell_at if fell_at is not None else t[-1]) - t_window, 1e-3)   # reversals count to the end
    res["speed_cmd_cms"] = g.speed_cmd() * 100
    res["speed_cms"] = (pos[-1, 0] - pos[0, 0]) / dur * 100
    res["drift_cm_per_m"] = abs(pos[-1, 1] - pos[0, 1]) / max(abs(pos[-1, 0] - pos[0, 0]), 1e-3) * 100 if g.walking() else 0.0
    yaw = np.unwrap(rpy[:, 2])
    res["yaw_drift_deg"] = degrees(abs(yaw[-1] - yaw[0]))
    res["yaw_rate_dps"] = degrees((yaw[-1] - yaw[0]) / dur)
    res["yaw_rate_cmd_dps"] = degrees(g.yaw_rate_cmd())
    res["speed_y_cms"] = (pos[-1, 1] - pos[0, 1]) / dur * 100
    dp = np.diff(pos[:, :2], axis=0)
    cy, sy = np.cos(yaw[:-1]), np.sin(yaw[:-1])
    res["speed_body_cms"] = float((dp[:, 0] * cy + dp[:, 1] * sy).sum() / dur * 100)        # along the heading
    res["speed_body_y_cms"] = float((-dp[:, 0] * sy + dp[:, 1] * cy).sum() / dur * 100)     # to the left
    res["speed_y_cmd_cms"] = g.stride_y * g.f / g.duty * 100 if g.walking() else 0.0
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
        if not g.walking():
            jit = np.sqrt(np.mean((q[:, idx] - q[:, idx].mean(0)) ** 2, axis=0))
        else:
            jit = band_rms(q[:, idx], fs, 12.0, 80.0)
        err = np.sqrt(np.mean((q[:, idx] - tgt[:, idx]) ** 2, axis=0))
        buzz = (bank.reversals[idx] - (rev0[idx] if rev0 is not None else 0)) / dur_rev
        res["groups"][grp] = dict(
            servo=meta["models"][idx[0]],
            load_p50=float(np.percentile(lj, 50)), load_p95=float(np.percentile(lj, 95)), load_max=float(lj.max()),
            over_80pct=float(np.mean(lj > 0.8)),
            jitter_deg_mean=float(jit.mean()), jitter_deg_max=float(jit.max()),
            track_err_deg=float(err.mean()), buzz_per_s=float(buzz.mean()),
            heat_slow_w=float(L["heat_s"][w][:, idx].mean()), heat_slow_w_max=float(L["heat_s"][w][:, idx].mean(0).max()),
            heat_fast_w=float(L["heat_f"][w][:, idx].mean()), heat_fast_w_max=float(L["heat_f"][w][:, idx].mean(0).max()))
    gy = np.degrees(L["gyro"][w])
    res["vibration_dps"] = float(np.linalg.norm(band_rms(gy, fs, 8.0, 80.0)))
    res["sway_dps"] = float(np.linalg.norm(band_rms(gy, fs, 2.0, 8.0)))
    # what a person sees: the body's roll/pitch twitching at 3-20 Hz, in degrees; what they hear and feel: the hum
    # of servos pulsing at the frame rate (35-120 Hz), in deg/s
    res["tremor_deg"] = float(np.linalg.norm(band_angle_rms(gy[:, :2], fs, 3.0, 20.0)))
    res["hum_dps"] = float(np.linalg.norm(band_rms(gy, fs, 35.0, 120.0)))
    res["gyro_rms_dps"] = float(np.linalg.norm(np.sqrt(np.mean((gy - gy.mean(0)) ** 2, axis=0))))
    ig, vg = L["i_group"][w], L["v_group"][w]
    res["current_mean_a"] = float(ig.sum(1).mean())
    res["buck_peak_a"] = float(ig.max())
    res["buck_over_rated"] = float(np.mean(ig.max(1) > P.BUCK_RATED_A))
    res["rail_min_v"] = float(vg.min())
    if "Tw" in L and len(L["Tw"]):                   # heat: temperatures, and when the limits are reached
        th = cfg["thermal"]
        minutes = L["t"] * th.get("speedup", 1.0) / 60.0
        res["thermal"] = dict(speedup=th.get("speedup", 1.0), minutes=float(minutes[-1]), groups={})
        hit = lambda x, lim: (float(minutes[np.argmax(x >= lim)]) if (x >= lim).any() else None)
        for grp in GROUPS[cfg["robot"]]:
            idx = [i for i, nme in enumerate(names) if nme.endswith(grp)]
            w_hot, c_hot = L["Tw"][:, idx].max(1), L["Th"][:, idx].max(1)
            res["thermal"]["groups"][grp] = dict(
                winding_end_c=float(w_hot[-1]), case_end_c=float(c_hot[-1]),
                min_to_winding_limit=hit(w_hot, P.T_WINDING_LIMIT), min_to_case_limit=hit(c_hot, P.T_CASE_LIMIT),
                min_to_winding_100=hit(w_hot, 100.0))
        if g.walking() and dur > 20:                  # fresh against hot: the first and the last 10 s of the window
            e, l = tw <= tw[0] + 10.0, tw >= tw[-1] - 10.0
            res["thermal"]["speed_fresh_cms"] = float((pos[e][-1, 0] - pos[e][0, 0]) / (tw[e][-1] - tw[e][0]) * 100)
            res["thermal"]["speed_hot_cms"] = float((pos[l][-1, 0] - pos[l][0, 0]) / (tw[l][-1] - tw[l][0]) * 100)
    if cfg["gait"] == "standup":                    # standing up from the floor
        t_hi = g.t_start + g.standup["T"] + 0.5
        m = (t >= g.t_start) & (t <= t_hi)
        target = (meta["height"] + (P.QUAD if cfg["robot"] == "quad" else P.HEX)["foot_r"]) * 1000
        h_end = float(np.mean(L["pos"][t >= t[-1] - 0.5][:, 2]) * 1000)
        res["standup"] = dict(height_end_mm=h_end, target_mm=target, ok=bool(h_end > 0.9 * target),
                              current_peak_a=float(L["i_group"][m].sum(1).max()),
                              buck_peak_a=float(L["i_group"][m].max()),
                              groups={grp: dict(load_max=float(L["load"][m][:, [i for i, nme in enumerate(names) if nme.endswith(grp)]].max()),
                                                load_p99=float(np.percentile(L["load"][m][:, [i for i, nme in enumerate(names) if nme.endswith(grp)]], 99)))
                                      for grp in GROUPS[cfg["robot"]]})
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
