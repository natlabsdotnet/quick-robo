"""Every number the Quick Robo simulations use.

(DS) = datasheet. (D) = our design, from docs/budget-10k.md and docs/hexapod-budget.md; the CAD replaces
these later. (E) = estimate. The servo internals (control band, minimum drive, backlash, potentiometer
noise, loop rate) are not published for hobby servos, so the study brackets them with "good", "typical"
and "poor" units instead of pretending to know them.
"""
from math import radians

KGCM = 0.0980665                 # N*m per kg*cm

# ---------------------------------------------------------------- timing and electronics
PHYS_DT = 0.0005                 # s; 2 kHz physics, needed for the stiff backlash stops
FRAME_HZ = 50                    # (D) ESP32 control loop and PCA9685 frame rate (safe for MG996R)
PCA_TICK_US = 1e6 / FRAME_HZ / 4096   # (DS) PCA9685: 12-bit counter per frame -> 4.88 us per tick at 50 Hz
LATENCY_FRAMES = 1               # (E) a command reaches the servo one frame after the ESP32 computes it
RAIL_V = 6.0                     # (D) buck output for the servo rail
BUCK_LIMIT_A = 12.0              # (DS) XL4016: 8 A continuous, 12 A peak; modelled as a hard current limit
BUCK_RATED_A = 8.0               # (DS) continuous rating; time above it is reported
SAMPLE_HZ = 500                  # logging rate for the metrics

# ---------------------------------------------------------------- servos (datasheet)
# Two operating points per servo: voltage (V), stall torque (kg*cm), no-load time for 60 deg (s), stall current (A).
SERVOS = {
    "MG996R": dict(v=(4.8, 6.0), torque=(9.4, 11.0), sec60=(0.17, 0.14), stall_a=(2.0, 2.5),
                   pulse=(500.0, 2500.0), range_deg=180.0, deadband_us=5.0, mass=0.055,
                   size=(0.0407, 0.0197, 0.0429), friction_nm=0.06),
    "DS3218MG": dict(v=(5.0, 6.8), torque=(18.0, 21.5), sec60=(0.16, 0.14), stall_a=(1.8, 2.2),
                     pulse=(500.0, 2500.0), range_deg=180.0, deadband_us=3.0, mass=0.060,
                     size=(0.040, 0.020, 0.0405), friction_nm=0.05),
}
# MG996R stall current is given at 6 V only (2.5 A); the 4.8 V point scales it with voltage (E).
# friction_nm: gear-train Coulomb friction at the output (E, ~0.5 kg*cm).
ARMATURE = 0.003                 # kg*m^2 reflected rotor inertia (E): with it a no-load 60 deg move takes ~0.15 s,
                                 # matching the datasheet speeds
IDLE_A = 0.01                    # A, servo electronics

# ---------------------------------------------------------------- servo internals (estimates, bracketed)
# mode "pwm": digital servo, the drive duty follows the error at `hz`; "pulse": analog-style, one drive pulse per
# frame whose length follows the error. e_full: error (deg) for full drive. u_min: smallest drive once outside the
# dead band. kd: damping on the output speed (share of full drive at no-load speed). backlash_deg: total gear lash.
QUALITY = {
    "MG996R": {
        # "ideal" is a reference: the same motor and gears with no slack, noise or dead band, and a well-damped
        # loop (full drive at 3 deg error, damping ratio ~0.7). A stiffer 0.5 deg band chattered against the floor.
        "ideal":   dict(torque_factor=1.00, backlash_deg=0.02, pot_sd=0.0, pot_q=0.01, mode="pwm", hz=1000,
                        e_full=3.0, u_min=0.0, kd=1.4, deadband_us=0.1),
        "good":    dict(torque_factor=1.00, backlash_deg=1.0, pot_sd=0.08, pot_q=0.18, mode="pwm", hz=200,
                        e_full=4.0, u_min=0.12, kd=0.0),
        "typical": dict(torque_factor=0.85, backlash_deg=1.5, pot_sd=0.15, pot_q=0.25, mode="pwm", hz=200,
                        e_full=5.0, u_min=0.15, kd=0.0),
        "poor":    dict(torque_factor=0.75, backlash_deg=2.5, pot_sd=0.25, pot_q=0.35, mode="pulse", hz=50,
                        e_full=6.0, u_min=0.20, kd=0.0),
    },
    "DS3218MG": {
        "ideal":   dict(torque_factor=1.00, backlash_deg=0.02, pot_sd=0.0, pot_q=0.01, mode="pwm", hz=1000,
                        e_full=3.0, u_min=0.0, kd=1.4, deadband_us=0.1),
        "good":    dict(torque_factor=1.00, backlash_deg=0.4, pot_sd=0.04, pot_q=0.09, mode="pwm", hz=330,
                        e_full=2.0, u_min=0.06, kd=0.3),
        "typical": dict(torque_factor=0.95, backlash_deg=0.6, pot_sd=0.06, pot_q=0.12, mode="pwm", hz=330,
                        e_full=2.5, u_min=0.08, kd=0.25),
        "poor":    dict(torque_factor=0.90, backlash_deg=1.0, pot_sd=0.10, pot_q=0.18, mode="pwm", hz=300,
                        e_full=3.0, u_min=0.10, kd=0.15),
    },
}

