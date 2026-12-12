# Hexapod CAD: parts, printing, assembly

2026-12-11. Designed after the founder's go-ahead ("yeah begin"), around his parts:
- PLA on the Bambu A1;
- 18 × MG996R with 25T aluminium disc horns;
- **M3 only**: M3 × 6, 8 and 10 screws, 4 and 5 mm heat-set inserts, M3 nuts;
- **no bearings and nothing M5**.

The CAD source and the print files stay **local** (`hexapod/cad/`, gitignored) until the founder decides whether precise CAD may go in this public repo (standing order 9).

The leg is the simulation's: coxa 45 mm, femur 80 mm, tibia 140 mm, feet 115 mm from the coxa axis, body 100 mm off the floor. So the [simulation](simulation.md) and the [reality check](reality-check.md) apply to it.

## The joint (used 18 times)
Every joint is the same module:
- **The servo** drops into the parent link from the horn side and rests on two **tab ledges**. Four M3 × 6 screws go through its tabs into heat-set inserts.
- **The child link is a U.** One arm is screwed to the **25T disc horn** (4 × M3 × 8, a recess centres the disc).
- **The other arm turns on a printed shoulder pin** (Ø8 shaft, grease it). The pin goes through the arm into a counterbore in the parent, and an M3 × 10 clamps it to a 5 mm insert there.
- **The horn locates the child along its axis**, so the pin only carries side load. Its flange keeps the arm on, with 0.3 mm of play.
- **The servo holds only by its tabs**, with open sides: air reaches the case, which PLA needs (see the heat section of the [reality check](reality-check.md)).
- **The pin goes in last, from outside**, so the U slips over the servo first.

## Checks run on the CAD
- **One leg** through 12 poses at the joint limits (stand, sit, 3 and 5 cm steps, folds, reach, wave, coxa ±35°): **no part touches another**.
- **The whole robot in seven poses:** standing, sitting, mid-stride, neighbouring legs swung 20° toward each other, the front legs waving, and every leg at each end of its coxa swing (−35° and +35°). In every one the legs clear the body, the electronics, the shell and each other.
- **Each leg swung through 25-35° each way:** the coxa links clear the body plates by 0.5 mm.
- **Neighbouring legs swinging toward each other:** clear at 12.4° each (the tripod gait) and at 20° each; they **first touch at 22.5° each** (re-measured 2026-12-12; this said 25° before). Firmware rule: two neighbours may close by at most 40° between them.
  - At stand, the rule holds however the 40° is split: from 35° + 5° to 5° + 35°, the links stay at least 3 mm apart. At 45° in total they touch.
  - With the knees raised or the shins folded, an auditor's sampled sweep found 32 of 768 poses inside the 40° where neighbours come within 0.5 mm. So the firmware's neighbour limit must depend on the pose, not only on the coxa angles; it comes with the limit table.
- **Joint limits for the firmware:**
  - coxa ±35°;
  - femur −20° to +110° (0 = horizontal, + raises the knee), **but raised knees reach the shell first**: on v1 the middle legs touch it between 90° and 100° at the coxa extremes, and at 110° even straight out; the front and rear legs between 100° and 110°. Walking uses about 30-60° and the wave 95°, so nothing planned is affected, but the firmware must cap the femur by coxa angle. The exact table comes with the final shell;
  - tibia −148° to −80° relative to the femur (−120 is the standing claw, −136 a 3 cm step, −146 a 5 cm step), **but the full fold needs the femur up**: at −148° the shin hits its own coxa link with the femur at +10° or lower (300 mm³ of overlap at −20°), and clears from +15°. At −140° it clears at every femur angle (checked 2026-12-12).
- **Electronics under the shell:** at least 10.8 mm of headroom everywhere.

