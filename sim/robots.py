"""MJCF builders for the two Quick Robo designs.

Every servo joint is two coaxial hinges:
- `<name>_m`, the motor side: the reflected rotor inertia (armature) and the gear friction, driven by the
  servo torque;
- `<name>_b`, a hinge limited to +-backlash/2 that carries the link.

The output angle the potentiometer reads is q_m + q_b. Torque only reaches the link when the slack is taken
up, which is the mechanism behind servo hunting.

Reality-check options (`opts`, used by reality.py):
- flex=(k, c): a third, sprung hinge `<name>_k` (N*m/rad, N*m*s/rad) between the servo output and the link:
  the give of the printed bracket, the horn and the link, which the servo's potentiometer can't see;
- foot_mu: foot friction; bucks: how many buck converters share the servos; armature: reflected rotor inertia;
- terrain: dict(hfield=dict(n, r, elev), cables=[x...], cable_r, mat_x, mat_h): a bumpy height field
  (its heights are filled in after compiling, see study.make_terrain), cables lying across the path, and the
  raised edge of a floor mat.

Feet and lower links collide with the floor only; the legs don't collide with each other or the body.
The floor's friction is low on purpose: MuJoCo takes the larger of the two geoms' friction, so the feet set it.
"""
from math import cos, radians, sin

import numpy as np

import params as P

FLOOR = """
  <asset>
    <texture name="sky" type="skybox" builtin="gradient" rgb1="0.96 0.96 0.97" rgb2="0.85 0.86 0.88" width="256" height="256"/>
    <texture name="grid" type="2d" builtin="checker" rgb1="0.86 0.86 0.86" rgb2="0.78 0.78 0.78" width="256" height="256" mark="none"/>
    <material name="grid" texture="grid" texrepeat="5 5" texuniform="true" reflectance="0.04"/>
  </asset>"""


def _xyaxes(cam, target):
    f = np.asarray(target, float) - np.asarray(cam, float)
    f /= np.linalg.norm(f)
    right = np.cross(f, [0, 0, 1.0])
    right /= np.linalg.norm(right)
    up = np.cross(right, f)
    return " ".join(f"{v:.4f}" for v in (*right, *up))


def _terrain_xml(terrain):
    """Extra assets and world geoms for an uneven floor."""
    if not terrain:
        return "", ""
    asset, geoms = "", ""
    h = terrain.get("hfield")
    if h:
        asset = f'\n    <hfield name="terrain" nrow="{h["n"]}" ncol="{h["n"]}" size="{h["r"]} {h["r"]} {h["elev"]} 0.005"/>'
        geoms += (f'\n    <geom name="terrain" type="hfield" hfield="terrain" material="grid" contype="1" conaffinity="1" '
                  f'friction="0.1 0.005 0.0001"/>')
    r = terrain.get("cable_r", 0.004)
    for x in terrain.get("cables", []):
        geoms += (f'\n    <geom type="capsule" fromto="{x} -1 {r} {x} 1 {r}" size="{r}" rgba="0.1 0.1 0.1 1" '
                  f'contype="1" conaffinity="1" friction="0.1 0.005 0.0001"/>')
    if terrain.get("mat_x") is not None:
        mh = terrain.get("mat_h", 0.008)
        geoms += (f'\n    <geom type="box" pos="{terrain["mat_x"] + 2.0} 0 {mh / 2}" size="2 1 {mh / 2}" rgba="0.35 0.35 0.4 1" '
                  f'contype="1" conaffinity="1" friction="0.1 0.005 0.0001"/>')
    return asset, geoms