# ---------------------------------------------------------------- quadruped, ~80 % of the reel's size (D)
QUAD = dict(
    hip_x=0.11, hip_y=0.05,          # hip-roll axes at (+-hip_x, +-hip_y); roll axis along x
    leg_offset=0.035,                # leg plane outboard of the roll axis (feet ~3.5 cm outboard)
    l1=0.10, l2=0.11,                # upper / lower leg
    height=0.15,                     # standing hip height
    foot_r=0.012, foot_mu=0.9,       # TPU feet
    body_size=(0.30, 0.09, 0.06),
    # masses (kg): body = frame + shells 0.25, 3S 1500 mAh 0.125, electronics 0.21, screws 0.03
    body_mass=0.615,
    shoulder_mass=0.015, upper_mass=0.028, lower_mass=0.017,   # printed parts (+bearing, screws)
    servo={"roll": "MG996R", "pitch": "MG996R", "knee": "DS3218MG"},
    bucks=2,                         # one per front / rear pair
)

# ---------------------------------------------------------------- hexapod, 18 x MG996R, compact (D)
HEX = dict(
    mounts={  # leg: (x, y, mount angle deg)
        "LF": (0.060, 0.045, 45.0), "LM": (0.0, 0.065, 90.0), "LR": (-0.060, 0.045, 135.0),
        "RF": (0.060, -0.045, -45.0), "RM": (0.0, -0.065, -90.0), "RR": (-0.060, -0.045, -135.0),
    },
    coxa=0.045, femur=0.08, tibia=0.14,   # femur rises to a high knee, tibia comes down near-vertical
    reach=0.115,                     # rest: foot 11.5 cm from the coxa axis (femur reach 7 cm)
    height=0.10,                     # body (coxa axis) height above the ground
    foot_r=0.008, foot_mu=0.45,      # hard PLA tips
    body_size=(0.17, 0.12, 0.05),
    # body = 3S 2200 mAh 0.18, electronics 0.25, plates + shell 0.25, screws 0.05 (+ 6 coxa servos)
    body_mass=0.73,
    coxa_mass=0.017, femur_mass=0.015, tibia_mass=0.018,
    servo={"coxa": "MG996R", "femur": "MG996R", "tibia": "MG996R"},
    bucks=2,                         # one per side
)
HEX_LIGHT_BODY_MASS = 0.53          # the 1.8 kg variant: 1500 mAh pack, thin shell, no display

# ---------------------------------------------------------------- contact (E)
FLOOR_MU_SCALE = 1.0
SOLREF_CONTACT = (0.004, 1.0)

# ---------------------------------------------------------------- gaits (D)
STEP_HEIGHT = {"quad": 0.03, "hex": 0.03}
RAMP_S = 1.0                         # stride ramps up over the first second of walking


def rad(deg):
    return radians(deg)
