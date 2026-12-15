# How to build them

2026-12-10. Proposal for both robots, ahead of the CAD. Servo choice and power: [servos](servos.md). What the originals do: [reel analysis](reel-analysis.md).

Our versions copy what the reel robots **do**, not their parts. Neither creator published CAD (the hexapod's body is a licensed MakerWorld model that can't be redistributed), so both bodies are designed from scratch around datasheet dimensions.

## Shared building blocks

### The joint
Every joint is the same pattern, sized on the DS3218/DS3225 case (40 × 20 × 40.5 mm, tabs 54.5 mm, holes 49.5 mm apart, 25T spline):
- **Driven side:** a 25T aluminium disc horn on the servo spline, bolted to the link with 4 × M3.
- **Idler side:** a bearing coaxial with the servo shaft on the opposite face of the link (695ZZ, 5 × 13 × 4 mm, on an M5 shoulder bolt, or 623ZZ on M3). The bearing takes the bending load, so the servo's output shaft only carries torque. This is the single biggest durability factor in hobby-servo legs.
- **Servo body:** held by its four tabs with M3 screws into heat-set inserts. No screws threaded straight into plastic on load paths.
- Horns go on at the joint's zero pose. The 25T spline gives 14.4° steps; the rest is a software trim.

### Electronics

```
3S LiPo -- switch -- fuse -+-- 6.0 V buck (>=10 A) --+-- servo bus A (half the servos)
                           +-- 6.0 V buck (>=10 A) --+-- servo bus B
                           +-- 5 V 3 A buck --------- ESP32, PCA9685 logic, IMU, display
                           +-- divider ------------- ESP32 ADC (battery voltage)

ESP32-WROOM-32 --I2C--> PCA9685 (x1 quadruped, x2 hexapod) --signal--> servos
               --I2C--> IMU (BNO085, or MPU6050 with a complementary filter)
               --SPI--> GC9A01 round display (hexapod face)
               <-BT---  gamepad (Bluepad32)
               <-WiFi-> laptop (UDP: telemetry, tuning, voice/emote commands, later the RL policy)
```

- **ESP32-WROOM-32, not ESP32-S3**, for gamepad control: Switch Pro and PS4 pads use Bluetooth Classic, which the S3 lacks. Bluepad32 handles the pairing.
- PCA9685 at 100 Hz (finer steps on 270° servos). Servo power goes to the bus directly, never through the PCA9685 board.

### Firmware (ESP32, PlatformIO)
Modules, the same on both robots:
- `servo`: per-joint calibration (centre trim in µs, direction, limits) kept in flash, rate limiting, and staggered power-up.
- `ik`: analytic leg inverse kinematics plus a body pose (translate, roll, pitch, yaw).
- `gait`: swing on a smooth arc; stance at a **constant** body-frame velocity, which the hexapod creator found cut foot slip by about 90 %.
- `imu`: orientation and fall detection.
- `pad`: gamepad mapping, with an e-stop button that sits the robot down and relaxes it.
- `net`: UDP link to the laptop.
- `app`: the state machine (rest → stand → walk → fallen → recover).

Joint targets go through limits and a rate limiter before reaching the PCA9685, whatever produced them: IK, keyframes or a policy.

### Calibration and bring-up
1. Bench-test every servo on the 6 V rail: centre, sweep, direction. Label it with its joint.
2. Fit horns at the zero pose; trim the centre in firmware.
3. Hang the robot on a stand (feet off the ground): check IK reach and joint limits.
4. Stand, shift weight, step in place, walk.
5. The quadruped's get-up last, on a soft mat, at reduced speed first.

### Printing (Bambu A1)
- **Structure** (frames, brackets, legs): PLA+ or PETG, 0.2 mm layers, 4 walls, 25 % gyroid. Legs lie flat so the layers run along their length.
- **Shells:** PLA, 0.28 mm layers, 2-3 walls, 10 % infill.
- **Quadruped feet:** TPU 95A caps.
- **Print order:** assembly order, structure first and shells last, so assembly can start while the shells print.

## Quadruped

**Target:** 12 DOF, about 36 cm long, legs 12 + 13 cm, hip height 18 cm, ≤ 2.0 kg. It walks (crawl and trot) under a gamepad and gets up from its side or back.

