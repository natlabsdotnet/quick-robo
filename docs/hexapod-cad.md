# Hexapod CAD: parts, printing, assembly

2026-12-11. Designed after the founder's go-ahead ("yeah begin"), around his parts:
- PLA on the Bambu A1;
- 18 × MG996R with 25T aluminium disc horns;
- **M3 only**: M3 × 6, 8 and 10 screws, 4 and 5 mm heat-set inserts, M3 nuts;
- **no bearings and nothing M5**.

**The final design is Blade (2026-12-13)**, with no screen; see [below](#the-final-design-blade-2026-12-13).

**The print files are in this repo:** [`hexapod/print/`](../hexapod/print/README.md) has every STL in its print orientation, and a print guide. The founder published them on 2026-12-13. The CAD source, STEP and the rest of `hexapod/cad/` stay local and gitignored (standing order 9).

The leg is the simulation's: coxa 45 mm, femur 80 mm, tibia 140 mm, feet 115 mm from the coxa axis, body 100 mm off the floor. So the [simulation](simulation.md) and the [reality check](reality-check.md) apply to it.

## The joint (used 18 times)
Every joint is the same module:
- **The servo** drops into the parent link from the horn side and rests on two **tab ledges**. Four M3 × 6 screws go through its tabs into heat-set inserts.
- **The child link is a U.** One arm is screwed to the **25T disc horn** (4 × M3 × 8, a recess centres the disc).
- **The other arm turns on a printed shoulder pin** (Ø8 shaft, grease it). The pin goes through the arm into a counterbore in the parent, and an M3 × 10 clamps it to a 5 mm insert there.
- **The horn locates the child along its axis**, so the pin only carries side load. Its flange keeps the arm on, with 0.3 mm of play.
- **The servo holds only by its tabs**, with open sides: air reaches the case, which PLA needs (see the heat section of the [reality check](reality-check.md)).
- **The pin goes in last, from outside**, so the U slips over the servo first.

## The final design: Blade (2026-12-13)
The founder picked Blade out of three looks (Blade, Carapace, Mech), all built on v1's functional CAD: "lets go with blade, we won't have a screen on the top". Every joint member is v1's: the arms round the horns and pins, the ledges, holes and keep-outs.

**What it looks like:**
- **Legs:** faceted light-grey links.
  - The tibia is a Y: its arms run outside the femur, then 45° struts converge into a faceted spike. A web closes the V, with a raised blade on it.
  - The femur's bridges carry blade slots over the servo case.
  - Signal-orange pivot pins, and orange badges pressed over the femur's and tibia's horn faces (rings round the horn screws, which stay reachable).
- **Body:**
  - a faceted light-grey shell: a 16-sided skirt, a crown of eight main facets, and a flat table with blade-slot vents over the bucks;
  - a blade slot up each main facet, the face's included;
  - a black 16-sided deck under it;
  - black fairings under the face and the tail.
- **No display:** the eye, its window, ring, liner and insert bosses are gone with the GC9A01. The face carries the eighth flank slot.

**Finalizing it** closed the review's three open points (the review called Blade compromised on its legs' weight, tibia and deck):
- **The deck is 3.7 mm** (v1 3 mm). Its six screws' heads sit in 0.7 mm counterbores, so the M3 × 8s reach as deep into the pillars' inserts as through v1's deck.
  - No grid hole comes within 5.5 mm of a standoff: v1's holes at (±20, ±30) and (±30, 0) left 0.3 mm walls.
  - Cross-sections: at least v1's area everywhere inside 70 mm of the centre (+1 to +27 %), and 40-60 % stiffer against bending.
  - The outermost 4 mm of rim has less material than v1's round r 82 deck, because the 16-sided deck stays inside v1's outline. That rim only carries the shell.
- **The shell is v1's 2.4 mm thick again** (Blade had 2.2). An inner 45° foot round the skirt's bottom seats it on 1356 mm² of deck (v1 about 1190).
  - The foot stops short of the four screw blocks.
  - It also stops 2.5 mm short of every board. The full ring came within the 2 mm side clearance of the MP1584's corner.
- **The tibia:**
  - its beam is pinched just past the struts (x 71), so a leg weighs 78.98 g with its badges (cap 79 g, v1 + 5 %);
  - the web's blade was a slot through it, and is now raised and solid;
  - the web's front corners run into the struts on an 18 mm radius.

  The last two came from the FEA below.