def _head(name, terrain=None):
    t_asset, t_geoms = _terrain_xml(terrain)
    floor = FLOOR.replace("</asset>", t_asset + "\n  </asset>") if t_asset else FLOOR
    return f"""<mujoco model="{name}">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="{P.PHYS_DT}" integrator="implicitfast"/>
  <visual><global offwidth="1280" offheight="720"/><quality shadowsize="2048"/><map znear="0.01"/></visual>
  <default>
    <geom contype="0" conaffinity="0" solref="{P.SOLREF_CONTACT[0]} {P.SOLREF_CONTACT[1]}"/>
    <joint damping="0.0005"/>
    <default class="hit"><geom contype="1" conaffinity="2"/></default>
  </default>{floor}
  <worldbody>
    <light pos="0 0 3" dir="0 0 -1" directional="true" diffuse="0.75 0.75 0.75" specular="0.1 0.1 0.1" castshadow="true"/>
    <light pos="1 -1 2" dir="-1 1 -2" directional="true" diffuse="0.25 0.25 0.25"/>
    <geom name="floor" type="plane" size="20 20 0.1" material="grid" contype="1" conaffinity="1" friction="0.1 0.005 0.0001"/>{t_geoms}
"""


def _servo_box(model, pos, long_axis="x", rgba="0.08 0.08 0.09 1"):
    s = P.SERVOS[model]
    L, W, H = s["size"]
    half = {"x": (L / 2, W / 2, H / 2), "y": (W / 2, L / 2, H / 2), "z": (W / 2, H / 2, L / 2)}[long_axis]
    return (f'<geom type="box" pos="{pos[0]:.4f} {pos[1]:.4f} {pos[2]:.4f}" size="{half[0]:.4f} {half[1]:.4f} {half[2]:.4f}" '
            f'mass="{s["mass"]}" rgba="{rgba}"/>')


def _nest(opts):
    """Bodies opened per servo joint: rotor + link, plus a gear body when the link is sprung."""
    return 3 if (opts or {}).get("flex") else 2


def _joint_open(name, axis, model, quality, pos=(0, 0, 0), euler=None, opts=None):
    opts = opts or {}
    bl = radians(quality["backlash_deg"]) / 2
    fr = P.SERVOS[model]["friction_nm"]
    arm = opts.get("armature", P.ARMATURE)
    e = f' euler="{euler[0]:.5f} {euler[1]:.5f} {euler[2]:.5f}"' if euler else ""
    head = (f'<body name="{name}_rotor" pos="{pos[0]:.4f} {pos[1]:.4f} {pos[2]:.4f}"{e}>'
            f'<joint name="{name}_m" axis="{axis}" armature="{arm}" frictionloss="{fr}"/>'
            f'<inertial pos="0 0 0" mass="0.0005" diaginertia="1e-8 1e-8 1e-8"/>')
    lash = (f'<joint name="{name}_b" axis="{axis}" range="{-bl:.6f} {bl:.6f}" damping="0.0002" '
            f'solreflimit="0.0015 1" solimplimit="0.95 0.99 0.0002"{{arm}}/>')
    if not opts.get("flex"):
        return head + f'<body name="{name}">' + lash.format(arm="")
    k, c = opts["flex"]
    # output gear + horn (its own small inertia), then the sprung link
    return (head + f'<body name="{name}_gear">' + lash.format(arm=' armature="2e-5"')
            + '<inertial pos="0 0 0" mass="0.0005" diaginertia="1e-8 1e-8 1e-8"/>'
            + f'<body name="{name}"><joint name="{name}_k" axis="{axis}" stiffness="{k}" damping="{c}"/>')


def _tail(joints, cam_pos, cam_target):
    acts = "\n".join(f'    <motor name="{j}" joint="{j}_m" gear="1"/>' for j in joints)
    return f"""  </worldbody>
  <actuator>
{acts}
  </actuator>
  <sensor>
    <gyro name="gyro" site="imu"/>
    <accelerometer name="accel" site="imu"/>
  </sensor>
</mujoco>""", f'<camera name="track" mode="trackcom" pos="{cam_pos[0]} {cam_pos[1]} {cam_pos[2]}" xyaxes="{_xyaxes(cam_pos, cam_target)}"/>'


