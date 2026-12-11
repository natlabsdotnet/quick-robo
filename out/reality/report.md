# Reality check: will the ₹10k study hold in real life?

Made by `sim/reality.py` (2026-12-11). Model changes and sources: [docs/reality-check.md](../../docs/reality-check.md).

Walks are measured over whole gait cycles after the stride ramp. *Rock*: body roll and pitch RMS (the visible wobble, gait motion included). *Tremor*: body roll and pitch RMS between 3 and 20 Hz (visible twitching). *Shake*: gyro RMS 8-80 Hz, the first study's measure. *Hum*: gyro RMS 35-120 Hz, the buzz of analog servos pulsing at the frame rate, which you hear and feel rather than see. *Load*: torque averaged over one 20 ms frame, as a share of stall at 6 V, 95th percentile, worst joint. *Heat*: the hottest servo's mean heat, motor driven in on/off pulses.

## 1. The first study's model against the realistic model

| Run | Model | Speed cm/s (sim / cmd) | Rock | Tremor 3-20 Hz | Shake 8-80 Hz °/s | Hum 35-120 Hz °/s | Worst load p95 | Hottest servo | Current | Rail min |
|---|---|---|---|---|---|---|---|---|---|---|
| Hexapod tripod 1.2 Hz | first study | 11.4 / 12.0 | 0.15° | 0.091° | 9.1 | 3.7 | femur 0.52 | femur 4.1 W | 7.2 A | 6.00 V |
| Hexapod tripod 1.2 Hz | **realistic** | 10.6 / 12.0 | 0.69° | 0.610° | 32.1 | 17.4 | femur 0.76 | femur 5.3 W | 10.0 A | 4.00 V |
| Hexapod tripod 1.6 Hz | first study | 15.0 / 16.0 | 0.16° | 0.124° | 9.7 | 5.1 | femur 0.62 | femur 4.6 W | 8.4 A | 6.00 V |
| Hexapod tripod 1.6 Hz | **realistic** | 13.9 / 16.0 | 0.95° | 0.988° | 46.5 | 22.6 | femur 0.84 | femur 4.8 W | 11.0 A | 3.58 V |
| Hexapod ripple 1.0 Hz | first study | 7.3 / 7.5 | 0.18° | 0.150° | 8.7 | 3.4 | femur 0.48 | femur 3.4 W | 6.7 A | 6.00 V |
| Hexapod ripple 1.0 Hz | **realistic** | 6.6 / 7.5 | 1.03° | 1.014° | 42.8 | 19.4 | femur 0.78 | femur 4.9 W | 9.8 A | 4.11 V |
| Quadruped trot 1.5 Hz | first study | 11.3 / 11.5 | 0.84° | 0.602° | 21.0 | 6.4 | pitch 0.63 | pitch 3.9 W | 5.5 A | 6.00 V |
| Quadruped trot 1.5 Hz | **realistic** | -2.2 / 11.5 | 3.56° | 1.729° | 54.3 | 24.1 | pitch 0.90 | pitch 4.8 W | 8.0 A | 5.14 V |
| Quadruped trot 2.0 Hz | first study | 19.3 / 18.5 | 0.66° | 0.684° | 23.5 | 8.5 | pitch 0.71 | pitch 4.1 W | 6.0 A | 6.00 V |
| Quadruped trot 2.0 Hz | **realistic** | 3.0 / 18.5 | 3.03° | 2.085° | 70.9 | 26.7 | pitch 0.93 | pitch 5.2 W | 8.7 A | 4.86 V |

| Standing | Model | Tremor 3-20 Hz | Hum °/s | Worst joint wobble, drive reversals | Hottest servo | Current | Body height |
|---|---|---|---|---|---|---|---|
| Hexapod standing | first study | 0.039° | 2.9 | coxa 0.75°, 11/s | femur 2.5 W | 4.6 A | 107 mm |
| Hexapod standing | **realistic** | 0.328° | 14.6 | tibia 3.46°, 13/s | femur 6.9 W | 7.3 A | 105 mm |
| Hexapod standing, coxa servos off | first study | 0.023° | 0.7 | coxa 0.46°, 0/s | femur 2.4 W | 3.3 A | 107 mm |
| Hexapod standing, coxa servos off | **realistic** | 0.364° | 11.3 | tibia 3.06°, 13/s | femur 6.7 W | 5.3 A | 106 mm |
| Quadruped standing | first study | 0.007° | 0.2 | pitch 0.03°, 1/s | knee 2.0 W | 2.4 A | 161 mm |
| Quadruped standing | **realistic** | 0.605° | 15.3 | pitch 3.26°, 10/s | pitch 4.8 W | 4.7 A | 159 mm |

### Which real-world factor breaks the quadruped's trot?

The first study's model with one realistic factor added at a time (speed, rock, tremor).