### Mechanics (SpotMicro-style layout, our own parts)
- **Body:** front and rear hip cradles, each holding two hip-roll servos with their shafts fore-aft, joined by two side rails. The battery (3S 2200-3000 mAh) sits low in the middle bay, the electronics tray above it, and the IMU at the body's centre.
- **Shoulder:** the bracket on the hip-roll horn (bearing on the cradle) carries the hip-pitch servo, shaft sideways.
- **Upper leg:** on the hip-pitch horn (bearing on the shoulder); carries the knee servo, which drives the lower leg directly at the knee (bearing on the far side). Direct drive is the simplest and the reel does the same.
- **Lower leg:** a curved printed link with a round TPU foot.
- **Shells:** rounded on top and on the sides, with nothing sticking up (switch and ports flush). A round cross-section lets the body roll during a get-up instead of locking on a flat face. A face cap in front, the switch and charge port at the rear.
- **Ranges:** hip pitch about ±135° (legs swing over the body), hip roll about ±60°, knee about 0-150°, all checked for collisions in CAD.

### Software
- Leg IK for the roll-pitch-knee chain. Gaits: crawl (one leg at a time, always stable: event-safe) and trot (diagonal pairs, about 2 Hz, 3-4 cm step height).
- Gamepad: left stick walk, right stick turn and body height, buttons for sit / stand / gait / demo moves.
- **Get-up, scripted (the event version):**
  1. The IMU says which way it lies: left side, right side or back.
  2. From the side: tuck the legs, push out with the ground-side legs, swing the top legs over toward the ground (the body rolls belly-down), fold the legs under, stand. About 2-3 s.
  3. From the back: swing both legs of one side over the body to roll onto that side, then as above.
  4. The keyframes are checked in MuJoCo first, then on hardware at reduced speed.
- **Get-up, learned (stretch, likely after the event):** the reel's approach. Recipe from [Yertle](https://github.com/Jerome-Graves/yertle) (MIT), an RL-trained 12-hobby-servo robot with an ESP32 and a PCA9685:
  - Observations: IMU gravity and gyro plus the last commanded joint targets; there are no encoders.
  - Actions: joint target offsets.
  - Servo model: a rate-limited position actuator with 20-60 ms delay.
  - Randomisation: mass, friction, delay and servo strength.
  - Training: PPO (rsl_rl) in mjlab or Isaac Lab on Kaggle T4 × 2, about 2-5 h for a get-up policy (our estimate).
  - Running it: on the laptop, streaming targets over UDP at 50 Hz, or on the ESP32 itself.
  - First step: identify one servo's real response (step commands, filmed at high frame rate, or with a temporary wire on its potentiometer wiper).

### Build steps
1. CAD → print the structure (~14-16 h), then the shells (~6-8 h).
2. Bench-test the 12 servos, set the bucks to 6.0 V, wire the power bus and electronics tray.
3. Assemble legs with horns at zero; mount on the body; calibrate.
4. Stand, crawl, trot (firmware written while printing).
5. Scripted get-up; event demo moves (sit, stand, wave a paw, a short dance).

## Hexapod ("Rocky")

> **Building first, on a ₹10k budget (2026-12-10):** 18 × MG996R on a compact build, an ESP32-S3 and a phone joystick. What changes is in [hexapod-budget](hexapod-budget.md). The full-size design below stays the upgrade path.

**Target:** 18 DOF, ≤ 2.3 kg, coxa 5 cm, femur ~8-9 cm, curved tibia claws ~15-17 cm, feet ~15 cm from the coxa axis. It walks under a gamepad, has a round face with live eyes, and talks in Rocky's broken English through a laptop.

### Mechanics
- **Body:** two rounded-hexagon plates sandwich the six coxa servos (shafts vertical), with a bearing opposite each coxa horn. The battery goes low between the plates, the electronics deck on top.
- **Legs:** a coxa bracket (horn plus bearing) carrying the femur servo; the femur as two side plates or a U-channel carrying the tibia servo at the far end; the tibia a curved claw. Hard PLA tips first: the creator found grippy feet made the servos fight. TPU caps stay optional once the gait is clean.
- **Shell:** a hexagonal dome with a perforated speaker grille (a small Bluetooth speaker inside), a round bezel at the front for the 1.28" GC9A01 face, an optional camera window under it, and two LED slots.
- **Ranges:** coxa ±45°, femur about -60° to +100° (lifting the front legs high), tibia about 0-140°.

### Electronics
- One ESP32-WROOM-32 runs IK, gait, gamepad and the face: core 1 runs the gait loop at 50-100 Hz, core 0 draws the face. Fallback: a second small ESP32 just for the face if timing suffers.
- Two PCA9685 boards (addresses 0x40 and 0x41), 9 servos each. They were one per side; since 2026-12-15 they are front and rear, as the CAD places them ([electronics](electronics.md)).
- GC9A01 1.28" 240 × 240 on SPI with TFT_eSPI.
- Optional ESP32-S3 camera board that sends a frame to the laptop on request.