**Checks on the final** (2026-12-13):
- **Function** (every part against v1's functional features: joint members, ledges, holes, keep-outs, the foot sphere, the deck grid under every board): **0 failures**.
- **Interference:** one leg through its 12 poses and neighbouring legs, 0 overlaps. The whole robot in 8 states (stand, sit, both tripods, neighbours converging, wave, every coxa at −35° and +35°): 0 overlaps.
- **Electronics:** at least 10.7 mm of headroom under the shell, and 2 mm clear beside every board.
- **Legs can't meet the body sooner than on v1**, so v1's joint limits below stay safe:
  - everything a leg can reach of the shell lies inside v1's dome, with at least 0.3 mm to spare;
  - the deck lies inside v1's deck.
- **Mass and time:** 837 g on the robot (850 g printed, 57 prints), and about 41.8 h of printing (v1 42 h).
- **Tibia FEA:** see [Tibia strength (FEA)](#tibia-strength-fea).

### Tibia strength (FEA)
A cut straight across the tibia at x 42-47 finds 68-78 % less material than v1. That's where v1 had a solid cross-bridge between the arms, and Blade has only its two struts. Plane sections can't tell whether the struts carry the load as well, so the tibia was solved as a solid:
- **Model:** linear FEA on a Kaggle CPU (gmsh mesh from the STEP, quadratic tetrahedra, scikit-fem). PLA at E 3.5 GPa.
- **Supports:** the horn arm is held fixed, and the pin arm on its pin.
- **Loads:** 20 N at the foot along the tibia (axial), in the leg plane (bend) and sideways (side). That is more than the knee servo can hold: about 8 N at the foot at stall.

| 20 N at the foot | v1 | final | |
|---|---|---|---|
| Deflection along the tibia (µm per N) | 2.32 | 1.58 | 1.5× stiffer |
| Deflection in the leg plane | 138 | 77 | 1.8× stiffer |
| Deflection sideways | 67.7 | 46.5 | 1.5× stiffer |
| Peak stress in the leg plane (MPa) | 17.9 | 10.8 | −39 % |
| Peak stress sideways | 11.3 | 10.3 | −9 % |
| Peak stress along the tibia | 2.41 | 2.48 | +3 % |

The final tibia is stiffer than v1 in every direction.

**Its peak stress is lower in both bending cases**, and those set its strength.
- **Along the tibia** the peak is 3 % higher, about the scatter between runs (v1's own peaks moved by up to 2 %).
  - That stress is a quarter of the bending ones, and 20 times under PLA's strength.
  - It's the standing load (the tibia hangs nearly straight down): about 1.2 MPa at 10 N.
- **The beam's pinch at x 71** costs 3-5 % of the bending stiffness and no strength. Its local peak (5.2 MPa) is half the part's.

**How the FEA shaped the tibia:**
1. **Blade as reviewed**, with a blade-shaped slot through the web: already 1.4-1.8× stiffer than v1. But sideways its peak was 14.2 MPa against 11.3, at the slot's pointed end.
2. **The slot filled**, and the blade raised on the web instead: 12.2 MPa. The peak moved to the sharp corners where the web's front edge meets the struts.
3. **Those corners filleted** on an 18 mm radius: 10.3 MPa, under v1.
   - A 1 mm fillet under the web, along the struts, was tried too and dropped.
   - Where it ends on the strut, it made a new peak in the leg plane: 12.8 MPa against 10.8.

The table is the third run: v1 and the final solved in the same run.

## Checks run on the CAD
These are v1's checks (2026-12-11 and 12). The final passes all of them too, as listed above.
- **One leg** through 12 poses at the joint limits (stand, sit, 3 and 5 cm steps, folds, reach, wave, coxa ±35°): **no part touches another**.
- **The whole robot in seven poses:** standing, sitting, mid-stride, neighbouring legs swung 20° toward each other, the front legs waving, and every leg at each end of its coxa swing (−35° and +35°). In every one the legs clear the body, the electronics, the shell and each other.
- **Each leg swung through 25-35° each way:** the coxa links clear the body plates by 0.5 mm.
- **Neighbouring legs swinging toward each other:** clear at 12.4° each (the tripod gait) and at 20° each; they **first touch at 22.5° each** (re-measured 2026-12-12; this said 25° before). Firmware rule: two neighbours may close by at most 40° between them.
  - At stand, the rule holds however the 40° is split: from 35° + 5° to 5° + 35°, the links stay at least 3 mm apart. At 45° in total they touch.
  - With the knees raised or the shins folded, an auditor's sampled sweep found 32 of 768 poses inside the 40° where neighbours come within 0.5 mm. So the firmware's neighbour limit must depend on the pose, not only on the coxa angles; it comes with the limit table.
- **Joint limits for the firmware:**
  - coxa ±35°;
  - femur −20° to +110° (0 = horizontal, + raises the knee), **but raised knees reach the shell first**: on v1 the middle legs touch it between 90° and 100° at the coxa extremes, and at 110° even straight out; the front and rear legs between 100° and 110°. Walking uses about 30-60° and the wave 95°, so nothing planned is affected, but the firmware must cap the femur by coxa angle. The final shell never meets a leg sooner than v1's, so v1's caps are safe on it; the exact table, from the final shell, is still to come;
  - tibia −148° to −80° relative to the femur (−120 is the standing claw, −136 a 3 cm step, −146 a 5 cm step), **but the full fold needs the femur up**: at −148° the shin hits its own coxa link with the femur at +10° or lower (300 mm³ of overlap at −20°), and clears from +15°. At −140° it clears at every femur angle (checked 2026-12-12).
- **Electronics under the shell:** at least 10.8 mm of headroom everywhere (the final: 10.7 mm).

### Fixes found by stricter checks (2026-12-11, same day)
A function check (each part against v1's functional features) and a whole-robot check that also tests body parts against each other found three bugs. All three are fixed, and the robot standing is clear again:
- **The two middle coxa servos couldn't go in.**
  - Two deck standoffs sat inside each servo's inner tab corners, so the servo could not drop into the top plate.
  - **Fix:** the deck standoffs moved to (±30, 0) and (±16, ±30), and the body pillars to (±46, 0) and (±30, ±12) (mm from the body centre).
- **The shell couldn't seat.** The eye pod came down onto the deck's front shell-screw block.
  - **Fix:** the four shell screws moved to the diagonals (45°, 135°, 225°, 315°).
- **The eye ring hit the deck, and its inserts had 0.6 mm walls.**
  - **Fix:** the eye ring's flange is now a bar across its two screws, and the eye pod is 2 mm wider in radius (58 mm), which gives the inserts 2 mm walls.
  - (The eye went with the screen on 2026-12-13.)

The fit coupon and the leg parts did not change. The top and bottom plates, the deck, the shell and the eye ring were re-exported.

### The plates' leg-swing scallops (fixed 2026-12-12)
- **The bug:** around each coxa axis the body plates are meant to stop 20 mm out, wherever the coxa link swings. The cut that trims them was built upside down, below the plates, so it removed nothing. Past about 25° of coxa, the coxa links would have hit both plates, worst on the middle legs.
- **Why no check caught it:** none posed the legs at the coxa extremes against the body.
- **Fix:** the cut now lands on the plates, which lose about 8 cm³ each. The robot is 10 g lighter (831 g) and prints in ~41.5 h.
- **New checks:** the two whole-robot poses with every leg at −35° and +35°, and a sweep of each leg through 25-35° each way. The coxa links clear the plates by 0.5 mm everywhere.
- **If you printed the plates before this, reprint them.**

## Printed parts
The files are in [`hexapod/print/STL/`](../hexapod/print/README.md), each already in its print orientation, with the count in its name (`_x6`). The print guide there has the details.

| Part | Qty | Print | Notes |
|---|---|---|---|
| **fit_coupon** | 1 | flat, no supports, ~20 min | **Print this first** (below) |
| coxa_link | 6 | as modelled: the pivot arm on the bed; tree supports under the femur servo's cradle | 4 walls, 25 % gyroid |
| femur_link | 6 | on its side, the flat pin face on the bed; tree supports under the bridges, the slab and the knee end | 4 walls, 25 % gyroid |
| tibia_link | 6 | on its side, the flat pin face on the bed; tree supports under the struts' 45° faces and the spike | 3 walls, 20 % gyroid |
| pivot_pin | 18 + 2 | flange down, no supports | 100 % infill, orange |
| joint_badge | 12 | flat, no supports | orange; two per leg |
| top_plate | 1 | flat, its deck pillars up | 3 walls, 15 % |
| bottom_plate | 1 | flat, its pillars up | 3 walls, 15 % |
| deck | 1 | flat, the shell blocks up | 3 walls, 15 % |
| fairing | 2 | standing on its bottom edge, pegs up, with a brim | |
| shell | 1 | upside down, the table on the bed; no supports | 3 walls, 10 %, 0.2-0.28 mm layers |

**Material:** PLA Basic for the legs and pins (matte PLA is more brittle); matte is fine elsewhere.

**Filament:** 850 g printed, before supports:
- light grey, about 0.6 kg (the legs and shell);
- black, about 0.25 kg (the plates, deck and fairings);
- orange, about 15 g (the pins and badges).

**Print time:** about 42 h on the A1 at standard settings. The legs are the critical path, so print in this order:
1. **fit_coupon** (20 min). Check every fit before committing filament.
2. **One full leg** (coxa, femur, tibia, 3 pins and 2 badges, ~6-7 h). Build it, and run it on the bench with the servo tester.
3. **The other five legs** (~30 h), two or three parts per plate.
4. **Plates, deck and fairings** (~8 h; 0.28 mm layers are fine).
5. **Shell** (~5 h), last: the robot walks without it.

## The fit coupon (print first)
It checks every fit the 18 leg parts depend on. Set the inserts, then try:
- **An MG996R in the ledge frame.** The case should drop in with a little room all round, and the four tab holes should line up with the inserts.
- **A 25T disc horn in the horn arm's recess.** The four M3 × 8 should line up and thread into the horn.
- **A pivot pin through the pivot arm's hole.** It should turn freely, without wobble.
- **The pin's end in the pivot plate's counterbore**, clamped by an M3 × 10 into the 5 mm insert.
- **An orange joint badge over the round boss.** It should need a firm push and stay on when shaken.

If something is off, measure it and send the number; it's one parameter in the CAD:
- tab hole pitch;
- horn diameter and hole circle;
- insert outside diameter;
- pin clearance;
- the badge's fit.

**Measure your inserts' outside diameter before printing the rest.** The holes are 4.2 mm, for inserts of 4.6-5 mm.

## Hardware per robot

| Item | Qty | Where |
|---|---|---|
| M3 heat-set inserts, 5 mm | 72 + 18 + 6 + 6 | servo tab ledges; pivots; plate pillars; deck pillars |
| M3 heat-set inserts, 4 mm | 4 | shell screws, set sideways into the deck's blocks |
| M3 × 6 | 72 | servo tabs |
| M3 × 8 | 72 + 6 + 4 | horns; deck onto its pillars (heads in 0.7 mm counterbores); shell |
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
   - Press an orange badge over the round boss on each femur's and tibia's horn face. The horn screws stay reachable through it.
4. **Body.**
   - Coxa servos into the top plate's windows (4 × M3 × 6 each).
   - Top plate onto the bottom plate's pillars (6 × M3 × 10 from above).
   - Each coxa link: horn arm to the coxa horn, pivot pin through the bottom arm into the bottom plate's insert.
5. **Battery** strapped under the bottom plate.
6. **Electronics** on the deck:
   - the bucks on edge in the middle;
   - the PCA9685s on the left and right;
   - the ESP32-S3 at the left side, the receiver at the right, the MP1584 beside the receiver.
   - Stand a fairing on the top plate between the front legs, and one between the rear legs, their tabs inward.
   - Then lower the deck onto the top plate's pillars, so each fairing's two pegs go up into the deck's grid holes at (±70, ±10). Fix it with 6 × M3 × 8.
   - The deck traps the fairings: no screw or glue. They come out when the deck lifts off.
7. **Shell** over the deck: 4 radial M3 × 8 through the skirt into the deck's blocks.

## Firmware numbers
- **IK:** coxa 45, femur 80, tibia 140 (mm).
- **Leg plane:** the femur axis sits 15 mm below the coxa horn face. The foot lies on the plane through the coxa axis.
- **Mounts** (body frame, mm, outward angle): LF (60, 45, 45°), LM (0, 65, 90°), LR (−60, 45, 135°), and the mirror images.
- **Standing pose:** femur +30°, tibia −119.7°.
- **All six legs are identical parts**, so servo directions are the same on every leg. The right side's coxa angles mirror in software.
- Respect the joint limits above and the 40° neighbour rule.

Related: [BOM](bom.md) · [reality check](reality-check.md) · [simulation](simulation.md) · [hexapod-budget](hexapod-budget.md)
