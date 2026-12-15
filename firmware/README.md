# Firmware

| Path | What |
|---|---|
| [`rocky/`](rocky/) | Rocky's firmware: the whole robot, for the ESP32-S3 (Arduino IDE, esp32 core 4.0.0, no libraries) |
| [`rocky_udp.py`](rocky_udp.py) | The Wi-Fi console for a laptop: the same commands as the Serial Monitor |
| [`bench/`](bench/) | The first bench sketch: one PCA9685 and one servo, for bench tests 1, 2, 3 and 6 |

- Wiring: [docs/electronics.md](../docs/electronics.md).
- Flashing, calibration and first steps: [docs/calibration.md](../docs/calibration.md).

## Rocky's firmware
Everything that can change on the bench is set from the console and kept in flash: servo calibration and trims, board clocks, frame rate, receiver reversing and centres, and the battery reading. Everything fixed lives in `config.h`: pins, geometry, joint limits, gaits and safety limits.

| File | What |
|---|---|
| `config.h` | Pins, servo channels, the CAD's geometry, joint limits, gaits, safety limits, Wi-Fi |
| `kin` | Leg kinematics and the pose checks (limits, neighbouring legs) |
| `calib` | Joint angle ↔ pulse per servo: two bench points and a trim |
| `gait` | Wave, ripple and tripod walking, open loop |
| `motion` | Sitting, standing up, walking, emotes, moods, show mode, locks |
| `servos` | Both PCA9685s: a small driver of its own, clock calibration, raw bench pulses |
| `rc` | The FS-R6B's six channels, read with pin interrupts |
| `sensors` | DS18B20s on one 1-Wire line and the battery, read on core 0 |
| `net` | Wi-Fi (its own network or a hotspot) and the UDP console |
| `console.cpp` | Every command, from the Serial Monitor or the laptop |
| `rocky.ino` | The receiver's controls, the locks, the LED and the frame loop |

`kin`, `calib`, `gait` and `motion` are plain C++, and build on a PC too.

### Tests
`rocky/test/run_tests.sh` builds and runs two programs on a PC (g++):
- **`rocky_tests`** drives the walking logic through every gait, emote and stick combination. It checks:
  - three or more feet always on the ground;
  - stability margins;
  - neighbouring legs never meeting;
  - feet not slipping;
  - joint limits and speeds;
  - the time to stop.
- **`rocky_sim`** runs the whole firmware against two simulated PCA9685s, a receiver, sensors, flash and the Wi-Fi console:
  - boot with a stale pulse;
  - the calibration commands;
  - arming, standing, walking and show mode on the receiver;
  - a lost transmitter;
  - a board dropping out;
  - the heat, battery and budget locks;
  - the calibration surviving a reboot.

Last run (2026-12-15): 2884 and 82 checks, none failed. The firmware also compiles for the ESP32-S3 on esp32 core 4.0.0 with no warnings: 82 % of the default app partition with the UART port setting, 81 % with USB CDC.