| Added to the first study's model | Quad trot 1.5 Hz | Quad trot 2.0 Hz | Hex tripod 1.2 Hz | Hex tripod 1.6 Hz |
|---|---|---|---|---|
| nothing (the first study) | 11.3 cm/s, 0.84°, 0.602° | 19.3 cm/s, 0.66°, 0.684° | 11.4 cm/s, 0.15°, 0.091° | 15.0 cm/s, 0.16°, 0.124° |
| analog drive (one pulse per frame), datasheet speed | 7.9 cm/s, 1.94°, 1.244° | 1.8 cm/s, 3.49°, 2.580° | 11.9 cm/s, 0.74°, 0.837° | 16.1 cm/s, 1.01°, 1.250° |
| slower servo (0.17 s/60 deg), digital | 11.1 cm/s, 0.91°, 0.652° | 18.5 cm/s, 0.59°, 0.508° | 11.3 cm/s, 0.15°, 0.072° | 15.0 cm/s, 0.15°, 0.112° |
| the realistic MG996R (analog, slower, 86 % torque) | 9.0 cm/s, 1.71°, 1.256° | 11.7 cm/s, 3.55°, 2.644° | 11.9 cm/s, 0.47°, 0.565° | 15.8 cm/s, 0.87°, 1.175° |
| build 20 % heavier | 11.6 cm/s, 0.70°, 0.484° | 19.5 cm/s, 0.62°, 0.663° | 11.2 cm/s, 0.17°, 0.082° | 15.2 cm/s, 0.20°, 0.164° |
| printed parts flex (30 N*m/rad) | 9.1 cm/s, 0.81°, 0.568° | 12.4 cm/s, 1.19°, 1.213° | 11.0 cm/s, 0.19°, 0.101° | 15.1 cm/s, 0.22°, 0.187° |
| calibration error (1 deg, 5 %) | 9.4 cm/s, 2.32°, 0.787° | 8.0 cm/s, 2.91°, 1.345° | 10.6 cm/s, 0.60°, 0.245° | 12.5 cm/s, 0.58°, 0.231° |
| XL4016 at 9 A and the wiring | 11.6 cm/s, 0.72°, 0.556° | 19.0 cm/s, 0.54°, 0.564° | 11.4 cm/s, 0.15°, 0.087° | 15.1 cm/s, 0.16°, 0.126° |
| gear friction while coasting | 11.3 cm/s, 0.85°, 0.623° | 19.3 cm/s, 0.64°, 0.649° | 11.4 cm/s, 0.15°, 0.083° | 15.0 cm/s, 0.16°, 0.132° |
| all of them (the realistic model) | -2.2 cm/s, 3.56°, 1.729° | 3.0 cm/s, 3.03°, 2.085° | 10.6 cm/s, 0.69°, 0.610° | 13.9 cm/s, 0.95°, 0.988° |

## 2. One factor at a time, around the realistic model

Each row changes one thing. Hexapod tripod 1.6 Hz against quadruped trot 2.0 Hz (the two "decent speed" walks), and the slower pair, tripod 1.2 Hz against trot 1.5 Hz. *Hex smoother?* = less rock and less tremor (or the quadruped fell).

