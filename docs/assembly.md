# Rocky: building a leg

Every joint goes together the same way:
1. The servo drops into its link.
2. It is centred.
3. A printed horn goes onto its spline.
4. The next link slides onto the horn.
5. A pin goes through the other side, and a screw goes through the horn.

All six legs are the same parts. These pictures show one leg built on the bench, from the coxa link out. It goes onto the body later ([last section](#later-onto-the-body)).

**The horn angles, looking at the horn:**

| Horn | Its flats' angle from the servo's length |
|---|---|
| Hip | 30° clockwise |
| Knee | 15° clockwise |
| Coxa | along it |

With the servo centred (1500 µs), these angles put the joint at the standing pose. The horn only goes on in 7.2° steps, so take the step nearest the picture. The firmware trims the rest.

## Before you start
![What you need](img/assembly/01-parts.png)

- **Parts for one leg on the bench:**
  - the coxa, femur and tibia links;
  - 2 servos;
  - 2 horns, 2 pins and 2 badges;
  - 6 × M3 × 6: four for the servo tabs, two horn screws.

  The third horn, pin and horn screw, and the coxa servo with its two tab screws, go on with the body.
- **Tools:**
  - a driver for your M3 × 6;
  - a small clamp or a vice, for the pins;
  - grease (lithium, PTFE or petroleum jelly);
  - masking tape and a pen.
- **Clean the prints.**
  - Take the coxa link's supports off, and scrape smooth the face of its lower tab ledge that faces the servo.
  - Clear any strings out of the horns' sockets.
- **Measure one servo first,** with calipers: from the underside of its mounting tabs to the end of the spline.
  - The design assumes 16.3 mm and works from 16.0 to 17.3.
  - Below 16.0, each link's back arm rubs the pin's flange; above 17.3, it rubs the plate behind the servo. The horns would then need a different depth, so measure before building.
- **Name the servos** with tape, for the leg's place. The first leg can be any of the six; LF here, so its hip servo is LF.f and its knee servo LF.t.
- **Calibrate the two servos now, a minute each** ([calibration §3](calibration.md#3-each-servo-on-the-bench-about-a-minute-each)).
  - The protractor goes over the bare spline, so this has to happen before the horns go on.
  - It needs the electronics up to the front servo board: [bring-up](electronics.md#bring-up-order) steps 1, 3 and 4, with the board's V+ fed from a buck at 6.0 V.
  - Then plug LF.f into the front board's channel 1 and LF.t into channel 2.
- **No electronics yet?** The servo tester centres the servos too: its centre (neutral) setting gives 1500 µs.
  - Feed the tester from a buck at 6 V, never straight from the battery (12.6 V destroys a servo).
  - The calibration then waits, and the horns come off again for it ([taking a joint apart](#taking-a-joint-apart)).

## The hip
### Step 1: the hip servo into the coxa link
![Step 1](img/assembly/02-servo-in-coxa.png)

- **Which way round:** shaft end up, by the coxa link's top arm, the case hanging down. The top arm is the wider one, with the horn-shaped slot under it.
- **Drop it in** from the open side, bottom first. Its tabs rest on the two ledges.
- **Screws:** two M3 × 6 through diagonally opposite tab holes.
  - They cut their own thread in the plastic, so stop when snug.
  - The other two holes are spares, in case one strips.
- **The cable** hangs free for now.

### Step 2: the knee servo into the femur link
![Step 2](img/assembly/03-servo-in-femur.png)

The same way:
- shaft end at the femur's outer end, away from the hip;
- dropped in from the open side;
- two M3 × 6 in opposite corners.

Do this now: the femur goes onto the hip with its knee servo already in.

### Step 3: centre the hip servo, then its horn
![Step 3](img/assembly/04-hip-horn.png)

1. **Centre it.**
   - With servo power on, type `fit LF` ([calibration §4](calibration.md#4-horns-on-during-assembly)). Each of the leg's servos goes to 1500 µs in turn and holds there.
   - Or use the servo tester's centre setting.
2. **Line the horn up.** Hold it over the spline with its flats **30° clockwise from the servo's length**, looking at the horn.
3. **Push it on** with your thumb, all the way down, on the nearest step.

Don't turn the spline by hand while you do it.

### Step 4: the femur onto the hip horn
![Step 4](img/assembly/05-femur-on.png)

- **The femur goes on with the knee servo already in.**
- **The slot under its horn arm** has the horn's shape. It opens toward the femur's underside.
- **Slide it on.** Bring the femur down from its top side, along the slot, until the arm sits flat on the horn. The arms straddle the hip servo.
- **It's tight:** four small ribs on the horn grip the slot.

### Step 5: the hip pin, the horn screw, the badge
![Step 5](img/assembly/06-hip-pin-screw.png)

1. **Pin, from the back.**
   - Put a thin smear of grease on its shaft, where the femur's arm turns. Keep it off the end that presses into the socket.
   - Push it through the femur's back arm.
   - Press it into the coxa link's socket until it bottoms. A small clamp helps; keep it square.
2. **Horn screw:** an M3 × 6 through the femur's horn arm into the servo's shaft. It clamps the arm and the horn onto the spline.
3. **Badge:** press it over the round boss on the horn arm. The screw stays reachable through it.

## The knee
### Step 6: centre the knee servo, then its horn
![Step 6](img/assembly/07-knee-horn.png)

- The knee servo is still centred from `fit LF`.
- Push its horn on with the flats **15° clockwise from the servo's length** (the femur's), looking at the horn.

### Step 7: the tibia onto the knee horn
![Step 7](img/assembly/08-tibia-on.png)

- The tibia's slot runs at 45° to its length.
- Hold the tibia below the knee, a little toward the body's side. Slide it up and outward at 45° until its arm sits flat on the horn.
- Tibias printed before 2026-12-15 slide straight along their own length toward the knee instead.

### Step 8: the knee pin, the horn screw, the badge
![Step 8](img/assembly/09-knee-pin-screw.png)

The same as the hip:
- the pin from the back, greased, through the tibia's back arm and pressed into the femur's socket until it bottoms;
- an M3 × 6 through the tibia's horn arm;
- the badge.

## Step 9: check it
![Step 9](img/assembly/10-leg-done.png)

- **The pose.** Still on `fit LF`, with the coxa link held level (top arm up):
  - the femur rises 30° (its knee 40 mm above its hip pin);
  - the tibia hangs straight down (its tip right under the knee).
  - **A few degrees off is normal:** that's the 7.2° step, and the trims take it out ([calibration §6](calibration.md#6-trims-on-the-box-15-minutes)).
  - **More than 4° off:** the horn is a step out. Take it off and move it one step.
- **`fit off`.**
- **Move it.** Hold the coxa link, or clamp it lightly by its web at a table edge so the leg hangs free. Then:
  1. `leg LF 0 30 -119.7`: the standing pose.
  2. `leg LF 0 70 -140`: the knee up, the foot tucked in.
  3. `leg LF 0 0 -90`: the femur level, the tibia straight down.
  4. `x` to let go.

  The joints move at 60°/s, inside their limits. Two servos on the board's own header are fine for this; the
  robot's 18 go through the hubs.
- **Watch for:**
  - jerks or buzzing;
  - anything rubbing;
  - a horn screw working loose.
- **The cables:** once the leg works, tie them along the links, with enough slack at each joint for its whole swing.

## Taking a joint apart
1. Take the horn screw out.
2. Pull the pin: drive an M3 a few turns into its centre hole, then pull on the screw.
3. Slide the link back off along its slot.
4. Lever the horn off the spline evenly from both sides.

## If something doesn't fit
| Problem | Fix |
|---|---|
| The horn won't go all the way onto the spline | Clear the socket of strings. If it still won't, print the next size up ([spline gauge](../hexapod/print/README.md#print-order)). |
| The horn rocks on the spline | The next size down. |
| The link won't slide onto the horn | The flats are off the slot's line: move the horn a step. Otherwise push harder: the horn's ribs are meant to be tight. |
| The pin won't go through the arm | Turn an 8 mm drill bit through the arm's hole by hand. |
| The pin is loose in its socket | One turn of tape round its end. Never glue it: it has to come out to take the joint apart. |
| A tab screw spins without biting | Use the other pair of holes. |
| A joint feels stiff | Is the pin bottomed? Grease it, and check that nothing rubs. |
| The back arm rubs the pin's flange or the plate behind the servo | The spline's height is out of range: measure it ([before you start](#before-you-start)). |

## Later: onto the body
![Later](img/assembly/11-on-body.png)

1. **The coxa servo** goes into the top plate's window with two M3 × 6, the same way as the others.
2. **The top plate** goes onto the bottom plate.
3. **The coxa horn:** on `fit LF`, push it on with its flats along the servo's length, so its slot points straight out from the body.
4. **The finished leg** slides in along its coxa link onto the coxa horn. The coxa link's top arm goes over the horn, and its bottom arm under the bottom plate.
5. **The pin** goes up from below, through that bottom arm into the bottom plate's socket.
6. **The horn screw** goes in from above, before the deck goes on.

The rest of the body is in the [assembly order](hexapod-cad.md#assembly-order).
