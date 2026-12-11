"""Hobby-servo model, vectorised over every joint of a robot.

What a real hobby servo does, and what this models:
- The PCA9685 sends a pulse every 20 ms; its width is quantised to 4.88 us ticks. The servo turns it into a
  target angle: 0.09 deg/us on a 180 deg servo, so one tick is 0.44 deg.
- The servo's own controller reads the output-shaft potentiometer (noisy, quantised), compares it with the
  target and drives the motor through an H-bridge:
  - inside the dead band (5 us MG996R, 3 us DS3218) the motor is off;
  - outside it, the drive is proportional to the error, with a minimum kick, up to full;
  - digital servos ("pwm") update the drive at a few hundred Hz and damp on speed;
  - analog-style servos ("pulse") give one drive pulse per frame.
- The DC motor: torque = stall torque x (drive - speed / no-load speed), scaled with the rail voltage.
- Gear backlash sits between the motor side and the output. The potentiometer is on the output, so the
  controller sees the slack only through its effect. Backlash, the dead band and the minimum kick together
  are what make cheap servos hunt (jitter). Backlash is modelled in the MJCF as a second, limited hinge.
- Each buck feeds a group of servos. Past its current limit the rail voltage drops, and so does every
  servo's torque.

Reality-check options (`opts`, used by reality.py; with none set the bank behaves exactly as above):
- brake: inside the dead band the H-bridge shorts the motor (back-EMF braking) instead of letting it coast;
- calib: what is left after trimming each servo by eye: a centre offset and a travel-gain error per servo;
- buck_limit_a, r_lead, r_bus: the buck's current limit, and the resistance of each servo lead and of the
  bus from the buck to its group, which drop the voltage a servo sees when current flows;
- thermal: a two-node heat model per servo (winding -> motor housing and case -> air). Hot copper raises
  the resistance and hot ferrite magnets lose flux, so a hot servo is weaker and draws more current for the
  same torque. `speedup` compresses thermal time, so a minute of simulation can stand for 20 minutes of use.
Heat is always estimated, thermal model or not, two ways: "slow" for a motor driven in on/off pulses (all
the electrical power of a stalled servo becomes heat: V x I), "fast" for a smooth high-frequency PWM drive
(I^2 R). Hobby servos pulse their motors, so "slow" is the expected case and "fast" the optimistic bound.
"""
import numpy as np

import params as P