| Factor | Hex 1.6 Hz: speed, rock, tremor | Quad 2.0 Hz: speed, rock, tremor | Hex 1.2 Hz: speed, rock, tremor | Quad 1.5 Hz: speed, rock, tremor | Hex smoother? |
|---|---|---|---|---|---|
| realistic model | 13.9 cm/s, 0.95°, 0.988° | 3.0 cm/s, 3.03°, 2.085° | 10.6 cm/s, 0.69°, 0.610° | -2.2 cm/s, 3.56°, 1.729° | yes / yes |
| MG996R as a digital servo (the first study's 'typical') | 12.5 cm/s, 0.74°, 0.336° | 4.8 cm/s, 2.26°, 1.240° | 10.2 cm/s, 0.61°, 0.198° | 3.9 cm/s, 3.03°, 1.266° | yes / yes |
| analog MG996R with a softer pulse stretcher | 13.4 cm/s, 0.67°, 0.697° | 2.2 cm/s, 2.67°, 2.195° | 10.2 cm/s, 0.67°, 0.435° | -2.1 cm/s, 3.44°, 1.576° | yes / yes |
| PCA9685 at 100 Hz (analog servos pulse twice as often) | 13.9 cm/s, 0.84°, 0.666° | 1.2 cm/s, 2.29°, 1.682° | 11.3 cm/s, 0.64°, 0.360° | 0.2 cm/s, 3.66°, 1.706° | yes / yes |
| mass as designed (no +20 %) | 12.2 cm/s, 1.03°, 1.015° | 3.6 cm/s, 2.68°, 1.937° | 10.7 cm/s, 0.67°, 0.587° | -2.9 cm/s, 3.69°, 1.825° | yes / yes |
| mass +30 % | 13.3 cm/s, 1.01°, 1.080° | -1.1 cm/s, 3.08°, 2.242° | 10.9 cm/s, 0.66°, 0.585° | -1.2 cm/s, 3.59°, 1.814° | yes / yes |
| rigid printed parts | 14.8 cm/s, 0.89°, 0.938° | -1.9 cm/s, 3.85°, 2.218° | 11.3 cm/s, 0.78°, 0.615° | -0.6 cm/s, 3.57°, 1.489° | yes / yes |
| floppy printed parts (15 N*m/rad) | 13.1 cm/s, 1.10°, 1.134° | 2.2 cm/s, 3.16°, 2.404° | 10.7 cm/s, 0.76°, 0.690° | -4.1 cm/s, 3.20°, 1.691° | yes / yes |
| stiff printed parts (100 N*m/rad) | 14.3 cm/s, 0.92°, 1.012° | 1.3 cm/s, 3.38°, 2.225° | 11.1 cm/s, 0.65°, 0.555° | -0.7 cm/s, 3.23°, 1.614° | yes / yes |
| perfect calibration | 16.8 cm/s, 0.69°, 0.842° | 3.0 cm/s, 3.92°, 3.038° | 12.4 cm/s, 0.56°, 0.612° | 3.8 cm/s, 2.09°, 1.444° | yes / yes |
| two-point calibration of every servo | 16.3 cm/s, 0.70°, 0.833° | -4.6 cm/s, 3.63°, 2.674° | 12.4 cm/s, 0.50°, 0.562° | 1.5 cm/s, 2.07°, 1.404° | yes / yes |
| PCA9685 clocks not calibrated (+6 % / -4 %) | 7.0 cm/s, 1.28°, 1.175° | -1.6 cm/s, 3.54°, 2.365° | 9.4 cm/s, 0.98°, 0.637° | -1.6 cm/s, 3.90°, 1.776° | yes / yes |
| ideal power (12 A bucks, no wiring), as in the first study | 13.7 cm/s, 1.06°, 1.120° | 5.0 cm/s, 2.85°, 1.964° | 11.0 cm/s, 0.72°, 0.646° | -3.6 cm/s, 3.25°, 1.656° | yes / yes |
| servo power through the PCA9685 boards | 15.3 cm/s, 0.96°, 1.012° | -5.2 cm/s, 2.57°, 2.089° | 10.6 cm/s, 0.69°, 0.644° | -3.7 cm/s, 3.70°, 1.746° | yes / yes |
| 20 A buck modules | 13.8 cm/s, 0.98°, 1.004° | -0.7 cm/s, 3.04°, 2.284° | 10.8 cm/s, 0.69°, 0.617° | -3.8 cm/s, 3.75°, 1.704° | yes / yes |
| servo brakes its motor inside the dead band | 12.9 cm/s, 0.69°, 0.572° | 2.6 cm/s, 2.23°, 1.605° | 10.7 cm/s, 0.59°, 0.282° | -2.5 cm/s, 3.81°, 1.600° | yes / yes |
| no extra gear friction when coasting | 14.6 cm/s, 1.06°, 1.165° | 3.8 cm/s, 3.58°, 2.318° | 11.4 cm/s, 0.70°, 0.617° | -2.6 cm/s, 3.42°, 1.653° | yes / yes |
| more gear friction when coasting (0.4) | 14.1 cm/s, 1.01°, 1.053° | -2.0 cm/s, 2.16°, 1.845° | 11.3 cm/s, 0.65°, 0.572° | -3.1 cm/s, 3.77°, 1.823° | yes / yes |
| rotor inertia x0.5 | 12.7 cm/s, 0.78°, 0.892° | -0.8 cm/s, 2.39°, 1.737° | 10.2 cm/s, 0.75°, 0.636° | 0.4 cm/s, 3.61°, 1.502° | yes / yes |
| rotor inertia x2 | 13.8 cm/s, 1.06°, 1.311° | 2.4 cm/s, 3.15°, 2.093° | 11.1 cm/s, 0.83°, 0.861° | -1.6 cm/s, 4.65°, 1.769° | yes / yes |
| slippery floor (hexapod PLA tips 0.3, quadruped TPU 0.5) | 15.2 cm/s, 0.97°, 0.972° | 2.3 cm/s, 2.94°, 2.291° | 11.3 cm/s, 0.67°, 0.638° | 1.0 cm/s, 3.25°, 1.557° | yes / yes |
| rubber tips on the hexapod (0.9, like the quadruped's TPU) | 12.0 cm/s, 0.98°, 0.993° | – | 10.9 cm/s, 0.72°, 0.586° | – | – / – |
| uneven floor (1.5 mm RMS bumps) | 12.4 cm/s, 1.12°, 1.051° | -0.4 cm/s, 2.28°, 1.988° | 10.6 cm/s, 0.74°, 0.589° | -4.0 cm/s, 4.00°, 1.771° | yes / yes |
| rough floor (3 mm RMS bumps) | 12.6 cm/s, 1.33°, 0.979° | -0.7 cm/s, 2.45°, 2.066° | 10.2 cm/s, 1.05°, 0.636° | -2.4 cm/s, 3.42°, 1.701° | yes / yes |
| two 8 mm cables and an 8 mm mat edge | 13.9 cm/s, 0.94°, 0.980° | 3.0 cm/s, 3.03°, 2.085° | 10.6 cm/s, 0.70°, 0.624° | -2.2 cm/s, 3.56°, 1.729° | yes / yes |
| centre of mass 1.5 cm forward | 13.8 cm/s, 1.04°, 1.084° | 8.2 cm/s, 2.12°, 1.854° | 11.4 cm/s, 0.70°, 0.607° | -2.5 cm/s, 3.15°, 1.731° | yes / yes |
| timestep 0.25 ms | 14.4 cm/s, 0.99°, 1.064° | 1.5 cm/s, 2.85°, 2.036° | 10.9 cm/s, 0.66°, 0.606° | -1.5 cm/s, 3.43°, 1.763° | yes / yes |
| stiffer foot contact | 14.8 cm/s, 0.96°, 0.980° | -1.1 cm/s, 2.84°, 2.264° | 10.8 cm/s, 0.74°, 0.655° | -4.6 cm/s, 3.95°, 1.828° | yes / yes |
| softer foot contact | 10.6 cm/s, 1.02°, 1.119° | 2.7 cm/s, 3.52°, 2.391° | 11.2 cm/s, 0.72°, 0.644° | -0.8 cm/s, 3.41°, 1.826° | yes / yes |
| gear teeth ring instead of stopping dead | 13.6 cm/s, 0.92°, 0.889° | 0.5 cm/s, 2.52°, 2.015° | 11.0 cm/s, 0.67°, 0.542° | -1.7 cm/s, 3.32°, 1.594° | yes / yes |
| 20 kg servos (DS3218MG) on the hexapod femurs | 12.2 cm/s, 0.72°, 0.354° | – | 11.0 cm/s, 0.64°, 0.307° | – | – / – |
| a mixed batch #1 | 14.5 cm/s, 1.12°, 1.050° | -1.3 cm/s, 3.09°, 2.011° | 11.3 cm/s, 0.68°, 0.559° | -3.2 cm/s, 3.66°, 1.606° | yes / yes |
| a mixed batch #2 | 12.1 cm/s, 0.91°, 1.016° | 1.1 cm/s, 3.48°, 2.270° | 11.4 cm/s, 0.62°, 0.571° | -0.5 cm/s, 3.56°, 1.620° | yes / yes |
| a mixed batch #3 | 15.1 cm/s, 1.03°, 1.130° | 4.2 cm/s, 3.19°, 2.115° | 10.7 cm/s, 0.83°, 0.511° | 2.0 cm/s, 3.53°, 1.566° | yes / yes |
| seed 2 | 17.1 cm/s, 0.83°, 1.005° | -0.2 cm/s, 3.44°, 1.918° | 11.3 cm/s, 0.67°, 0.632° | 4.4 cm/s, 1.94°, 1.321° | yes / yes |
| seed 3 | 15.8 cm/s, 0.83°, 1.010° | 1.5 cm/s, 5.82°, 2.151° | 11.7 cm/s, 0.48°, 0.554° | -1.9 cm/s, 5.55°, 1.983° | yes / yes |
| seed 4 | 14.8 cm/s, 0.75°, 0.997° | -2.9 cm/s, 3.47°, 2.450° | 10.3 cm/s, 0.48°, 0.533° | 1.6 cm/s, 2.26°, 1.471° | yes / yes |
| seed 5 | 15.3 cm/s, 0.84°, 1.018° | -3.0 cm/s, 4.26°, 2.184° | 10.5 cm/s, 0.63°, 0.559° | 1.2 cm/s, 2.88°, 1.399° | yes / yes |

**The hexapod is smoother (less shake and less rock) in 72 of 72 comparisons.**

### Standing still, one factor at a time

| Factor | Hexapod: tremor, hum, worst joint wobble and reversals, hottest servo | Quadruped: same |
|---|---|---|
| realistic model | tremor 0.328°, hum 15 °/s, tibia 3.46° 13/s, femur 6.9 W | tremor 0.605°, hum 15 °/s, pitch 3.26° 10/s, pitch 4.8 W |
| MG996R as a digital servo (the first study's 'typical') | tremor 0.064°, hum 5 °/s, coxa 0.83° 12/s, femur 7.2 W | tremor 0.018°, hum 1 °/s, pitch 0.10° 5/s, knee 4.6 W |
| analog MG996R with a softer pulse stretcher | tremor 0.164°, hum 10 °/s, coxa 0.58° 10/s, femur 6.8 W | tremor 0.133°, hum 6 °/s, roll 0.39° 2/s, knee 4.5 W |
| PCA9685 at 100 Hz (analog servos pulse twice as often) | tremor 0.249°, hum 11 °/s, tibia 2.11° 14/s, femur 7.5 W | tremor 0.162°, hum 4 °/s, roll 0.29° 6/s, knee 4.5 W |
| mass as designed (no +20 %) | tremor 0.339°, hum 17 °/s, tibia 3.79° 13/s, femur 5.6 W | tremor 0.472°, hum 14 °/s, pitch 4.15° 9/s, pitch 5.9 W |
| mass +30 % | tremor 0.348°, hum 14 °/s, tibia 3.14° 12/s, femur 7.1 W | tremor 0.610°, hum 14 °/s, pitch 1.98° 9/s, knee 5.1 W |
| rigid printed parts | tremor 0.258°, hum 9 °/s, tibia 4.10° 11/s, femur 7.2 W | tremor 0.167°, hum 4 °/s, pitch 4.10° 6/s, pitch 5.4 W |
| floppy printed parts (15 N*m/rad) | tremor 0.371°, hum 8 °/s, tibia 2.29° 12/s, femur 6.4 W | tremor 0.618°, hum 7 °/s, pitch 2.43° 9/s, knee 4.7 W |
| stiff printed parts (100 N*m/rad) | tremor 0.271°, hum 26 °/s, tibia 2.54° 13/s, femur 7.1 W | tremor 0.439°, hum 16 °/s, pitch 3.55° 9/s, pitch 5.0 W |
| perfect calibration | tremor 0.185°, hum 13 °/s, coxa 0.68° 14/s, femur 2.3 W | tremor 0.203°, hum 11 °/s, roll 0.62° 12/s, knee 2.3 W |
| two-point calibration of every servo | tremor 0.210°, hum 14 °/s, tibia 0.67° 13/s, femur 3.8 W | tremor 0.230°, hum 7 °/s, roll 0.42° 9/s, knee 3.6 W |
| PCA9685 clocks not calibrated (+6 % / -4 %) | tremor 0.300°, hum 17 °/s, tibia 4.01° 10/s, femur 6.2 W | tremor 0.679°, hum 16 °/s, pitch 4.04° 8/s, pitch 5.9 W |
| ideal power (12 A bucks, no wiring), as in the first study | tremor 0.415°, hum 17 °/s, tibia 3.65° 14/s, femur 6.9 W | tremor 0.719°, hum 17 °/s, pitch 3.65° 9/s, pitch 6.2 W |
| servo power through the PCA9685 boards | tremor 0.327°, hum 15 °/s, tibia 3.57° 12/s, femur 6.4 W | tremor 0.657°, hum 16 °/s, pitch 3.87° 9/s, pitch 5.5 W |
| 20 A buck modules | tremor 0.357°, hum 15 °/s, tibia 3.76° 13/s, femur 6.8 W | tremor 0.605°, hum 15 °/s, pitch 3.26° 10/s, pitch 4.8 W |
| servo brakes its motor inside the dead band | tremor 0.199°, hum 12 °/s, coxa 0.83° 13/s, femur 7.3 W | tremor 0.126°, hum 6 °/s, pitch 0.34° 9/s, knee 4.5 W |
| no extra gear friction when coasting | tremor 0.405°, hum 16 °/s, tibia 2.66° 13/s, femur 6.5 W | tremor 0.602°, hum 17 °/s, pitch 4.12° 8/s, pitch 5.8 W |
| more gear friction when coasting (0.4) | tremor 0.340°, hum 15 °/s, tibia 3.78° 13/s, femur 6.8 W | tremor 0.390°, hum 11 °/s, pitch 1.33° 10/s, knee 4.6 W |
| centre of mass 1.5 cm forward | tremor 0.362°, hum 15 °/s, tibia 2.78° 13/s, femur 6.9 W | tremor 0.644°, hum 12 °/s, pitch 3.80° 10/s, pitch 5.8 W |
| 20 kg servos (DS3218MG) on the hexapod femurs | tremor 0.084°, hum 13 °/s, tibia 4.52° 12/s, tibia 5.5 W | – |
| a mixed batch #1 | tremor 0.171°, hum 13 °/s, coxa 3.34° 14/s, femur 6.1 W | tremor 0.438°, hum 17 °/s, pitch 5.34° 7/s, pitch 6.6 W |
| a mixed batch #2 | tremor 0.413°, hum 15 °/s, coxa 1.56° 16/s, femur 6.8 W | tremor 0.468°, hum 15 °/s, pitch 1.58° 7/s, knee 4.5 W |
| a mixed batch #3 | tremor 0.372°, hum 13 °/s, tibia 4.74° 11/s, femur 7.2 W | tremor 0.498°, hum 16 °/s, pitch 4.00° 9/s, pitch 5.9 W |
| seed 2 | tremor 0.400°, hum 12 °/s, femur 1.04° 8/s, femur 4.6 W | tremor 0.240°, hum 8 °/s, roll 0.47° 10/s, knee 3.9 W |
| seed 3 | tremor 0.277°, hum 14 °/s, femur 0.75° 6/s, femur 4.0 W | tremor 0.456°, hum 12 °/s, pitch 1.27° 9/s, roll 4.3 W |
| seed 4 | tremor 0.290°, hum 17 °/s, tibia 1.29° 12/s, femur 4.0 W | tremor 0.208°, hum 7 °/s, roll 0.41° 7/s, knee 3.1 W |
| seed 5 | tremor 0.419°, hum 14 °/s, tibia 3.48° 13/s, tibia 4.7 W | tremor 0.321°, hum 10 °/s, pitch 0.61° 7/s, knee 5.4 W |

## 3. Heat: 30 minutes of continuous use

Two-node model per servo (winding, case), 30 °C air. Limits: winding 100 °C, case 55 °C (the MG996R's rated ambient; PLA brackets soften from 55-60 °C). Thermal parameters low / mid / high bracket the unknown cooling. *Pulsed* = the analog drive's on/off current (expected); *smooth* = a high-frequency PWM drive (optimistic).

| Run | Cooling | Drive | Hottest servo after 30 min: winding / case | Minutes to winding 100 °C | Minutes to case 55 °C | Speed fresh / hot |
|---|---|---|---|---|---|---|
| Hexapod tripod 1.2 Hz | high | pulsed | femur 249 / 162 °C | 1.4 | 3.3 | 10.1 / -8.0 |
| Hexapod tripod 1.2 Hz | low | pulsed | femur 128 / 105 °C | 11.4 | 5.7 | 10.6 / -3.6 |
| Hexapod tripod 1.2 Hz | mid | smooth | femur 173 / 130 °C | 4.7 | 4.6 | 10.2 / -3.1 |
| Hexapod tripod 1.2 Hz | mid | pulsed | femur 176 / 131 °C | 4.7 | 4.5 | 10.4 / -4.8 |
| Hexapod tripod 1.2 Hz, 20 kg femurs | mid | pulsed | tibia 160 / 121 °C | 7.3 | 5.3 | 10.4 / 11.0 |
| Hexapod tripod 1.2 Hz, **recommended build** | mid | pulsed | femur 171 / 129 °C | 7.2 | 5.6 | 11.0 / -6.3 |
| Hexapod tripod 1.2 Hz, **recommended build**, as light as designed | mid | pulsed | femur 159 / 119 °C | 9.2 | 6.3 | 11.5 / -8.1 |
| Hexapod tripod 1.2 Hz, **recommended build**, 20 kg femurs | mid | pulsed | femur 122 / 94 °C | 17.2 | 8.3 | 11.6 / -6.6 |
| Hexapod tripod 1.2 Hz, digital servos, smooth current (optimistic) | mid | smooth | femur 155 / 113 °C | 12.5 | 7.9 | 9.8 / 0.0 |
| Hexapod tripod 1.6 Hz | mid | pulsed | femur 195 / 133 °C | 4.7 | 4.7 | 11.5 / 2.9 |
| Hexapod tripod 1.6 Hz, 20 kg femurs | mid | pulsed | tibia 158 / 116 °C | 7.8 | 6.0 | 11.1 / -14.0 |
| Hexapod ripple 1.0 Hz | mid | pulsed | femur 207 / 151 °C | 5.3 | 4.9 | 7.0 / -6.8 |
| Hexapod standing | high | pulsed | femur 319 / 235 °C | 1.1 | 2.7 | – |
| Hexapod standing | low | pulsed | femur 176 / 142 °C | 7.7 | 4.7 | – |
| Hexapod standing | mid | smooth | femur 246 / 183 °C | 2.8 | 3.8 | – |
| Hexapod standing | mid | pulsed | femur 247 / 183 °C | 2.7 | 3.7 | – |
| Hexapod standing, 20 kg femurs | mid | pulsed | tibia 182 / 138 °C | 4.4 | 4.3 | – |
| Hexapod standing, **recommended build** | mid | pulsed | femur 162 / 121 °C | 9.2 | 5.9 | – |
| Hexapod standing, **recommended build**, as light as designed | mid | pulsed | femur 137 / 105 °C | 12.1 | 7.0 | – |
| Hexapod standing, **recommended build**, 20 kg femurs | mid | pulsed | femur 122 / 94 °C | 16.2 | 8.1 | – |
| Hexapod standing, digital servos, smooth current (optimistic) | mid | smooth | femur 239 / 176 °C | 3.7 | 4.4 | – |
| Hexapod standing, coxa servos off | mid | pulsed | femur 247 / 184 °C | 2.6 | 3.6 | – |
| Quadruped trot 1.5 Hz | high | pulsed | pitch 321 / 237 °C | 1.2 | 2.8 | -0.7 / -0.5 |
| Quadruped trot 1.5 Hz | low | pulsed | pitch 184 / 148 °C | 7.0 | 5.0 | -1.4 / 1.7 |
| Quadruped trot 1.5 Hz | mid | pulsed | pitch 250 / 187 °C | 3.3 | 4.0 | -1.4 / -1.3 |
| Quadruped trot 1.5 Hz, **recommended build** | mid | pulsed | pitch 235 / 170 °C | 6.8 | 5.4 | 1.9 / 0.4 |
| Quadruped trot 2.0 Hz | mid | pulsed | pitch 252 / 188 °C | 2.5 | 3.8 | -0.9 / 1.4 |
| Quadruped standing | high | pulsed | knee 304 / 223 °C | 1.8 | 3.3 | – |
| Quadruped standing | low | pulsed | knee 144 / 117 °C | 11.9 | 5.9 | – |
| Quadruped standing | mid | pulsed | knee 226 / 164 °C | 4.9 | 4.6 | – |
| Quadruped standing, **recommended build** | mid | pulsed | knee 162 / 122 °C | 8.2 | 5.9 | – |

### How long can it walk before it must rest?

The hottest servo over a 60-minute session of repeated 5-minute cycles: walk for part of each cycle, then sit with the body on the floor and the leg servos switched off (no heat). The table gives the most walking per cycle that keeps the winding under 100 °C and the servo case under the bracket's limit: 55 °C for PLA brackets (PLA softens from 55-60 °C), 70 °C for PETG brackets (softens near 80 °C). A fan blowing over the legs is the low-cooling bracket. Heat comes from the 10 s runs.

| Build and walk | PLA brackets | PETG brackets | PETG brackets + fan |
|---|---|---|---|
| Hexapod tripod 1.2 Hz, realistic (femur 5.3 W) | 30 s of 5 min | 45 s of 5 min | 90 s of 5 min |
| Hexapod tripod 1.6 Hz, realistic (femur 4.8 W) | 45 s of 5 min | 60 s of 5 min | 105 s of 5 min |
| Hexapod ripple 1.0 Hz, realistic (femur 4.9 W) | 45 s of 5 min | 60 s of 5 min | 105 s of 5 min |
| Quadruped trot 1.5 Hz, realistic (pitch 4.8 W) | 45 s of 5 min | 60 s of 5 min | 105 s of 5 min |
| Quadruped trot 2.0 Hz, realistic (pitch 5.2 W) | 45 s of 5 min | 60 s of 5 min | 90 s of 5 min |
| Hexapod tripod 1.2 Hz, recommended build (femur 4.6 W) | 45 s of 5 min | 60 s of 5 min | 105 s of 5 min |
| Hexapod tripod 1.6 Hz, recommended build (femur 5.1 W) | 45 s of 5 min | 60 s of 5 min | 105 s of 5 min |
| Hexapod ripple 1.0 Hz, recommended build (femur 4.2 W) | 45 s of 5 min | 75 s of 5 min | 120 s of 5 min |
| Quadruped trot 1.5 Hz, recommended build (pitch 4.0 W) | 45 s of 5 min | 75 s of 5 min | 135 s of 5 min |
| Quadruped trot 2.0 Hz, recommended build (pitch 5.1 W) | 45 s of 5 min | 60 s of 5 min | 90 s of 5 min |
| Hexapod tripod 1.2 Hz, recommended build + 20 kg femurs (femur 2.7 W) | 90 s of 5 min | 135 s of 5 min | 195 s of 5 min |
| Hexapod tripod 1.6 Hz, recommended build + 20 kg femurs (femur 2.9 W) | 75 s of 5 min | 120 s of 5 min | 180 s of 5 min |
| Hexapod ripple 1.0 Hz, recommended build + 20 kg femurs (femur 2.4 W) | 90 s of 5 min | 150 s of 5 min | 225 s of 5 min |

## 4. What the event needs that the first study never ran

| Scenario | Result | Worst load p95 (max) | Current mean (peak per buck) | Rail min |
|---|---|---|---|---|
| Hexapod turning on the spot, 23 deg/s | yaw 20.7 of 23.0 °/s, creeps 0.1 cm/s, rock 0.63°, tremor 0.659° | femur 0.78 (1.13) | 9.7 A (11.5) | 4.70 V |
| Quadruped turning on the spot, 23 deg/s | yaw 24.0 of 22.9 °/s, creeps -6.6 cm/s, rock 2.01°, tremor 1.815° | pitch 0.91 (1.14) | 8.1 A (10.3) | 5.24 V |
| Hexapod walking a curve | forward 16.4 of 16.0 cm/s, yaw 17.4 of 14.7 °/s, rock 1.00°, tremor 1.089° | femur 0.84 (1.14) | 11.1 A (13.1) | 4.12 V |
| Quadruped walking a curve | forward 4.6 of 18.5 cm/s, yaw 23.3 of 11.5 °/s, rock 2.54°, tremor 1.999° | pitch 0.95 (1.14) | 8.8 A (12.2) | 4.44 V |
| Hexapod walking sideways | sideways 9.8 of 9.6 cm/s, yaw 0.8 °/s, rock 0.68°, tremor 0.544° | femur 0.78 (1.11) | 9.8 A (11.6) | 4.64 V |
| Quadruped walking sideways | sideways 11.9 of 12.3 cm/s, yaw 14.0 °/s, rock 2.99°, tremor 1.831° | pitch 0.91 (1.14) | 9.2 A (10.9) | 4.93 V |
| Hexapod standing up from the floor (2 s) | stood up: 105 of 108 mm | femur 0.83 (0.99) | 23.4 A total (13.9) | 3.90 V |
| Quadruped standing up from the floor (2 s) | stood up: 159 of 162 mm | knee 0.59 (0.64) | 13.5 A total (7.8) | 6.00 V |
| Hexapod standing up, +30 % mass | stood up: 105 of 108 mm | femur 0.86 (1.01) | 20.8 A total (11.9) | 4.52 V |
| Quadruped standing up, +30 % mass | stood up: 159 of 162 mm | knee 0.62 (0.68) | 13.2 A total (7.4) | 6.00 V |
| Hexapod standing up in 1 s | stood up: 105 of 108 mm | femur 0.79 (0.99) | 20.8 A total (11.6) | 4.65 V |

## 5. Each robot's best gait at 15 cm/s

**Quadruped:** 72 gaits tried, 0 fell, **none reached 12 cm/s** (all: -7.9 to 9.1 cm/s). The five fastest:

| Gait | Speed | Rock | Tremor | Hum | Worst load p95 | Hottest servo |
|---|---|---|---|---|---|---|
| quad_f2.5_d0.6_s0.04_h0.13 | 9.1 cm/s | 2.90° | 1.719° | 22 °/s | knee 1.03 | pitch 5.1 W |
| quad_f2.5_d0.65_s0.02_h0.15 | 7.4 cm/s | 1.84° | 1.896° | 27 °/s | knee 0.92 | pitch 5.7 W |
| quad_f2.5_d0.75_s0.03_h0.13 | 7.3 cm/s | 2.26° | 1.782° | 26 °/s | knee 0.96 | pitch 6.1 W |
| quad_f2.5_d0.75_s0.03_h0.15 | 6.8 cm/s | 1.96° | 1.883° | 28 °/s | pitch 0.90 | pitch 5.2 W |
| quad_f2.5_d0.65_s0.03_h0.13 | 6.6 cm/s | 2.98° | 1.786° | 22 °/s | knee 0.99 | pitch 5.7 W |

**Hexapod:** 36 gaits tried, 0 fell, 36 reached at least 12 cm/s (all: 12.3 to 17.2 cm/s). The five smoothest of those:

| Gait | Speed | Rock | Tremor | Hum | Worst load p95 | Hottest servo |
|---|---|---|---|---|---|---|
| hex_tripod_f1.2_s0.02_h0.1 | 13.2 cm/s | 0.72° | 0.590° | 19 °/s | femur 0.74 | femur 5.4 W |
| hex_tripod_f1.2_s0.03_h0.09 | 13.9 cm/s | 0.73° | 0.613° | 16 °/s | femur 0.80 | femur 5.4 W |
| hex_tripod_f1.2_s0.02_h0.09 | 13.1 cm/s | 0.78° | 0.640° | 18 °/s | femur 0.76 | femur 5.8 W |
| hex_tripod_f1.6_s0.02_h0.1 | 12.8 cm/s | 0.71° | 0.680° | 20 °/s | femur 0.69 | femur 4.3 W |
| hex_tripod_f1.2_s0.03_h0.1 | 13.6 cm/s | 0.81° | 0.686° | 17 °/s | femur 0.80 | femur 5.3 W |

## 6. The recommended build

The realistic robot with the cheap fixes: two-point calibration of every servo and both PCA9685 clocks, 20 A buck modules on a thick bus, the PCA9685 at 100 Hz. Then the same with 20 kg servos (DS3218MG) on the six femurs.

| Run | Build | Speed cm/s (sim / cmd) | Rock | Tremor 3-20 Hz | Shake 8-80 Hz °/s | Hum 35-120 Hz °/s | Worst load p95 | Hottest servo | Current | Rail min |
|---|---|---|---|---|---|---|---|---|---|---|
| Hexapod tripod 1.2 Hz | realistic | 10.6 / 12.0 | 0.69° | 0.610° | 32.1 | 17.4 | femur 0.76 | femur 5.3 W | 10.0 A | 4.00 V |
| Hexapod tripod 1.2 Hz | **recommended** | 11.6 / 12.0 | 0.34° | 0.319° | 27.7 | 14.2 | femur 0.62 | femur 4.6 W | 9.1 A | 6.00 V |
| Hexapod tripod 1.2 Hz | recommended + 20 kg femurs | 12.1 / 12.0 | 0.21° | 0.138° | 26.7 | 13.0 | tibia 0.46 | femur 2.7 W | 7.2 A | 6.00 V |
| Hexapod tripod 1.6 Hz | realistic | 13.9 / 16.0 | 0.95° | 0.988° | 46.5 | 22.6 | femur 0.84 | femur 4.8 W | 11.0 A | 3.58 V |
| Hexapod tripod 1.6 Hz | **recommended** | 15.6 / 16.0 | 0.54° | 0.616° | 34.1 | 18.9 | femur 0.86 | femur 5.1 W | 10.8 A | 6.00 V |
| Hexapod tripod 1.6 Hz | recommended + 20 kg femurs | 15.7 / 16.0 | 0.24° | 0.192° | 25.2 | 13.0 | tibia 0.51 | femur 2.9 W | 7.7 A | 6.00 V |
| Hexapod ripple 1.0 Hz | realistic | 6.6 / 7.5 | 1.03° | 1.014° | 42.8 | 19.4 | femur 0.78 | femur 4.9 W | 9.8 A | 4.11 V |
| Hexapod ripple 1.0 Hz | **recommended** | 7.7 / 7.5 | 0.52° | 0.583° | 36.5 | 14.3 | femur 0.64 | femur 4.2 W | 8.2 A | 6.00 V |
| Hexapod ripple 1.0 Hz | recommended + 20 kg femurs | 7.6 / 7.5 | 0.26° | 0.268° | 26.9 | 11.6 | tibia 0.43 | femur 2.4 W | 6.4 A | 6.00 V |
| Quadruped trot 1.5 Hz | realistic | -2.2 / 11.5 | 3.56° | 1.729° | 54.3 | 24.1 | pitch 0.90 | pitch 4.8 W | 8.0 A | 5.14 V |
| Quadruped trot 1.5 Hz | **recommended** | 9.3 / 11.5 | 1.20° | 1.016° | 39.7 | 16.4 | pitch 0.64 | pitch 4.0 W | 6.2 A | 6.00 V |
| Quadruped trot 2.0 Hz | realistic | 3.0 / 18.5 | 3.03° | 2.085° | 70.9 | 26.7 | pitch 0.93 | pitch 5.2 W | 8.7 A | 4.86 V |
| Quadruped trot 2.0 Hz | **recommended** | -1.7 / 18.5 | 3.38° | 2.435° | 63.5 | 25.9 | pitch 0.94 | pitch 5.1 W | 8.1 A | 6.00 V |

| Standing | Build | Tremor 3-20 Hz | Hum °/s | Worst joint wobble, drive reversals | Hottest servo | Current | Body height |
|---|---|---|---|---|---|---|---|
| Hexapod standing | realistic | 0.328° | 14.6 | tibia 3.46°, 13/s | femur 6.9 W | 7.3 A | 105 mm |
| Hexapod standing | **recommended** | 0.138° | 9.5 | coxa 0.63°, 15/s | femur 4.9 W | 5.5 A | 107 mm |
| Hexapod standing | recommended + 20 kg femurs | 0.061° | 8.6 | coxa 0.61°, 16/s | femur 2.8 W | 4.0 A | 107 mm |
| Hexapod standing, coxa servos off | realistic | 0.364° | 11.3 | tibia 3.06°, 13/s | femur 6.7 W | 5.3 A | 106 mm |
| Hexapod standing, coxa servos off | **recommended** | 0.148° | 3.2 | coxa 0.58°, 0/s | femur 5.0 W | 3.7 A | 107 mm |
| Hexapod standing, coxa servos off | recommended + 20 kg femurs | 0.059° | 2.7 | coxa 0.57°, 0/s | femur 2.8 W | 2.5 A | 107 mm |
| Quadruped standing | realistic | 0.605° | 15.3 | pitch 3.26°, 10/s | pitch 4.8 W | 4.7 A | 159 mm |
| Quadruped standing | **recommended** | 0.134° | 5.4 | roll 0.38°, 11/s | knee 3.7 W | 3.0 A | 160 mm |