def quadruped(quality_of, body_mass=None, opts=None):
    """quality_of(model, joint) -> quality dict. Returns (xml, meta)."""
    opts = opts or {}
    q = P.QUAD
    bm = q["body_mass"] if body_mass is None else body_mass
    mu = opts.get("foot_mu", q["foot_mu"])
    L, W, H = q["body_size"]
    joints, models, groups = [], [], []
    legs = {"LF": (q["hip_x"], q["hip_y"], 1), "RF": (q["hip_x"], -q["hip_y"], -1),
            "LH": (-q["hip_x"], q["hip_y"], 1), "RH": (-q["hip_x"], -q["hip_y"], -1)}
    xml = [_head("quickrobo_quadruped", opts.get("terrain"))]
    xml.append(f'    <body name="base" pos="0 0 {q["height"] + 0.01}">\n      <freejoint/>\n      <site name="imu"/>')
    xml.append(f'      <geom class="hit" type="box" size="{L/2} {W/2} {H/2}" mass="{bm}" rgba="0.95 0.78 0.10 1"/>')
    smap = dict(q["servo"], **opts.get("servo_map", {}))
    for leg, (x, y, s) in legs.items():
        xml.append("      " + _servo_box(smap["roll"], (x - np.sign(x) * 0.03, y, 0.0), "x"))
    body_xml_end = len(xml)
    for leg, (x, y, s) in legs.items():
        d = q["leg_offset"] * s
        rm, pm, km = smap["roll"], smap["pitch"], smap["knee"]
        xml.append("      " + _joint_open(f"{leg}_roll", "1 0 0", rm, quality_of(rm, f"{leg}_roll"), (x, y, 0), opts=opts))
        xml.append(f'        <geom type="box" pos="0 {d/2:.4f} 0" size="0.016 {abs(d)/2:.4f} 0.016" mass="{q["shoulder_mass"]}" rgba="0.2 0.2 0.22 1"/>')
        xml.append("        " + _servo_box(pm, (0.0, d, 0.0), "z"))
        xml.append("        " + _joint_open(f"{leg}_pitch", "0 1 0", pm, quality_of(pm, f"{leg}_pitch"), (0, d, 0), opts=opts))
        xml.append(f'          <geom type="capsule" fromto="0 0 0 0 0 {-q["l1"]}" size="0.013" mass="{q["upper_mass"]}" rgba="0.95 0.78 0.10 1"/>')
        xml.append("          " + _servo_box(km, (0.0, 0.0, -(q["l1"] - 0.022)), "z"))
        xml.append("          " + _joint_open(f"{leg}_knee", "0 1 0", km, quality_of(km, f"{leg}_knee"), (0, 0, -q["l1"]), opts=opts))
        xml.append(f'            <geom class="hit" type="capsule" fromto="0 0 0 0 0 {-q["l2"]}" size="0.008" mass="{q["lower_mass"]}" rgba="0.12 0.12 0.13 1"/>')
        xml.append(f'            <geom class="hit" type="sphere" pos="0 0 {-q["l2"]}" size="{q["foot_r"]}" mass="0.005" '
                   f'friction="{mu} 0.005 0.0001" rgba="0.96 0.45 0.19 1"/>')
        xml.append(f'            <site name="{leg}_foot" pos="0 0 {-q["l2"]}"/>')
        xml.append("</body>" * (3 * _nest(opts)))
        for j, m in (("roll", rm), ("pitch", pm), ("knee", km)):
            joints.append(f"{leg}_{j}")
            models.append(m)
            groups.append(0 if opts.get("bucks", q["bucks"]) == 1 or leg.endswith("F") else 1)   # front / rear buck
    tail, cam = _tail(joints, (0.42, -0.62, 0.22), (0.0, 0.0, -0.06))
    xml.insert(body_xml_end, "      " + cam)
    xml.append("    </body>")
    xml.append(tail)
    meta = dict(robot="quad", joints=joints, models=models, groups=groups, legs=list(legs),
                feet=[f"{l}_foot" for l in legs], height=q["height"])
    return "\n".join(xml), meta