class ServoBank:
    def __init__(self, models, qualities, groups, seed=0, opts=None):
        """models: servo model name per joint; qualities: quality dict per joint; groups: buck index per joint;
        opts: reality-check options (see the module docstring)."""
        opts = opts or {}
        n = len(models)
        self.n = n
        rng = np.random.default_rng(seed)
        self.rng = rng
        spec = [P.SERVOS[m] for m in models]
        qf = np.array([q["torque_factor"] for q in qualities])
        self.v_pts = np.array([s["v"] for s in spec])                                       # (n, 2) V
        self.tau_pts = np.array([[t * P.KGCM for t in s["torque"]] for s in spec]) * qf[:, None]   # N*m
        sf = np.array([q.get("speed_factor", 1.0) for q in qualities])
        self.w_pts = np.array([[np.radians(60.0) / x for x in s["sec60"]] for s in spec]) * sf[:, None]   # rad/s
        self.i_pts = np.array([s["stall_a"] for s in spec]) * qf[:, None]                    # A
        deg_per_us = np.array([s["range_deg"] / (s["pulse"][1] - s["pulse"][0]) for s in spec])
        self.rad_per_us = np.radians(deg_per_us)
        self.center_us = np.array([(s["pulse"][0] + s["pulse"][1]) / 2 for s in spec])
        self.db_half = np.array([q.get("deadband_us", s["deadband_us"]) / 2 for s, q in zip(spec, qualities)]) * self.rad_per_us
        self.e_full = np.radians([q["e_full"] for q in qualities])
        self.u_min = np.array([q["u_min"] for q in qualities])
        self.kd = np.array([q["kd"] for q in qualities])
        self.pulse_mode = np.array([q["mode"] == "pulse" for q in qualities])
        self.period = np.array([1.0 / q["hz"] for q in qualities])
        self.frame_hz = opts.get("frame_hz", P.FRAME_HZ)
        self.tick_us = 1e6 / self.frame_hz / 4096                      # PCA9685 step at this frame rate
        if "frame_hz" in opts:                                         # analog servos drive once per input pulse
            self.period = np.where(self.pulse_mode, 1.0 / self.frame_hz, self.period)
        self.pot_sd = np.radians([q["pot_sd"] for q in qualities])
        self.pot_q = np.radians([q["pot_q"] for q in qualities])
        self.next_update = rng.uniform(0, 1, n) * self.period          # controllers aren't in phase
        self.target = np.zeros(n)                                     # output-angle target (rad)
        self.u = np.zeros(n)                                          # drive in [-1, 1]
        self.drive_sign = np.zeros(n)
        self.on_until = np.zeros(n)
        self.groups = np.asarray(groups)
        self.ngroups = int(self.groups.max()) + 1
        self.v_group = np.full(self.ngroups, P.RAIL_V)
        self.reversals = np.zeros(n)                                  # drive direction changes (for "buzz")
        self._last_sign = np.zeros(n)
        # ---- reality-check options; the defaults reproduce the original study exactly
        self.brake = np.array([bool(q.get("brake", opts.get("brake", False))) for q in qualities])
        cal = opts.get("calib")
        if cal:                                                       # own generator: the main one is untouched
            crng = np.random.default_rng(1000 + seed + int(cal.get("seed", 0)))
            self.cal_off = np.radians(crng.normal(0.0, cal.get("offset_deg", 0.0), n))
            self.cal_gain = 1.0 + crng.normal(0.0, cal.get("gain_sd", 0.0), n) + cal.get("gain_common", 0.0)
        else:
            self.cal_off, self.cal_gain = np.zeros(n), np.ones(n)
        if cal and cal.get("gain_group"):                              # one oscillator error per PCA9685 board
            self.cal_gain = self.cal_gain + np.asarray(cal["gain_group"])[np.asarray(groups)]
        self.disabled = np.zeros(n, bool)                              # no pulses: the servo goes limp
        self.driving = np.zeros(n, bool)
        self.buck_limit = opts.get("buck_limit_a", P.BUCK_LIMIT_A)
        self.r_lead = opts.get("r_lead", 0.0)
        self.r_bus = opts.get("r_bus", 0.0)
        self.i_prev = np.zeros(n)
        self.i_group_prev = np.zeros(self.ngroups)
        self.r0 = self.v_pts[:, 1] / self.i_pts[:, 1]                 # ohm, motor + bridge, from the stall point
        self.heat_slow = np.zeros(n)                                  # W, pulsed drive (expected)
        self.heat_fast = np.zeros(n)                                  # W, smooth PWM (optimistic)
        self.th = opts.get("thermal")
        if self.th:
            self.Tw = np.full(n, float(self.th["T_amb"]))             # winding
            self.Th = np.full(n, float(self.th["T_amb"]))             # motor housing and case

    def _interp(self, pts, v):
        """Datasheet points, linear between them and above; below the lower point torque, speed and current
        fall in proportion to the voltage (a DC motor), so a sagging rail really does weaken the servo."""
        v0, v1 = self.v_pts[:, 0], self.v_pts[:, 1]
        lin = pts[:, 0] + (pts[:, 1] - pts[:, 0]) * (v - v0) / (v1 - v0)
        return np.where(v >= v0, lin, pts[:, 0] * np.maximum(v, 0.0) / v0)

    def stall_torque(self, v=P.RAIL_V):
        return self._interp(self.tau_pts, np.full(self.n, v))

    def angle_to_pulse(self, angle):
        """Commanded output angle (rad, 0 = horn centred) -> PCA9685 pulse, quantised to ticks."""
        us = self.center_us + angle / self.rad_per_us
        return np.round(us / self.tick_us) * self.tick_us

    def receive(self, pulse_us):
        """A new frame reaches the servos: the pulse width becomes the target angle."""
        self.target = (pulse_us - self.center_us) * self.rad_per_us * self.cal_gain + self.cal_off

    def step(self, t, q_out, w_motor, w_out, dt=P.PHYS_DT):
        """One physics step. q_out: output angle (pot side); w_motor: motor-side speed; w_out: output speed.
        Returns motor torque (N*m) and current (A) per joint."""
        v = self.v_group[self.groups]
        if self.r_lead or self.r_bus:                                  # wiring drop, from the last step's currents
            v = v - self.i_prev * self.r_lead - self.i_group_prev[self.groups] * self.r_bus
        tau_s = self._interp(self.tau_pts, v)
        w0 = self._interp(self.w_pts, v)
        i_s = self._interp(self.i_pts, v)
        rr = 1.0
        if self.th:
            kt = 1.0 + P.A_MAG * (self.Th - 25.0)                      # magnet flux (magnets sit in the housing)
            rr = 1.0 + P.A_CU * (self.Tw - 25.0)                       # copper resistance
            tau_s = tau_s * kt / rr
            w0 = w0 / kt
            i_s = i_s / rr

        due = t >= self.next_update
        if due.any():
            meas = q_out[due] + self.rng.normal(0.0, self.pot_sd[due])
            meas = np.round(meas / self.pot_q[due]) * self.pot_q[due]
            e = self.target[due] - meas
            mag = np.abs(e)
            outside = mag >= self.db_half[due]
            level = np.clip(np.maximum(self.u_min[due], mag / self.e_full[due]), 0.0, 1.0)
            u = np.where(outside, np.sign(e) * level, 0.0)
            u = np.where(outside, u - self.kd[due] * w_out[due] / w0[due], 0.0)
            u = np.clip(u, -1.0, 1.0)
            pm = self.pulse_mode[due]
            idx = np.flatnonzero(due)
            # analog style: full drive for a time proportional to the error, then off until the next frame
            self.on_until[idx[pm]] = t + np.abs(u[pm]) * self.period[idx[pm]]
            self.drive_sign[idx[pm]] = np.sign(u[pm])
            self.u[idx[~pm]] = u[~pm]
            self.next_update[due] += self.period[due]

        u_eff = np.where(self.pulse_mode, np.where(t < self.on_until, self.drive_sign, 0.0), self.u)
        u_eff = np.where(self.disabled, 0.0, u_eff)
        s = np.sign(u_eff)
        flipped = (s != 0) & (self._last_sign != 0) & (s != self._last_sign)
        self.reversals += flipped
        self._last_sign = np.where(s != 0, s, self._last_sign)

        drive = u_eff != 0.0
        brake = ~drive & self.brake & ~self.disabled
        tau = np.where(drive, tau_s * (u_eff - w_motor / w0), np.where(brake, -tau_s * w_motor / w0, 0.0))
        tau = np.clip(tau, -1.2 * tau_s, 1.2 * tau_s)
        load = np.where(drive, np.abs(tau) / tau_s, 0.0)
        current = i_s * load + P.IDLE_A                                # a braking motor draws nothing from the rail
        i_group = np.bincount(self.groups, weights=current, minlength=self.ngroups)
        self.v_group = P.RAIL_V * np.minimum(1.0, self.buck_limit / np.maximum(i_group, 1e-6))
        self.i_prev, self.i_group_prev = current, i_group
        self.driving = drive

        # heat inside the servo case (motor winding + H-bridge)
        R = self.r0 * rr
        emf = np.clip(np.abs(1.0 - np.sign(tau) * w_motor / w0), 0.0, 2.0)
        p_brake = np.where(brake, R * (i_s * w_motor / w0) ** 2, 0.0)
        self.heat_slow = R * i_s ** 2 * load * emf + p_brake           # on/off pulses: duty x I_on^2 x R
        self.heat_fast = R * (i_s * load) ** 2 + p_brake               # smooth current: I_avg^2 x R
        if self.th:
            heat = self.heat_slow if self.th.get("ripple", "slow") == "slow" else self.heat_fast
            k = dt * self.th.get("speedup", 1.0)
            q_wh = (self.Tw - self.Th) / self.th["R_wh"]
            self.Tw += k * (heat - q_wh) / self.th["C_w"]
            self.Th += k * (q_wh - (self.Th - self.th["T_amb"]) / self.th["R_ha"]) / self.th["C_h"]
        return tau, current, i_group
