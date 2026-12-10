# Reel analysis: the two reference robots

Analysed 2026-12-10. Both reels were downloaded at full quality (1080 × 1920) and gone through frame by frame. Frames were pulled at 6 fps (reel 1) and 1 fps (reel 2) for the overview, 15 fps through the self-righting move, 10 fps through the hexapod's walk, and single full-resolution frames for labels. The frames stay out of this public repo (they are the creators' footage). Sizes are measured against the DS3218's 40 mm aluminium mid-shell, M3 screw heads (5.7 mm) and the 1.28" round display, so treat them as ±15 %. The creators' other posts and write-ups were read too (links below).

## Robot 1: self-righting quadruped

**Source:** [instagram.com/reel/DgaCb0jtQCn](https://www.instagram.com/reel/DgaCb0jtQCn/) by `mint_fee203`, posted 2026-12-01. Caption: *"Recovery using RL on non-feedback servo Quadruped Robot"*. 9.5 s, 60 fps, 571 frames.

### What it is
- A Spot-style 12-DOF quadruped: per leg a **hip roll** servo inside the body corner, a **hip pitch** servo on the roll bracket, and a **knee** servo inside the upper leg driving the lower leg directly. 12 servos in all.
- **Servos:** all 12 are the same standard-size servo (40 × 20 × 40.5 mm case) with a magenta label reading **"20 KG · DSSERVO · DIGITAL SERVO"**, i.e. the **DSServo DS3218** 20 kg·cm digital metal-gear servo. Plain PWM: no position feedback reaches the controller, which is the "non-feedback" in the caption.
- **Body:** yellow PLA shells with rounded ends, about **36-39 cm long and 11-13 cm wide** (about 26 cm across the legs). Holes on top, a red slide switch and an orange ring at the rear. Black lower legs with round feet. Not a known open design: the layout is SpotMicro-like (hip roll servos along the body axis in front and rear cradles, battery in the middle bay), but the parts match neither KDY0523's SpotMicro nor the Nova SM3, and nothing is published to download.
- **Legs:** upper leg about 12 cm, lower leg about 13 cm. Standing hip height about 18 cm.
- **Mass (estimate):** 1.6-2.4 kg (12 × 60 g servos, PLA, a pack in the central bay, controller, IMU). For scale, Yertle, an open 12-hobby-servo robot with a 5000 mAh pack, weighs 1.8 kg.
- **Controller:** a learned (RL) policy with an "auto recovery" mode, trained in Isaac Sim/Isaac Lab (the creator's hashtags) and checked against a desktop sim twin (reel of 2026-12-04). With no joint feedback the policy works from the IMU and its own previous joint commands. Neither code, model nor training details are published.
- **The creator's other reels:** [2026-11-25](https://www.instagram.com/reel/DgLB_fGyL1r/) (top cover off: battery in the middle bay, a controller board with jumper wires), [2026-12-04](https://www.instagram.com/reel/DghVHkxtY7e/) (real robot beside its sim twin; the terminal shows drive commands, "auto recovery on/off" and an IMU-mount calibration), [2026-12-09](https://www.instagram.com/reel/DgvHR0Xy4NO/) (restyled shells).

### Timeline
| t (s) | What happens |
|---|---|
| 0.00-0.80 | Standing still in a nominal stance on a tiled floor. |
| 0.80-1.80 | A hand grabs the front. Close-ups (1.17-1.67) show the hip roll servos in the front corners, the DS3218 labels, servo horns with M3 screws, and the wiring loops. |
| 1.83-2.47 | Thrown on its back and side. The legs keep moving in the air. |
| 2.47-2.73 | **First recovery:** rolls off its back onto its belly and folds its legs into a lying pose, about 0.9 s after the throw. |
| 2.73-4.83 | Top-down view, lying belly-down with all legs folded (the size measurements come from these frames). |
| 5.00-6.20 | Picked up, turned over and dropped on its side next to a fan stand. |
| 6.33-6.73 | Lying on its side. The upper legs swing up and back; a ground-side leg reaches out to push. |
| 6.73-7.47 | The body rolls toward belly-down. Front legs sweep and the rear legs splay out as outriggers. |
| 7.53-7.80 | Past 45°: belly-down, legs pulled in under the body. |
| 7.80-8.33 | **Second recovery:** stands up into the nominal stance, about 2 s after landing on its side. |
| 8.33-9.52 | Standing, small posture corrections. |

### What it takes to copy
- 12 servos of at least 20 kg·cm. A 2 kg trot loads the knees to about 15 kg·cm with dynamics ([sizing](servos.md)). An MG996R (about 10 kg·cm real) is too weak.
- The recovery move is fast and swings whole legs over the body, so the hip pitch needs a wide range (the 270° servo version helps) and the servos need power for bursts with many joints moving at once.
- The RL part is the hard part: a simulation model of this robot plus a servo model, then a get-up policy trained on a GPU. [Yertle](https://github.com/Jerome-Graves/yertle) shows the recipe on hobby servos (Isaac Lab + rsl_rl PPO, IMU plus commanded joints as the observation, joint targets streamed to an ESP32). A scripted (keyframed) roll-over and stand-up is the realistic fallback.

## Robot 2: talking hexapod ("Rocky")

**Source:** [instagram.com/reel/Dfhx7ztN-jJ](https://www.instagram.com/reel/Dfhx7ztN-jJ/) by `_deadpohl_`, posted 2026-11-09. 95.4 s, 60 fps, 5,720 frames. A day-by-day build log from Day 1 to Day 97, then a talking demo. The personality is inspired by Rocky from *Project Hail Mary*.

### What the creator says it contains (caption)
- Raspberry Pi 3B+, an ESP32, 2 × PCA9685, **18 servos: 6 × DFRobot SER0066 and 12 × DS3218MG**.
- Speech-to-text (Whisper), a vision-language model (Gemma) and text-to-speech (XTTS), all on the creator's PC GPU (RTX 3060 12 GB), not on the robot.
- The early slipping was "weak servos and coding errors". Rubber feet made the servos fight and shake "until the joints break or servos burn".

### What the creator's write-up adds
[DFRobot makelog](https://community.dfrobot.com/makelog-318903.html) (also on [Hackster](https://www.hackster.io/Deadpohl/building-an-18-dof-hexapod-a-20-year-dream-finally-walking-8b8d9c)), 2026-09-04:
- **Joint map:** the 6 **femurs** ("which carry the most load during walking") use the SER0066; the 12 coxa and tibia joints use the DS3218MG. The DS3218MGs "solved the deadband and vibration issues" of the MG996Rs, which had "burned out a couple of units".
- **SER0066** is DFRobot's 25 kg, 360°, IP54 servo with a 12-bit magnetic encoder, a rebadged **Feetech FT6325M**: 20.5 kg·cm at 6 V, 25 kg·cm only at 7.4 V. On his 6 V rail its gain over the DS3218 is precision, not torque.
- **Architecture:** the Pi 3B+ (on its own power bank) runs gait generation, vision, Wi-Fi and the Bluetooth gamepad, and talks over serial to the ESP32, which drives the two PCA9685s. Gaits are checked in PyBullet first. No ROS.
- **Power:** one 12 A buck at 6 V feeds all 18 servos. Worst-case stall is about 40 A.
- **Lessons:** a cosine velocity profile in the stance phase made the feet slip; a constant linear velocity cut slippage by about 90 %. An earlier servo board caught fire when a firmware bug moved all 18 servos sharply at once: limit simultaneous large moves in software.
- **Body:** adapted from MakerWorld model [1973965](https://makerworld.com/en/models/1973965-hexapod-spider-robot-with-servo-arduino) ("Hexapod Spider Robot with Servo & Arduino", Emre Kalem): 8 plates, about 29.5 h of printing and 1,155 g of PLA, designed around 18 × MG996R, an Arduino Mega, an XL4016 and a 3S 2200 mAh pack. Its licence bars sharing derivatives, which is why his version isn't shared.
- **Code:** not public yet ("Rocky's code available soon!" on [github.com/deadpohl](https://github.com/deadpohl)). The eyes on the GC9A01 are generated procedurally (blinks, pupils, emotions).

### What the frames add
- **6 legs × 3 DOF** (coxa yaw, femur pitch, tibia pitch). Long, curved, claw-like printed tibias.
- **The servos changed during the build.** Days 2-24 use **MG996R** servos (the labels are readable). From Day 68 the close-ups show servos labelled **FT6325M** with the Feetech logo, and DS3218 servos with red labels. So the MG996R build failed and was re-done with 20-25 kg servos.
- **Power:** a "HOBBY HUB" 3000 mAh LiPo on XT60 (probably 3S), into an XL4016-style buck converter (dual heatsinks, voltmeter display) set to **5.98 V**.
- **Electronics deck (Day 24):** ESP32-WROOM-32 dev board, Raspberry Pi 3B+, PCA9685 boards, a round GC9A01-type display.
- **Face:** a round colour LCD about 32 mm across (a 1.28" 240 × 240 GC9A01 fits) showing eyes, a red "angry" dot, a Windows blue screen and the XP hills as jokes. A small camera module and two LEDs sit below it.
- **Shell:** a hexagonal printed top with a perforated speaker grille, about 15-18 cm across. Walking height about 12-15 cm, leg span about 45-55 cm.
- **Mass (estimate):** 2.2-3.2 kg.
- **Gait:** an alternating tripod (three legs down, three swinging), about 0.7 s per cycle, slow (about 5-10 cm/s).
- **Control:** a Switch-Pro-style gamepad (Day 49 onward).
- **Tricks:** raises its two front legs high (t = 88 s), waves one leg, turns toward people and the cat and answers in short broken sentences ("Friend! I here. Good good good.").

### Timeline
| t (s) | Day | What happens |
|---|---|---|
| 0-1 | 1-2 | Prints come off the printer; bench test of one MG996R on the buck converter at 5.98 V, LiPo with XT60. |
| 2-3 | 4-8 | Electronics on a breadboard (Pi 3B+, ESP32, PCA9685); first leg (coxa-femur-tibia) moving. |
| 4-7 | 14-16 | Six coxa servos (MG996R) on a perforated hexagonal base plate; legs attached; first stand. |
| 8-13 | 24-36 | Electronics deck on top; standing and stepping tests. |
| 14-21 | 45-52 | Walking under gamepad control; the cat inspects it. |
| 22-23 | 61 | New, straighter claw legs. |
| 24-26 | 66 | First shell parts. |
| 27-34 | 68 | Finished shell with the round face, camera, FT6325M and DS3218 servos visible. |
| 35-59 | 97 | "Adding AI": it talks, looks at the cat ("Furry creature!", "It biological machine for sleeping"). |
| 60-72 | 97 | Jokes on the face screen (red eye, "ELIMINATE ALL HUMANS", blue screen, XP wallpaper); walks toward the camera. |
| 73-94 | 97 | "Are you a tick from Arc Raiders? / a flathead from Cyberpunk?": answers, lifts both front legs ("I know the air ducts very well"). |

### What it takes to copy
- 18 servos. In a tripod gait the lone middle leg on one side carries half the robot, so its femur sees about 14-17 kg·cm at 2.2-2.6 kg ([sizing](servos.md)). That is why the MG996R version failed. The femurs need the 25 kg·cm class and a light robot; coxa and tibia are fine on 20 kg·cm.
- 6 V power for 18 servos: 20 A or more of buck converters, on a heavy power bus (not through the PCA9685 board's traces).
- Most of the "Rocky" effect is software on a laptop: speech-to-text, a small LLM with a Rocky-style prompt, text-to-speech, plus the round eye screen.

Related: [servos](servos.md) · [build](build.md) · [plan](plan.md) · [README](../README.md)
