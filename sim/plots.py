"""Charts and report for the Quick Robo study. Called by study.py after the runs."""
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import params as P

C = {"quad": "#257de0", "hex": "#f47230"}           # categorical slots 1-2 of the reference palette
TEXT, TEXT2, GRID, REF = "#191919", "#666666", "#e6e6e6", "#8c8c8c"
LABEL = {"quad": "Quadruped (4 × 20 kg knees + 8 × MG996R)", "hex": "Hexapod (18 × MG996R)"}
SHORT = {"quad": "Quadruped", "hex": "Hexapod"}

plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": TEXT2, "xtick.color": TEXT2, "ytick.color": TEXT2,
    "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlecolor": TEXT, "axes.titlelocation": "left",
    "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 130, "savefig.bbox": "tight",
    "legend.frameon": False, "legend.labelcolor": TEXT,
})


def run_label(r):
    if r["gait"] == "stand":
        return f"{SHORT[r['robot']]} standing" + (" (coxa servos off)" if r.get("relax") else "")
    s = f"{SHORT[r['robot']]} {r['gait']} {r['f']:.1f} Hz"
    if r.get("light"):
        s += " (1.8 kg)"
    return s


def worst_group(r, key="load_p95"):
    g = r.get("groups", {})
    if not g:
        return None, None
    name = max(g, key=lambda k: g[k][key])
    return name, g[name]


def _bar_end_labels(ax, bars, texts):
    for b, t in zip(bars, texts):
        ax.text(b.get_width() + ax.get_xlim()[1] * 0.01, b.get_y() + b.get_height() / 2, t, va="center",
                color=TEXT, fontsize=9)


def _finish(fig, ax, path, note=None):
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    if note:
        fig.text(0.0, -0.08, note, color=TEXT2, fontsize=8, ha="left", va="top", wrap=True)
    fig.savefig(path)
    plt.close(fig)


def walking(results):
    return [r for r in results if r["gait"] != "stand" and r["quality"] == "typical"]


def chart_speed(results, out):
    rs = walking(results)
    rs.sort(key=lambda r: (r["robot"] != "quad", r["speed_cmd_cms"]))
    fig, ax = plt.subplots(figsize=(8.2, 0.42 * len(rs) + 1.4))
    y = np.arange(len(rs))[::-1]
    bars = ax.barh(y, [r["speed_cms"] for r in rs], height=0.62, color=[C[r["robot"]] for r in rs],
                   edgecolor="white", linewidth=2)
    ax.scatter([r["speed_cmd_cms"] for r in rs], y, marker="|", s=260, color=TEXT, linewidths=2, zorder=3,
               label="commanded")
    ax.set_yticks(y, [run_label(r) for r in rs])
    ax.set_xlim(0, max(max(r["speed_cmd_cms"], r["speed_cms"]) for r in rs) * 1.32)
    for yy, r in zip(y, rs):
        ax.text(max(r["speed_cms"], r["speed_cmd_cms"]) + ax.get_xlim()[1] * 0.015, yy,
                f"{r['speed_cms']:.1f} cm/s" + ("  fell" if r["fell"] else ""), va="center", color=TEXT, fontsize=9)
    ax.set_xlabel("forward speed, cm/s (bar = simulated, tick = commanded)")
    ax.set_title("How fast each robot really walks (typical servos)")
    handles = [plt.Rectangle((0, 0), 1, 1, color=C[k]) for k in ("quad", "hex")]
    ax.legend(handles + [ax.collections[0]], [LABEL["quad"], LABEL["hex"], "commanded"], loc="upper center",
              bbox_to_anchor=(0.45, -0.2), ncol=3, fontsize=8)
    _finish(fig, ax, os.path.join(out, "speed.png"))


def chart_load(results, out):
    rs = walking(results)
    rs.sort(key=lambda r: (r["robot"] != "quad", r["speed_cmd_cms"]))
    fig, ax = plt.subplots(figsize=(8.2, 0.42 * len(rs) + 1.4))
    y = np.arange(len(rs))[::-1]
    p95, mx, txt = [], [], []
    for r in rs:
        name, g = worst_group(r)
        p95.append(g["load_p95"])
        mx.append(g["load_max"])
        txt.append(f"{name} ({g['servo']})  p95 {g['load_p95']:.2f}, {g['over_80pct'] * 100:.0f}% of time > 0.8")
    bars = ax.barh(y, p95, height=0.62, color=[C[r["robot"]] for r in rs], edgecolor="white", linewidth=2)
    ax.scatter(mx, y, marker="o", s=28, facecolor="white", edgecolor=TEXT, linewidths=1.2, zorder=3, label="peak")
    ax.set_ylim(-1.1, len(rs) - 0.45)
    for xv, lab, dx, ha in ((0.7, "comfortable 0.7", -0.02, "right"), (1.0, "1.0 stall", 0.02, "left")):
        ax.axvline(xv, color=REF, linestyle="--", linewidth=1)
        ax.text(xv + dx, -0.85, lab, color=TEXT2, fontsize=8, ha=ha, va="center")
    ax.set_xlim(0, 2.6)
    for yy, a, b, t in zip(y, p95, mx, txt):
        ax.text(max(a, b) + 0.05, yy, t, va="center", color=TEXT, fontsize=8)
    ax.set_yticks(y, [run_label(r) for r in rs])
    ax.set_xlabel("servo torque ÷ its stall torque at 6 V (bar = 95th percentile, dot = peak)")
    ax.set_title("How hard the hardest-working servo works while walking")
    _finish(fig, ax, os.path.join(out, "servo_load.png"))