### Fixes found by stricter checks (2026-12-11, same day)
A function check (each part against v1's functional features) and a whole-robot check that also tests body parts against each other found three bugs. All three are fixed, and the robot standing is clear again:
- **The two middle coxa servos couldn't go in.**
  - Two deck standoffs sat inside each servo's inner tab corners, so the servo could not drop into the top plate.
  - **Fix:** the deck standoffs moved to (±30, 0) and (±16, ±30), and the body pillars to (±46, 0) and (±30, ±12) (mm from the body centre).
- **The shell couldn't seat.** The eye pod came down onto the deck's front shell-screw block.
  - **Fix:** the four shell screws moved to the diagonals (45°, 135°, 225°, 315°).
- **The eye ring hit the deck, and its inserts had 0.6 mm walls.**
  - **Fix:** the eye ring's flange is now a bar across its two screws, and the eye pod is 2 mm wider in radius (58 mm), which gives the inserts 2 mm walls.

The fit coupon and the leg parts did not change. The top and bottom plates, the deck, the shell and the eye ring were re-exported.

### The plates' leg-swing scallops (fixed 2026-12-12)
- **The bug:** around each coxa axis the body plates are meant to stop 20 mm out, wherever the coxa link swings. The cut that trims them was built upside down, below the plates, so it removed nothing. Past about 25° of coxa, the coxa links would have hit both plates, worst on the middle legs.
- **Why no check caught it:** none posed the legs at the coxa extremes against the body.
- **Fix:** the cut now lands on the plates, which lose about 8 cm³ each. The robot is 10 g lighter (831 g) and prints in ~41.5 h.
- **New checks:** the two whole-robot poses with every leg at −35° and +35°, and a sweep of each leg through 25-35° each way. The coxa links clear the plates by 0.5 mm everywhere.
- **If you printed the plates before this, reprint them.**

The robot's look is being reworked as a few mocks on this same functional CAD.

## Printed parts

| Part | Qty | Print | Notes |
|---|---|---|---|
| **fit_coupon** | 1 | flat, no supports, ~20 min | **Print this first** (below) |
| coxa_link | 6 | as modelled: the pivot arm on the bed, tree supports | 4 walls, 25 % infill |
| femur_link | 6 | on its side: the pivot-arm side down, tree supports | 4 walls, 25 % infill |
| tibia_link | 6 | on its side: the pivot-arm side down, tree supports under the claw | 3 walls, 20 % infill |
| pivot_pin | 18 + 2 | flange down, no supports | 100 % infill; print a few extra |
| top_plate | 1 | flat, its deck pillars up | 3 walls, 15 % |
| bottom_plate | 1 | flat, its pillars up | 3 walls, 15 % |
| deck | 1 | flat, the shell blocks up | 2 walls, 15 % |
| shell | 1 | rim down, tree supports inside | 0.24-0.28 mm layers to save time |
| eye_ring | 1 | flange down, no supports | holds the GC9A01 |

**Filament:** about 0.8 kg of PLA with supports, so a full 1 kg spool.

**Print time:** roughly 40-45 h on the A1 at standard settings. The legs are the critical path, so print in this order:
1. **fit_coupon** (20 min). Check every fit before committing filament.
2. **One full leg** (coxa, femur, tibia and 3 pins, ~6-7 h). Build it, and run it on the bench with the servo tester.
3. **The other five legs** (~30 h), two or three parts per plate.
4. **Plates and deck** (~8 h; 0.28 mm layers are fine).
5. **Shell** (~5-6 h), last: the robot walks without it.

## The fit coupon (print first)
It checks every fit the 18 leg parts depend on. Set the inserts, then try:
- **An MG996R in the ledge frame.** The case should drop in with a little room all round, and the four tab holes should line up with the inserts.
- **A 25T disc horn in the horn arm's recess.** The four M3 × 8 should line up and thread into the horn.
- **A pivot pin through the pivot arm's hole.** It should turn freely, without wobble.
- **The pin's end in the pivot plate's counterbore**, clamped by an M3 × 10 into the 5 mm insert.

If something is off, measure it and send the number; it's one parameter in the CAD:
- tab hole pitch;
- horn diameter and hole circle;
- insert outside diameter;
- pin clearance.

**Measure your inserts' outside diameter before printing the rest.** The holes are 4.2 mm, for inserts of 4.6-5 mm.

## Hardware per robot

| Item | Qty | Where |
|---|---|---|
| M3 heat-set inserts, 5 mm | 72 + 18 + 6 + 6 | servo tab ledges; pivots; plate pillars; deck pillars |
| M3 heat-set inserts, 4 mm | 4 + 2 | shell screws, set sideways into the deck's blocks; the eye pod |
| M3 × 6 | 72 + 2 | servo tabs; the eye ring |
| M3 × 8 | 72 + 6 + 4 | horns; deck onto its pillars; shell |
| M3 × 10 | 18 + 6 | pivots; top plate onto the body pillars |
| 25T aluminium disc horns | 18 | one per joint |
| Grease | a little | on each pivot pin |
| Velcro strap | 2 | the battery, under the bottom plate |
| Zip ties | ~30 | electronics on the deck grid, cables along the legs |

## Assembly order
1. **Set the inserts** with a soldering iron (about 220 °C for PLA), straight and flush.
2. **Centre all 18 servos** with the servo tester (1500 µs) before fitting any horn. Screen them while you're at it ([bench tests](reality-check.md#bench-tests-what-no-simulation-can-settle)).
3. **Legs.**
   - Femur and tibia servos go into their cradles: drop each in from the horn side, then 4 × M3 × 6.
   - Fit each horn at the standing pose: femur up 30°, tibia hanging straight down.
   - Fit each U-link: horn arm onto the horn (4 × M3 × 8, threadlocker), then the pivot pin through the far arm, then the M3 × 10.
4. **Body.**
   - Coxa servos into the top plate's windows (4 × M3 × 6 each).
   - Top plate onto the bottom plate's pillars (6 × M3 × 10 from above).
   - Each coxa link: horn arm to the coxa horn, pivot pin through the bottom arm into the bottom plate's insert.
5. **Battery** strapped under the bottom plate.
6. **Electronics** on the deck:
   - the bucks on edge in the middle;
   - the PCA9685s on the left and right;
   - the ESP32-S3 at the left side, the receiver at the right, the MP1584 beside the receiver.
   - Then the deck onto the top plate's pillars (6 × M3 × 8).
7. **Shell** over the deck: 4 radial M3 × 8 through the skirt into the deck's blocks. The GC9A01 goes into the eye pocket from inside and the printed eye_ring holds it (2 × M3 × 6 into two 4 mm inserts in the pod).

## Firmware numbers
- **IK:** coxa 45, femur 80, tibia 140 (mm).
- **Leg plane:** the femur axis sits 15 mm below the coxa horn face. The foot lies on the plane through the coxa axis.
- **Mounts** (body frame, mm, outward angle): LF (60, 45, 45°), LM (0, 65, 90°), LR (−60, 45, 135°), and the mirror images.
- **Standing pose:** femur +30°, tibia −119.7°.
- **All six legs are identical parts**, so servo directions are the same on every leg. The right side's coxa angles mirror in software.
- Respect the joint limits above and the 40° neighbour rule.

Related: [BOM](bom.md) · [reality check](reality-check.md) · [simulation](simulation.md) · [hexapod-budget](hexapod-budget.md)