### Software on the robot
- IK per leg: coxa angle from atan2; femur and tibia from the law of cosines; plus a body pose.
- Gaits:
  - tripod (three legs down; fast, the reel's gait);
  - ripple and wave (four or five legs down; slower, with lower femur loads, good for long demos).
- Emotes: wave one front leg, raise both front legs ("I know the air ducts very well"), a bounce, look toward a sound (body yaw).
- Face: two rounded-rectangle eyes drawn live (not GIFs), with blinks, glances and moods: idle white, listening cyan, thinking amber, the red "angry" dot. It can also show the battery level.

### Rocky's brain (on the laptop)
1. **Push-to-talk:** a gamepad button (forwarded by the ESP32 over UDP) or a laptop key. Better than always-listening at a noisy event.
2. **Speech to text:** faster-whisper (MIT). Base or small model; GPU if the laptop has one, CPU works for short phrases.
3. **LLM:** a small local model through Ollama, e.g. Gemma 3 4B (also sees images) or Qwen 2.5 3B. The system prompt makes it Rocky: short broken sentences, repeated words for emphasis ("Good good good"), questions that end in "question?", calling people "friend", curious about everything.
4. **Text to speech:** Piper (fast on a CPU) or Kokoro (better voice); XTTS like the reel if there is a GPU and time. Audio plays through the Bluetooth speaker in the shell.
5. **Face and body:** the laptop sends mood and emote commands to the ESP32 (talking eyes, thinking, a wave on "friend").
6. **Vision (stretch):** grab a frame from the robot's camera; the vision model answers "What do you see?" in Rocky style.

Everything runs offline, so event Wi-Fi doesn't matter: the robot and laptop sit on a phone hotspot. Expect 2-3 s from the end of speech to the start of the answer on a laptop GPU, 4-6 s on CPU only.

### Build steps
1. CAD → print the plates, brackets, femurs and claws (~22-25 h), then the shell and face (~8-10 h).
2. Bench-test the 18 servos; wire the two power buses and the deck.
3. Assemble legs at zero; calibrate; stand; tripod gait; gamepad.
4. Face on the ESP32 (can start on day 1 with the bare display).
5. Rocky's brain on the laptop (can start on day 1 with no robot); then join voice, face and emotes.

## Code we can reuse (the repo is public, so licences matter)

| Project | Licence | What we take |
|---|---|---|
| [Yertle](https://github.com/Jerome-Graves/yertle) | MIT | The RL recipe for no-feedback hobby servos (Isaac Lab, rsl_rl, UDP to ESP32), servo modelling choices |
| [Stanford Quadruped (Pupper)](https://github.com/stanfordroboticsclub/StanfordQuadruped) | MIT | Clean trot gait and IK structure to port to C++ |
| [SpotMicro_ESP32](https://github.com/maartenweyn/SpotMicro_ESP32) | Apache-2.0 | ESP32 IK reference for the SpotMicro layout |
| [spotMicro (mike4192)](https://github.com/mike4192/spotMicro) | MIT | Gait and state-machine reference |
| [Bluepad32](https://github.com/ricardoquesada/bluepad32) | Apache-2.0; its BTstack layer is free for non-commercial use only | Gamepad on the ESP32 |
| [TFT_eSPI](https://github.com/Bodmer/TFT_eSPI) | BSD/MIT mix (library) | GC9A01 driver |
| [faster-whisper](https://github.com/SYSTRAN/faster-whisper) | MIT | Speech to text |
| [Piper](https://github.com/rhasspy/piper) | MIT (archived; the active fork is GPL) | Text to speech |
| [hexabot](https://github.com/dtecx/hexabot), [PiHexa18](https://github.com/ViolinLee/PiHexa18) | none | Reading only: no licence means no copying |
| The reel creators' code | not public | Nothing |

## Risks and what we do about them

| Risk | Mitigation |
|---|---|
| The A1 is the bottleneck (~50-60 h of parts) | Print in assembly order; second printer or a print shop for the hexapod shell; fallback frame (below) |
| Fake or weak servos | Bench-test all on arrival; spares; DS3225 where loads are highest |
| Brown-outs and resets when servos stall | Separate logic supply, big capacitors, fuse, staggered power-up |
| Servos overheating at the event | Sit pose when idle, ripple gait for long demos, spare servos and packs |
| Get-up fails on hardware | Scripted keyframes tuned in MuJoCo first; RL stays a stretch goal |
| Voice lag or noise at the event | Push-to-talk, offline models, a lavalier or headset mic if it's loud |
| Hexapod CAD and print time | Fallback: an 18-DOF aluminium frame (e.g. Kitsguru's, sold without servos) with our printed shell, face and claws; or the reel's base, MakerWorld [1973965](https://makerworld.com/en/models/1973965-hexapod-spider-robot-with-servo-arduino), printed for personal use only (its licence bars sharing derivatives, so it can't go in this repo) |

Related: [servos](servos.md) · [plan](plan.md) · [reel analysis](reel-analysis.md) · [README](../README.md)