def chart_standing_jitter(results, out):
    quals = ["good", "typical", "poor"]
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    x = np.arange(len(quals))
    w = 0.36
    for i, robot in enumerate(("quad", "hex")):
        vals, labs = [], []
        for q in quals:
            r = next((r for r in results if r["robot"] == robot and r["gait"] == "stand" and r["quality"] == q), None)
            if not r or not r.get("groups"):
                vals.append(0)
                labs.append("")
                continue
            name, g = worst_group(r, "jitter_deg_mean")
            vals.append(g["jitter_deg_mean"])
            labs.append(f"{g['jitter_deg_mean']:.2f}°\n{name}, {g['buzz_per_s']:.0f}/s")
        bars = ax.bar(x + (i - 0.5) * w, vals, width=w * 0.92, color=C[robot], edgecolor="white", linewidth=2,
                      label=LABEL[robot])
        for b, t in zip(bars, labs):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height(), t, ha="center", va="bottom", fontsize=8, color=TEXT)
    ax.set_xticks(x, [f"{q} servos" for q in quals])
    ax.set_ylabel("joint wobble while standing, ° RMS")
    ax.set_ylim(0, max(0.2, ax.get_ylim()[1] * 1.3))
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_title("Servo jitter while standing still (worst joint group)")
    ax.legend(loc="upper left", fontsize=8)
    fig.text(0.0, -0.04, "Label: worst joint group and its drive reversals per second (the audible buzz).",
             color=TEXT2, fontsize=8)
    fig.savefig(os.path.join(out, "standing_jitter.png"))
    plt.close(fig)


def chart_shake(results, out):
    rs = walking(results)
    rs.sort(key=lambda r: (r["robot"] != "quad", r["speed_cmd_cms"]))
    ideal = {r["name"].replace("_ideal", ""): r for r in results if r["quality"] == "ideal"}
    fig, ax = plt.subplots(figsize=(8.2, 0.42 * len(rs) + 1.4))
    y = np.arange(len(rs))[::-1]
    bars = ax.barh(y, [r["vibration_dps"] for r in rs], height=0.62, color=[C[r["robot"]] for r in rs],
                   edgecolor="white", linewidth=2)
    iy = [(ideal[r["name"]]["vibration_dps"], yy) for r, yy in zip(rs, y) if r["name"] in ideal]
    if iy:
        ax.scatter([a for a, _ in iy], [b for _, b in iy], marker="D", s=30, facecolor="white", edgecolor=TEXT,
                   linewidths=1.2, zorder=3, label="same gait on ideal servos")
        ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.2), fontsize=8)
    ax.set_xlim(0, max(r["vibration_dps"] for r in rs) * 1.45)
    for yy, r in zip(y, rs):
        xr = max(r["vibration_dps"], ideal[r["name"]]["vibration_dps"] if r["name"] in ideal else 0)
        ax.text(xr + ax.get_xlim()[1] * 0.015, yy, f"{r['vibration_dps']:.0f} °/s, rock {r['wobble_deg']:.1f}°",
                va="center", color=TEXT, fontsize=9)
    ax.set_yticks(y, [run_label(r) for r in rs])
    ax.set_xlabel("body shake: gyro RMS in the 8-80 Hz band, °/s (lower is smoother)")
    ax.set_title("How much the body shakes while walking")
    _finish(fig, ax, os.path.join(out, "shake.png"),
            "Rock = slow body roll/pitch RMS. A diamond close to its bar means the shake comes from the gait, not the servos.")


