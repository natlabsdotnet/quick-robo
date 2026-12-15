"""Rocky's wiring diagrams and the paper protractor for servo calibration.

Writes docs/img/rocky-power.png, docs/img/rocky-signals.png and docs/img/protractor.pdf.
The numbers match firmware/rocky/config.h. Run: .venv/bin/python design/rocky_wiring.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch

OUT = Path(__file__).resolve().parent.parent / "docs" / "img"
INK, MUTED, PAPER = "#1d1d1f", "#6e6e73", "#ffffff"
RED, BLACK, ORANGE, PINK = "#d0312d", "#1d1d1f", "#e8890c", "#c2185b"
BLUE, GREEN, PURPLE, TEAL = "#1f6fd1", "#2e9e4f", "#7b3fbf", "#11898f"
FILL = {"power": "#fdecea", "logic": "#e8f0fc", "servo": "#eaf6ee", "rc": "#f2ebfb", "sense": "#fff4e0", "dark": "#2c2c2e"}


def canvas(w, h, title, sub):
    fig = plt.figure(figsize=(w / 10, h / 10), dpi=110)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    fig.patch.set_facecolor(PAPER)
    ax.text(3, h - 4, title, fontsize=17, weight="bold", color=INK, va="center")
    ax.text(3, h - 8.2, sub, fontsize=10.5, color=MUTED, va="center")
    return fig, ax


def box(ax, x0, y0, x1, y1, title, lines=(), kind="logic", tcol=INK, size=10.5):
    dark = kind == "dark"
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="round,pad=0,rounding_size=1.2",
                                fc=FILL[kind], ec=INK if not dark else FILL[kind], lw=1.2, zorder=3))
    cx = (x0 + x1) / 2
    n = len(lines)
    top = (y0 + y1) / 2 + 1.6 * n / 2 + (0.8 if n else 0)
    ax.text(cx, top, title, ha="center", va="center", fontsize=size, weight="bold",
            color="white" if dark else tcol, zorder=4)
    for i, s in enumerate(lines):
        ax.text(cx, top - 2.6 - 2.3 * i, s, ha="center", va="center", fontsize=size - 2.2,
                color="#d8d8dc" if dark else MUTED, zorder=4)


def wire(ax, pts, color, lw=2.2, ls="-", z=2):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=lw, ls=ls, solid_capstyle="round", solid_joinstyle="round", zorder=z)


def pair(ax, pts, label=None, lw=3.0, at=0, dy=1.0):
    """A + / - pair: red on top, black under, offset down-right."""
    wire(ax, pts, RED, lw)
    wire(ax, [(x + 0.9 * dy, y - dy) for x, y in pts], BLACK, lw)
    if label:
        (xa, ya), (xb, yb) = pts[at], pts[at + 1]
        ax.text((xa + xb) / 2, max(ya, yb) + 1.4, label, ha="center", va="bottom", fontsize=8.5, color=MUTED)


def tag(ax, x, y, s, color=MUTED, size=8.5, ha="left", weight="normal"):
    ax.text(x, y, s, ha=ha, va="center", fontsize=size, color=color, weight=weight, zorder=5)


def dot(ax, x, y, c=INK, r=0.55):
    ax.add_patch(Circle((x, y), r, fc=c, ec=c, zorder=6))


# ------------------------------------------------------------------ power
def power():
    fig, ax = canvas(170, 98, "Rocky: power",
                     "Servo power never goes through the PCA9685 boards: each buck feeds a hub, and the servos plug "
                     "into the hubs. Red +, black −.")
    box(ax, 3, 52, 25, 70, "3S LiPo", ["11.1 V, 12.6 V full", "2200 mAh, XT60"], "dark")
    box(ax, 30, 57, 38, 65, "XT60", [], "power", size=9.5)
    box(ax, 43, 57, 53, 65, "25 A", ["fuse"], "power", size=9.5)
    pair(ax, [(25, 62), (30, 62)])
    pair(ax, [(38, 62), (43, 62)])
    pair(ax, [(53, 62), (59, 62)])
    tag(ax, 46, 55, "14 AWG to both bucks", ha="center")
    dot(ax, 59, 62, RED)
    dot(ax, 59, 61, BLACK)
    tag(ax, 56, 68, "splice\n(+ and −)", ha="center")

    box(ax, 68, 73, 90, 87, "20 A buck", ["set 6.0 V, current max", "FRONT"], "power")
    box(ax, 68, 50, 90, 64, "20 A buck", ["set 6.0 V, current max", "REAR"], "power")
    box(ax, 68, 31, 86, 42, "MP1584", ["set 5.0 V"], "power")
    pair(ax, [(59, 62), (63, 62), (63, 80), (68, 80)])
    pair(ax, [(59, 62), (63, 62), (63, 57), (68, 57)])
    pair(ax, [(63, 57), (63, 36.5), (68, 36.5)], lw=1.8)

    box(ax, 102, 73, 128, 87, "Front hub", ["+6 V and GND rails", "3 × 1000 µF across them"], "servo")
    box(ax, 102, 50, 128, 64, "Rear hub", ["+6 V and GND rails", "3 × 1000 µF across them"], "servo")
    pair(ax, [(90, 80), (102, 80)], "18 AWG")
    pair(ax, [(90, 57), (102, 57)], "18 AWG")
    box(ax, 140, 73, 166, 87, "9 servos", ["LF, RF, LM", "plugged into the hub"], "servo")
    box(ax, 140, 50, 166, 64, "9 servos", ["LR, RR, RM", "plugged into the hub"], "servo")
    for y in (80, 57):
        for k, c in enumerate((RED, BLACK)):
            wire(ax, [(128, y - k), (140, y - k)], c, 1.6)
        tag(ax, 134, y + 2.2, "servo leads", ha="center")

    # 5 V loads
    box(ax, 102, 34, 128, 43, "ESP32-S3", ["5V pin and GND"], "logic")
    box(ax, 102, 22, 128, 31, "FS-R6B receiver", ["any channel's + and −"], "rc")
    box(ax, 102, 10, 128, 19, "Fans (optional)", ["2 × 40 mm, 5 V"], "logic")
    pair(ax, [(86, 38.5), (102, 38.5)], lw=1.8)
    wire(ax, [(91.5, 38.5), (91.5, 15.5), (102, 15.5)], RED, 1.6)
    wire(ax, [(93, 37.5), (93, 14.5), (102, 14.5)], BLACK, 1.6)
    wire(ax, [(91.5, 26.5), (102, 26.5)], RED, 1.6)
    wire(ax, [(93, 25.5), (102, 25.5)], BLACK, 1.6)
    for x, y, c in ((91.5, 38.5, RED), (93, 37.5, BLACK), (91.5, 26.5, RED), (93, 25.5, BLACK)):
        dot(ax, x, y, c, 0.45)
    ax.add_patch(FancyBboxPatch((96.4, 37.4), 3.2, 2.2, boxstyle="round,pad=0,rounding_size=0.5", fc="white",
                                ec=ORANGE, lw=1.8, zorder=6))
    tag(ax, 98, 45.6, "a jumper in the 5 V wire:\npull it while USB is plugged in", ORANGE, 8, "center")

    # battery sense
    box(ax, 68, 14, 86, 24, "4.7 kΩ + 1 kΩ", ["divider → GPIO 10"], "sense", size=9.5)
    wire(ax, [(61, 61.5), (61, 19), (68, 19)], RED, 1.2, "--")
    tag(ax, 60, 28, "battery + (after\nthe fuse)", ha="right")

    notes = [
        "Set each buck to 6.0 V (current to max) and the MP1584 to 5.0 V before anything is connected to their outputs.",
        "Nothing else joins a hub's ground to the logic ground: no jumper from a PCA9685 GND to a hub. They meet in the "
        "bucks.",
        "The PCA9685s' V+ screw terminals stay empty. Unplug the XT60 after every session: the bucks drain the pack.",
    ]
    for i, s in enumerate(notes):
        tag(ax, 3, 8.5 - 2.6 * i, s, INK, 8.5)
    fig.savefig(OUT / "rocky-power.png", facecolor=PAPER)
    plt.close(fig)


# ------------------------------------------------------------------ signals
J1 = ["3V3", "3V3", "RST", "4", "5", "6", "7", "15", "16", "17", "18", "8", "3", "46", "9", "10", "11", "12", "13",
      "14", "5V", "GND"]
DEST = {   # pin -> (what it goes to, colour)
    "3V3": ("both PCA9685 VCC, the DS18B20s' VDD, the pull-up", PINK),
    "4": ("clock check only: a jumper from a board's ch 15", ORANGE),
    "5": ("FS-R6B CH1: right stick sideways (strafe)", PURPLE),
    "6": ("FS-R6B CH2: right stick forward / back", PURPLE),
    "7": ("FS-R6B CH3: throttle (height)", PURPLE),
    "15": ("FS-R6B CH4: left stick sideways (turn)", PURPLE),
    "16": ("FS-R6B CH5: knob or switch (stand / sit)", PURPLE),
    "17": ("FS-R6B CH6: knob (show mode / gait)", PURPLE),
    "18": ("DS18B20 DQ (data), 4.7 kΩ to 3V3", TEAL),
    "8": ("PCA9685 SDA (front board)", BLUE),
    "9": ("PCA9685 SCL (front board)", BLUE),
    "10": ("battery divider (4.7 kΩ / 1 kΩ)", "#9a6a00"),
    "5V": ("5 V in: MP1584 OUT+, through the jumper", RED),
    "GND": ("the common ground", BLACK),
}


def resistor(ax, x, y0, y1, label, side="right"):
    """A vertical resistor between y0 and y1 (leads included)."""
    mid, h = (y0 + y1) / 2, 4.0
    wire(ax, [(x, y0), (x, mid - h / 2)], INK, 1.3)
    wire(ax, [(x, mid + h / 2), (x, y1)], INK, 1.3)
    ax.add_patch(FancyBboxPatch((x - 0.9, mid - h / 2), 1.8, h, boxstyle="square,pad=0", fc="white", ec=INK, lw=1.1,
                                zorder=6))
    tag(ax, x + (1.8 if side == "right" else -1.8), mid, label, INK, 8, "left" if side == "right" else "right")


def ground(ax, x, y):
    wire(ax, [(x, y), (x, y - 1.6)], INK, 1.3)
    for k, w in enumerate((1.8, 1.2, 0.6)):
        wire(ax, [(x - w, y - 1.6 - 0.7 * k), (x + w, y - 1.6 - 0.7 * k)], INK, 1.3)


def panel(ax, x0, y0, x1, y1, title):
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="round,pad=0,rounding_size=1.2", fc="#fafafa",
                                ec="#d2d2d7", lw=1.0, zorder=1))
    ax.text(x0 + 2, y1 - 2.6, title, fontsize=10, weight="bold", color=INK, va="center", zorder=2)


def header6(ax, x, y, flip=False):
    """A PCA9685 6-pin header, top to bottom GND OE SCL SDA VCC V+; returns pin positions."""
    out = {}
    for k, (nm, c) in enumerate((("GND", BLACK), ("OE", "#b0b0b5"), ("SCL", BLUE), ("SDA", BLUE), ("VCC", PINK),
                                 ("V+", "#b0b0b5"))):
        py = y - 2.0 * k
        ax.add_patch(Circle((x, py), 0.6, fc=c, ec="none", zorder=7))
        ax.text(x + (-1.2 if flip else 1.2), py, nm, fontsize=7, va="center", ha="right" if flip else "left",
                color=c if c != "#b0b0b5" else MUTED, zorder=7)
        out[nm] = (x, py)
    return out


def signals():
    fig, ax = canvas(204, 112, "Rocky: signals",
                     "Every signal lands on the ESP32-S3-DevKitC-1's left header (J1), drawn in its real order with "
                     "the USB ports at the bottom.")
    # the board and its header, each used pin labelled with where it goes
    bx0, bx1, ytop, step = 176, 200, 97, 4.0
    ax.add_patch(FancyBboxPatch((bx0, ytop - 21 * step - 6), bx1 - bx0, 21 * step + 12,
                                boxstyle="round,pad=0,rounding_size=1.5", fc=FILL["dark"], ec=FILL["dark"], zorder=3))
    ax.text((bx0 + bx1) / 2 + 3, 56, "ESP32-S3\nDevKitC-1", ha="center", va="center", color="white", fontsize=11.5,
            weight="bold", zorder=4)
    ax.text((bx0 + bx1) / 2 + 3, 47, "J1", ha="center", va="center", color="#b0b0b5", fontsize=9, zorder=4)
    for k in (0, 1):
        ax.add_patch(FancyBboxPatch((bx0 + 5 + 9 * k, ytop - 21 * step - 7.5), 4.5, 3, fc="#8e8e93", ec="none",
                                    boxstyle="round,pad=0,rounding_size=0.4", zorder=4))
    for i, name in enumerate(J1):
        y = ytop - step * i
        d = DEST.get(name) if not (name == "3V3" and i == 1) else None
        used = d is not None or (name == "3V3")
        ax.add_patch(Circle((bx0 + 2, y), 0.85, fc="#f5c542" if used else "#5a5a5e", ec="none", zorder=5))
        ax.text(bx0 + 3.7, y, name if name in ("3V3", "RST", "5V", "GND") else f"GPIO {name}", va="center",
                fontsize=8, color="white" if used else "#8e8e93", zorder=5)
        if d:
            text, c = d
            wire(ax, [(bx0 + 2, y), (bx0 - 6, y)], c, 2.0, "--" if name == "4" else "-")
            tag(ax, bx0 - 7, y, text, c, 8.3, "right")

    # (a) the I2C chain
    panel(ax, 3, 62, 74, 99, "Servo boards: one 4-wire chain")
    ax.add_patch(FancyBboxPatch((8, 67), 12, 26, boxstyle="round,pad=0,rounding_size=0.8", fc=FILL["dark"], ec="none",
                                zorder=3))
    ax.text(14, 80, "ESP32", rotation=90, ha="center", va="center", color="white", fontsize=9, weight="bold", zorder=4)
    esp = {"GND": (20, 88), "SCL": (20, 84), "SDA": (20, 80), "VCC": (20, 76)}
    for nm, lab in (("GND", "GND"), ("SCL", "GPIO 9"), ("SDA", "GPIO 8"), ("VCC", "3V3")):
        ax.text(19.2, esp[nm][1], lab, fontsize=6.5, color="white", ha="right", va="center", zorder=5)
    for x0, title, sub in ((31, "front 0x40", "LF 0-2  RF 4-6\nLM 8-10"), (55, "rear 0x41", "LR 0-2  RR 4-6\nRM 8-10")):
        box(ax, x0, 66, x0 + 14, 94, "", [], "logic")
        ax.text(x0 + 7, 90.5, "PCA9685", ha="center", fontsize=8, weight="bold", color=INK, zorder=5)
        ax.text(x0 + 7, 87.5, title, ha="center", fontsize=8, color=INK, zorder=5)
        ax.text(x0 + 7, 70.5, sub, ha="center", va="center", fontsize=6.5, color=MUTED, zorder=5)
    left_f = header6(ax, 31, 86, flip=False)
    right_f = header6(ax, 45, 86, flip=True)
    left_r = header6(ax, 55, 86, flip=False)
    cols = {"GND": BLACK, "SCL": BLUE, "SDA": BLUE, "VCC": PINK}
    for nm, c in cols.items():
        y_e, y_h = esp[nm][1], left_f[nm][1]
        wire(ax, [esp[nm], (24 + 1.2 * list(cols).index(nm), y_e), (24 + 1.2 * list(cols).index(nm), y_h),
                  left_f[nm]], c, 1.6)
        wire(ax, [right_f[nm], left_r[nm]], c, 1.6)
    tag(ax, 38, 64.3, "OE and V+: nothing", MUTED, 7.5, "center")
    tag(ax, 62, 64.3, "bridge its A0 pads", MUTED, 7.5, "center")

    # (b) temperature sensors
    panel(ax, 78, 62, 136, 99, "Temperature: 3 × DS18B20 in parallel")
    for k in range(3):
        x = 86 + 12 * k
        ax.add_patch(FancyBboxPatch((x - 3, 72), 6, 7, boxstyle="round,pad=0,rounding_size=2.4", fc="#3a3a3c",
                                    ec="none", zorder=4))
        ax.text(x, 75.5, "18B20", ha="center", va="center", fontsize=5.5, color="white", zorder=5)
        for j, (nm, c) in enumerate((("GND", BLACK), ("DQ", TEAL), ("VDD", PINK))):
            xx = x - 2 + 2 * j
            yy = {"GND": 67.5, "DQ": 85, "VDD": 90}[nm]
            wire(ax, [(xx, 72), (xx, yy)], c, 1.3)
            if nm != "GND":
                ax.add_patch(Circle((xx, yy), 0.45, fc=c, ec="none", zorder=6))
    wire(ax, [(84, 67.5), (119, 67.5)], BLACK, 1.3)
    ground(ax, 119, 67.5)
    wire(ax, [(86, 85), (128, 85)], TEAL, 1.6)
    wire(ax, [(88, 90), (128, 90)], PINK, 1.6)
    resistor(ax, 124, 85, 90, "", "right")
    tag(ax, 126, 87.5, "4.7 kΩ", INK, 7.5)
    tag(ax, 129, 85, "→ GPIO 18", TEAL, 8)
    tag(ax, 129, 90, "→ 3V3", PINK, 8)
    tag(ax, 80, 65, "two on the middle femurs (LM, RM), one on a front femur", MUTED, 7.5)

    # (c) battery sense
    panel(ax, 3, 24, 52, 58, "Battery sense")
    wire(ax, [(14, 52), (14, 49)], RED, 1.6)
    tag(ax, 16, 52, "battery + (after the fuse)", RED, 8)
    resistor(ax, 14, 49, 41, "4.7 kΩ")
    wire(ax, [(14, 41), (14, 37)], "#9a6a00", 1.6)
    ax.add_patch(Circle((14, 39), 0.55, fc="#9a6a00", ec="none", zorder=6))
    wire(ax, [(14, 39), (24, 39)], "#9a6a00", 1.6)
    tag(ax, 25, 39, "→ GPIO 10", "#9a6a00", 8)
    resistor(ax, 14, 37, 29, "1 kΩ")
    ground(ax, 14, 29)
    tag(ax, 25, 33, "12.6 V reads 2.21 V\nat the pin (ratio 5.7)", MUTED, 7.5)

    # (d) receiver level
    panel(ax, 56, 24, 136, 58, "Receiver: only if its pulses are 5 V (measure first)")
    tag(ax, 60, 52, "each of the six lines:", MUTED, 8)
    wire(ax, [(62, 44), (70, 44)], PURPLE, 1.6)
    tag(ax, 61, 44, "CHn", PURPLE, 8, "right")
    ax.add_patch(FancyBboxPatch((70, 43.1), 5, 1.8, boxstyle="square,pad=0", fc="white", ec=INK, lw=1.1, zorder=6))
    tag(ax, 72.5, 47, "2.2 kΩ", INK, 7.5, "center")
    wire(ax, [(75, 44), (88, 44)], PURPLE, 1.6)
    ax.add_patch(Circle((82, 44), 0.55, fc=PURPLE, ec="none", zorder=6))
    tag(ax, 89, 44, "→ its GPIO (5 V becomes 3.0 V)", PURPLE, 8)
    resistor(ax, 82, 44, 33, "3.3 kΩ")
    ground(ax, 82, 33)
    tag(ax, 60, 28.5, "3.3 V pulses go straight in. With 3.3 V pulses this divider would read too low.", MUTED, 7.5)

    notes = [
        "All grounds are one: ESP32 GND, both PCA9685 GNDs, the receiver's −, the sensors' GND, the divider.",
        "Each servo board's channel pins go to its hub's signal pins (half a female jumper each). Channel 15 stays "
        "free on both.",
        "Receiver and fans take 5 V from the MP1584; the PCA9685s and the sensors take 3V3 from the ESP32.",
    ]
    for i, s in enumerate(notes):
        tag(ax, 3, 18 - 3.2 * i, s, INK, 8.5)
    fig.savefig(OUT / "rocky-signals.png", facecolor=PAPER)
    plt.close(fig)


# ------------------------------------------------------------------ protractor (print at 100 %)
def protractor():
    import numpy as np

    mm = 1 / 25.4
    W, H = 210, 297
    fig = plt.figure(figsize=(W * mm, H * mm))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.text(W / 2, H - 18, "Servo protractor: print at 100 % (actual size)", ha="center", fontsize=13, weight="bold")
    ax.text(W / 2, H - 25, "Check: the scale bar below is 100 mm. Pierce the centre, slip it over the spline, "
            "turn the paper until 0 lines up with the horn at 1500 µs.", ha="center", fontsize=7.5, color=MUTED)
    for cx, cy, R in ((W / 2, 203, 48), (W / 2, 85, 48)):
        ax.add_patch(Circle((cx, cy), R, fc="none", ec=INK, lw=0.8))
        ax.add_patch(Circle((cx, cy), 3.2, fc="none", ec=INK, lw=0.6))
        ax.plot([cx - 1.5, cx + 1.5], [cy, cy], color=INK, lw=0.5)
        ax.plot([cx, cx], [cy - 1.5, cy + 1.5], color=INK, lw=0.5)
        for d in range(-180, 180, 5):
            a = np.radians(90 - d)   # 0 straight up, + clockwise
            big = d % 45 == 0
            r0 = R - (9 if big else 4 if d % 15 == 0 else 2.5)
            ax.plot([cx + r0 * np.cos(a), cx + R * np.cos(a)], [cy + r0 * np.sin(a), cy + R * np.sin(a)],
                    color=RED if abs(d) == 45 else INK, lw=1.4 if big else 0.6)
            if big:
                rt = R + 5
                lab = "0" if d == 0 else ("45 cw" if d == 45 else "45 ccw" if d == -45 else f"{abs(d)}")
                ax.text(cx + rt * np.cos(a), cy + rt * np.sin(a), lab, ha="center", va="center", fontsize=8,
                        color=RED if abs(d) == 45 else INK, weight="bold" if abs(d) == 45 else "normal")
            if big and d in (45, -45, 0):
                ax.plot([cx + 4 * np.cos(a), cx + (R - 9) * np.cos(a)], [cy + 4 * np.sin(a), cy + (R - 9) * np.sin(a)],
                        color=RED if d else INK, lw=0.5, ls=(0, (4, 3)))
        ax.text(cx, cy - R - 10, "clockwise and counter-clockwise as seen looking down at the horn", ha="center",
                fontsize=7, color=MUTED)
    ax.plot([55, 155], [15, 15], color=INK, lw=1.2)
    for x in range(55, 156, 10):
        ax.plot([x, x], [15, 17.5 if x % 50 else 19], color=INK, lw=0.8)
    ax.text(105, 10, "100 mm", ha="center", fontsize=8)
    fig.savefig(OUT / "protractor.pdf")
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    power()
    signals()
    protractor()
    print("wrote", ", ".join(p.name for p in sorted(OUT.iterdir())))
