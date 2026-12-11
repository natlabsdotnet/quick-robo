"""Leg inverse kinematics and open-loop gaits for both robots.

Joint conventions match robots.py:
- quadruped: roll about +x, pitch and knee about +y; zero = leg straight down; the knee bends backward
  (Spot style);
- hexapod: coxa about +z in the mount frame; femur and tibia about -y (positive = up); zero = leg straight out.

Feet move on a cycloid in swing and at constant body-frame speed in stance. The reference hexapod's creator
found that a non-constant stance speed made the feet slip.
"""
from math import acos, atan2, cos, hypot, pi, radians, sin, sqrt

import numpy as np

import params as P

PATTERNS = {   # leg -> phase offset; stance while (t*f + offset) mod 1 < duty
    "trot":   ({"LF": 0.0, "RH": 0.0, "RF": 0.5, "LH": 0.5}, 0.65),   # 0.55 rocked and slipped (half speed); 0.65 tracks
    "tripod": ({"LF": 0.0, "RM": 0.0, "LR": 0.0, "RF": 0.5, "LM": 0.5, "RR": 0.5}, 0.5),
    "ripple": ({"LF": 2 / 3, "LM": 1 / 3, "LR": 0.0, "RF": 1 / 6, "RM": 5 / 6, "RR": 0.5}, 2 / 3),
    "wave":   ({"LR": 0.0, "LM": 1 / 6, "LF": 2 / 6, "RR": 3 / 6, "RM": 4 / 6, "RF": 5 / 6}, 5 / 6),
}


def _clamp(x):
    return max(-1.0, min(1.0, x))


# ---------------------------------------------------------------- quadruped
def quad_hips():
    q = P.QUAD
    return {"LF": (q["hip_x"], q["hip_y"], 1), "RF": (q["hip_x"], -q["hip_y"], -1),
            "LH": (-q["hip_x"], q["hip_y"], 1), "RH": (-q["hip_x"], -q["hip_y"], -1)}


def quad_nominal_feet():
    q = P.QUAD
    return {leg: np.array([x, y + s * q["leg_offset"], -q["height"]]) for leg, (x, y, s) in quad_hips().items()}


def quad_ik(leg, p):
    """Foot target p (body frame) -> (roll, pitch, knee) in rad."""
    q = P.QUAD
    x, y, s = quad_hips()[leg]
    px, py, pz = p[0] - x, p[1] - y, p[2]
    d = q["leg_offset"] * s
    h = sqrt(max(py * py + pz * pz - d * d, 1e-9))
    roll = atan2(pz, py) - atan2(-h, d)
    l1, l2 = q["l1"], q["l2"]
    D2 = px * px + h * h
    knee = -acos(_clamp((D2 - l1 * l1 - l2 * l2) / (2 * l1 * l2)))
    psi = atan2(-px, h)
    delta = atan2(l2 * sin(knee), l1 + l2 * cos(knee))
    return roll, psi - delta, knee


# ---------------------------------------------------------------- hexapod
def hex_nominal_feet():
    h = P.HEX
    out = {}
    for leg, (x, y, ang) in h["mounts"].items():
        a = radians(ang)
        out[leg] = np.array([x + h["reach"] * cos(a), y + h["reach"] * sin(a), -h["height"]])
    return out


def hex_ik(leg, p):
    """Foot target p (body frame) -> (coxa, femur, tibia) in rad."""
    h = P.HEX
    x, y, ang = h["mounts"][leg]
    a = radians(ang)
    rx, ry, rz = p[0] - x, p[1] - y, p[2]
    lx = cos(a) * rx + sin(a) * ry
    ly = -sin(a) * rx + cos(a) * ry
    coxa = atan2(ly, lx)
    r = hypot(lx, ly) - h["coxa"]
    D = max(hypot(r, rz), 1e-6)
    lf, lt = h["femur"], h["tibia"]
    femur = atan2(rz, r) + acos(_clamp((lf * lf + D * D - lt * lt) / (2 * lf * D)))
    tibia = -(pi - acos(_clamp((lf * lf + lt * lt - D * D) / (2 * lf * lt))))
    return coxa, femur, tibia


# ---------------------------------------------------------------- gait
def foot_offset(phase, duty, stride, step_h):
    """(dx, dz) of a foot relative to its nominal spot. dx forward."""
    if phase < duty:
        return stride / 2 - stride * (phase / duty), 0.0
    s = (phase - duty) / (1 - duty)
    return -stride / 2 + stride * (s - sin(2 * pi * s) / (2 * pi)), step_h * (1 - cos(2 * pi * s)) / 2


class Gait:
    """Joint targets over time. gait: 'stand' or a key of PATTERNS. Walking starts at t_start, the stride
    ramping up over P.RAMP_S."""

    def __init__(self, robot, gait, f=1.0, stride=0.0, t_start=0.5, duty=None):
        self.robot, self.gait, self.f, self.stride, self.t_start = robot, gait, f, stride, t_start
        self.feet = quad_nominal_feet() if robot == "quad" else hex_nominal_feet()
        self.ik = quad_ik if robot == "quad" else hex_ik
        self.legs = list(self.feet)
        self.step_h = P.STEP_HEIGHT[robot]
        if gait != "stand":
            self.offsets, self.duty = PATTERNS[gait]
            if duty:
                self.duty = duty

    def speed_cmd(self):
        return 0.0 if self.gait == "stand" else self.stride * self.f / self.duty

    def foot_targets(self, t):
        out = {}
        for leg, p0 in self.feet.items():
            p = p0.copy()
            if self.gait != "stand" and t > self.t_start:
                tw = t - self.t_start
                stride = self.stride * min(1.0, tw / P.RAMP_S)
                phase = (tw * self.f + self.offsets[leg]) % 1.0
                dx, dz = foot_offset(phase, self.duty, stride, self.step_h)
                p[0] += dx
                p[2] += dz
            out[leg] = p
        return out

    def joint_targets(self, t, order):
        """Angles in the order of the robot's joint list (names like 'LF_roll')."""
        ang = {}
        for leg, p in self.foot_targets(t).items():
            for name, v in zip(("roll", "pitch", "knee") if self.robot == "quad" else ("coxa", "femur", "tibia"),
                               self.ik(leg, p)):
                ang[f"{leg}_{name}"] = v
        return np.array([ang[j] for j in order])
