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
def foot_phase(phase, duty):
    """(k, z): k runs +1/2 -> -1/2 through stance (the foot moves back under the body at constant speed) and
    back to +1/2 through swing on a cycloid; z is the lift as a share of the step height."""
    if phase < duty:
        return 0.5 - phase / duty, 0.0
    s = (phase - duty) / (1 - duty)
    return -0.5 + (s - sin(2 * pi * s) / (2 * pi)), (1 - cos(2 * pi * s)) / 2


def foot_offset(phase, duty, stride, step_h):
    """(dx, dz) of a foot relative to its nominal spot. dx forward."""
    k, z = foot_phase(phase, duty)
    return k * stride, z * step_h


class Gait:
    """Joint targets over time. gait: 'stand', 'standup' or a key of PATTERNS. Walking starts at t_start, the
    stride ramping up over P.RAMP_S.

    Each foot's stride is a 2D vector: forward `stride`, sideways `stride_y` (strafe), plus `yaw_step` (rad
    per step) times the foot's tangent about the body centre (turning; positive = left, counter-clockwise).
    `step_h` and `height` override the step height and the body height. 'standup' starts with the body on
    the floor and the feet at z0 (body frame), and pushes the feet down to the standing height over T s."""

    def __init__(self, robot, gait, f=1.0, stride=0.0, t_start=0.5, duty=None, step_h=None, height=None,
                 stride_y=0.0, yaw_step=0.0, standup=None):
        self.robot, self.gait, self.f, self.stride, self.t_start = robot, gait, f, stride, t_start
        self.stride_y, self.yaw_step, self.standup = stride_y, yaw_step, standup
        self.feet = quad_nominal_feet() if robot == "quad" else hex_nominal_feet()
        if height is not None:
            for p in self.feet.values():
                p[2] = -height
        self.ik = quad_ik if robot == "quad" else hex_ik
        self.legs = list(self.feet)
        self.step_h = P.STEP_HEIGHT[robot] if step_h is None else step_h
        self.svec = {leg: np.array([stride, stride_y]) + yaw_step * np.array([-p[1], p[0]])
                     for leg, p in self.feet.items()}
        if gait not in ("stand", "standup"):
            self.offsets, self.duty = PATTERNS[gait]
            if duty:
                self.duty = duty

    def walking(self):
        return self.gait not in ("stand", "standup")

    def speed_cmd(self):
        return self.stride * self.f / self.duty if self.walking() else 0.0

    def yaw_rate_cmd(self):
        return self.yaw_step * self.f / self.duty if self.walking() else 0.0

    def foot_targets(self, t):
        out = {}
        for leg, p0 in self.feet.items():
            p = p0.copy()
            if self.gait == "standup":
                a = min(1.0, max(0.0, (t - self.t_start) / self.standup["T"]))
                a = a * a * (3 - 2 * a)                                   # smoothstep
                p[2] = self.standup["z0"] + (p0[2] - self.standup["z0"]) * a
            elif self.walking() and t > self.t_start:
                tw = t - self.t_start
                ramp = min(1.0, tw / P.RAMP_S)
                phase = (tw * self.f + self.offsets[leg]) % 1.0
                k, z = foot_phase(phase, self.duty)
                p[0] += k * self.svec[leg][0] * ramp
                p[1] += k * self.svec[leg][1] * ramp
                p[2] += z * self.step_h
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
