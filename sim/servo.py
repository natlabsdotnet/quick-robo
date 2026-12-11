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
"""
import numpy as np

import params as P


class ServoBank:
    def __init__(self, models, qualities, groups, seed=0):
        """models: servo model name per joint; qualities: quality dict per joint; groups: buck index per joint."""
        n = len(models)
        self.n = n
        rng = np.random.default_rng(seed)
        self.rng = rng
        spec = [P.SERVOS[m] for m in models]
        qf = np.array([q["torque_factor"] for q in qualities])
        self.v_pts = np.array([s["v"] for s in spec])                                       # (n, 2) V
        self.tau_pts = np.array([[t * P.KGCM for t in s["torque"]] for s in spec]) * qf[:, None]   # N*m
        self.w_pts = np.array([[np.radians(60.0) / x for x in s["sec60"]] for s in spec])     # rad/s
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

    def _interp(self, pts, v):
        v0, v1 = self.v_pts[:, 0], self.v_pts[:, 1]
        return pts[:, 0] + (pts[:, 1] - pts[:, 0]) * (v - v0) / (v1 - v0)

    def stall_torque(self, v=P.RAIL_V):
        return self._interp(self.tau_pts, np.full(self.n, v))

    def angle_to_pulse(self, angle):
        """Commanded output angle (rad, 0 = horn centred) -> PCA9685 pulse, quantised to ticks."""
        us = self.center_us + angle / self.rad_per_us
        return np.round(us / P.PCA_TICK_US) * P.PCA_TICK_US

    def receive(self, pulse_us):
        """A new frame reaches the servos: the pulse width becomes the target angle."""
        self.target = (pulse_us - self.center_us) * self.rad_per_us

    def step(self, t, q_out, w_motor, w_out):
        """One physics step. q_out: output angle (pot side); w_motor: motor-side speed; w_out: output speed.
        Returns motor torque (N*m) and current (A) per joint."""
        v = self.v_group[self.groups]
        tau_s = self._interp(self.tau_pts, v)
        w0 = self._interp(self.w_pts, v)
        i_s = self._interp(self.i_pts, v)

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
        s = np.sign(u_eff)
        flipped = (s != 0) & (self._last_sign != 0) & (s != self._last_sign)
        self.reversals += flipped
        self._last_sign = np.where(s != 0, s, self._last_sign)

        tau = np.where(u_eff != 0.0, tau_s * (u_eff - w_motor / w0), 0.0)
        tau = np.clip(tau, -1.2 * tau_s, 1.2 * tau_s)
        current = i_s * np.abs(tau) / tau_s + P.IDLE_A
        i_group = np.bincount(self.groups, weights=current, minlength=self.ngroups)
        self.v_group = P.RAIL_V * np.minimum(1.0, P.BUCK_LIMIT_A / np.maximum(i_group, 1e-6))
        return tau, current, i_group