def chart_trace(traces, name, joint, out, seconds=2.0, title=None, robot="quad"):
    if name not in traces:
        return
    tr = traces[name]
    j = tr["joints"].index(joint)
    t = tr["t"]
    t0 = t[-1] - seconds - 0.5
    m = (t >= t0) & (t <= t0 + seconds)
    fig, ax = plt.subplots(figsize=(8.2, 3.2))
    ax.plot(t[m] - t0, np.degrees(tr["target"][m, j]), color=REF, linewidth=1.5, linestyle="--", label="commanded (as the servo receives it)")
    ax.plot(t[m] - t0, np.degrees(tr["q"][m, j]), color=C[robot], linewidth=2, label="actual output angle")
    ax.set_xlabel("time, s")
    ax.set_ylabel(f"{joint} angle, °")
    ax.grid(color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_title(title or f"{name}: {joint}")
    ax.legend(loc="upper right", fontsize=8)
    fig.savefig(os.path.join(out, f"trace_{name}_{joint}.png"))
    plt.close(fig)


def table_row(r):
    if r["gait"] == "stand":
        name, g = worst_group(r, "jitter_deg_mean")
        return (f"| {run_label(r)} | {r['quality']} | – | – | {r['vibration_dps']:.1f} | "
                f"{g['jitter_deg_mean']:.2f}° {name}, {g['buzz_per_s']:.0f}/s | {worst_group(r)[1]['load_p95']:.2f} | "
                f"{r['current_mean_a']:.1f} A |")
    name, g = worst_group(r)
    fell = " **fell**" if r["fell"] else ""
    return (f"| {run_label(r)} | {r['quality']} | **{r['speed_cms']:.1f}** / {r['speed_cmd_cms']:.1f}{fell} | "
            f"{r['wobble_deg']:.1f}° | {r['vibration_dps']:.0f} | – | {g['load_p95']:.2f} {name} (peak {g['load_max']:.2f}, "
            f"{g['over_80pct'] * 100:.0f}% > 0.8) | {r['current_mean_a']:.1f} A, peak {r['buck_peak_a']:.1f} |")


def report(results, out):
    head = ("| Run | Servos | Speed cm/s (sim / cmd) | Body rock | Shake °/s | Standing jitter (worst, buzz) | "
            "Worst servo load p95 | Current |\n|---|---|---|---|---|---|---|---|")
    main = [r for r in results if r["quality"] == "typical"]
    other = [r for r in results if r["quality"] != "typical"]
    masses = {r["robot"] + ("_light" if r.get("light") else ""): r.get("mass") for r in results}
    lines = [
        "# Quick Robo ₹10k study: simulated speed, servo load and jitter",
        "",
        "Made by `sim/study.py` (MuJoCo, 2 kHz). The servo model (`sim/servo.py`) uses each servo's datasheet torque, "
        "speed, current and dead band. On top of that: PCA9685 4.88 µs ticks at 50 Hz, one frame of command latency, "
        "potentiometer noise and quantisation, gear backlash as a real gap, and the XL4016 bucks' current limit. "
        "Servo internals that aren't published are bracketed as good / typical / poor units (`sim/params.py`). "
        "Gaits are open loop, with no IMU feedback.",
        "",
        f"Masses: quadruped {masses.get('quad', 0):.2f} kg, hexapod {masses.get('hex', 0):.2f} kg "
        f"(light variant {masses.get('hex_light', 0) or 0:.2f} kg).",
        "",
        "![speed](speed.png)", "", "![servo load](servo_load.png)", "", "![standing jitter](standing_jitter.png)", "",
        "![shake](shake.png)", "",
        "## Typical servos", "", head, *[table_row(r) for r in main], "",
        "## Servo-quality brackets and ideal-servo references", "", head, *[table_row(r) for r in other], "",
        "## Traces", "",
    ]
    for f in sorted(os.listdir(out)):
        if f.startswith("trace_") and f.endswith(".png"):
            lines += [f"![{f}]({f})", ""]
    lines += ["Videos: " + ", ".join(f"[{f}]({f})" for f in sorted(os.listdir(out)) if f.endswith(".mp4")), ""]
    open(os.path.join(out, "report.md"), "w").write("\n".join(lines))


def make_all(results, traces, out):
    chart_speed(results, out)
    chart_load(results, out)
    chart_standing_jitter(results, out)
    chart_shake(results, out)
    chart_trace(traces, "quad_trot_2.0Hz", "LF_pitch", out, title="Quadruped trot 2.0 Hz: front-left hip pitch (MG996R)")
    chart_trace(traces, "quad_trot_2.0Hz", "LF_knee", out, title="Quadruped trot 2.0 Hz: front-left knee (DS3218MG)")
    chart_trace(traces, "hex_tripod_1.2Hz", "LM_femur", out, robot="hex",
                title="Hexapod tripod 1.2 Hz: left-middle femur (MG996R)")
    chart_trace(traces, "hex_stand", "LF_coxa", out, seconds=1.5, robot="hex",
                title="Hexapod standing still: front-left coxa (MG996R) hunting in its backlash")
    chart_trace(traces, "quad_stand", "LF_pitch", out, seconds=1.5, title="Quadruped standing still: front-left hip pitch (MG996R)")
    report(results, out)


if __name__ == "__main__":                     # re-plot from a finished run: python plots.py ../out/sim
    import sys
    out = sys.argv[1]
    results = json.load(open(os.path.join(out, "results.json")))
    z = np.load(os.path.join(out, "traces.npz"))
    joints = json.load(open(os.path.join(out, "trace_joints.json")))
    traces = {name: {f: z[f"{name}__{f}"] for f in ("t", "q", "target", "load", "pos", "i_group")} | {"joints": j}
              for name, j in joints.items()}
    make_all(results, traces, out)