def hexapod(quality_of, body_mass=None, opts=None):
    opts = opts or {}
    h = P.HEX
    bm = h["body_mass"] if body_mass is None else body_mass
    mu = opts.get("foot_mu", h["foot_mu"])
    bucks = opts.get("bucks", h["bucks"])
    L, W, H = h["body_size"]
    joints, models, groups = [], [], []
    xml = [_head("quickrobo_hexapod", opts.get("terrain"))]
    xml.append(f'    <body name="base" pos="0 0 {h["height"] + 0.01}">\n      <freejoint/>\n      <site name="imu"/>')
    xml.append(f'      <geom class="hit" type="box" size="{L/2} {W/2} {H/2}" mass="{bm}" rgba="0.17 0.17 0.19 1"/>')
    xml.append(f'      <geom type="cylinder" pos="{L/2 - 0.004} 0 0.005" euler="0 1.5708 0" size="0.017 0.003" mass="0.001" rgba="0.55 0.85 1 1"/>')
    smap = dict(h["servo"], **opts.get("servo_map", {}))
    for leg, (x, y, ang) in h["mounts"].items():
        xml.append("      " + _servo_box(smap["coxa"], (x * 0.8, y * 0.8, 0.0), "z", rgba="0.05 0.05 0.06 1"))
    body_xml_end = len(xml)
    for leg, (x, y, ang) in h["mounts"].items():
        a = radians(ang)
        cm, fm, tm = smap["coxa"], smap["femur"], smap["tibia"]
        xml.append("      " + _joint_open(f"{leg}_coxa", "0 0 1", cm, quality_of(cm, f"{leg}_coxa"), (x, y, 0), euler=(0, 0, a), opts=opts))
        xml.append(f'        <geom type="box" pos="{h["coxa"]/2:.4f} 0 0" size="{h["coxa"]/2:.4f} 0.012 0.012" mass="{h["coxa_mass"]}" rgba="0.25 0.25 0.27 1"/>')
        xml.append("        " + _servo_box(fm, (h["coxa"], 0.0, 0.0), "y", rgba="0.05 0.05 0.06 1"))
        xml.append("        " + _joint_open(f"{leg}_femur", "0 -1 0", fm, quality_of(fm, f"{leg}_femur"), (h["coxa"], 0, 0), opts=opts))
        xml.append(f'          <geom type="capsule" fromto="0 0 0 {h["femur"]} 0 0" size="0.011" mass="{h["femur_mass"]}" rgba="0.25 0.25 0.27 1"/>')
        xml.append("          " + _servo_box(tm, (h["femur"] - 0.012, 0.0, 0.0), "y", rgba="0.05 0.05 0.06 1"))
        xml.append("          " + _joint_open(f"{leg}_tibia", "0 -1 0", tm, quality_of(tm, f"{leg}_tibia"), (h["femur"], 0, 0), opts=opts))
        xml.append(f'            <geom class="hit" type="capsule" fromto="0 0 0 {h["tibia"]} 0 0" size="0.008" mass="{h["tibia_mass"]}" rgba="0.2 0.2 0.22 1"/>')
        xml.append(f'            <geom class="hit" type="sphere" pos="{h["tibia"]} 0 0" size="{h["foot_r"]}" mass="0.003" '
                   f'friction="{mu} 0.005 0.0001" rgba="0.96 0.45 0.19 1"/>')
        xml.append(f'            <site name="{leg}_foot" pos="{h["tibia"]} 0 0"/>')
        xml.append("</body>" * (3 * _nest(opts)))
        for j, m in (("coxa", cm), ("femur", fm), ("tibia", tm)):
            joints.append(f"{leg}_{j}")
            models.append(m)
            if bucks == 3:
                groups.append({"F": 0, "M": 1, "R": 2}[leg[1]])   # front / middle / rear pair
            else:
                groups.append(0 if leg.startswith("L") else 1)     # left / right buck
    tail, cam = _tail(joints, (0.42, -0.6, 0.24), (0.0, 0.0, -0.05))
    xml.insert(body_xml_end, "      " + cam)
    xml.append("    </body>")
    xml.append(tail)
    meta = dict(robot="hex", joints=joints, models=models, groups=groups, legs=list(h["mounts"]),
                feet=[f"{l}_foot" for l in h["mounts"]], height=h["height"])
    return "\n".join(xml), meta
