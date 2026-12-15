# Hexapod CAD: parts, printing, assembly

2026-12-11. Designed after the founder's go-ahead ("yeah begin"), around his parts:
- PLA on the Bambu A1;
- 18 × MG996R (25T spline). v1 was designed around 25T aluminium disc horns; he has none, so since 2026-12-13 the horns are printed;
- **M3 only**: M3 × 6, 8 and 10 screws, 4 and 5 mm heat-set inserts, M3 nuts, and not many of them;
- **no bearings and nothing M5**.

**The final design is Blade (2026-12-13)**, with no screen; see [below](#the-final-design-blade-2026-12-13). **Its joints changed the same day** ([below](#the-joint-used-18-times)): printed horns, press-fit pins and two screws per servo. The robot now takes 47 screws and 11 inserts, plus 18 horn screws. v1 took 178 screws, 106 inserts and 18 aluminium horns.

**The print files are in this repo:** [`hexapod/print/`](../hexapod/print/README.md) has every STL in its print orientation, and a print guide. The founder published them on 2026-12-13. The CAD source, STEP and the rest of `hexapod/cad/` stay local and gitignored (standing order 9).

**Since 2026-12-15 the legs print with almost no supports** ([below](#printing-the-legs-with-almost-no-supports-2026-12-15)). The femur and tibia need none, and the coxa a few, from the build plate only. The design, joints and interfaces are unchanged.

The leg is the simulation's: coxa 45 mm, femur 80 mm, tibia 140 mm, feet 115 mm from the coxa axis, body 100 mm off the floor. So the [simulation](simulation.md) and the [reality check](reality-check.md) apply to it.

## The joint (used 18 times)
Every joint is the same module. This is the joint since 2026-12-13; v1's is at the end of this section.
- **The servo** drops into the parent link from the horn side and rests on two **tab ledges**.
  - Two M3 × 6 at diagonally opposite corners self-tap into 2.8 mm printed holes.
  - The other two holes are spares: a stripped hole has a neighbour.
- **A printed horn** (orange, 100 % infill) pushes onto the servo's 25T spline.
  - It is a block 4.8 mm tall with two flat sides 11 mm apart and round ends (R 8.5), with the 25-tooth socket inside. The socket's roof rests on the shaft's end.
  - Four small crush ribs on its flats take up the slack in the link's slot.
  - It prints socket up, without supports.
  - The spline gauge picks the socket's size for your printer (below).
- **The child link is a U.** Its horn arm is v1's arm with a skirt underneath, and a slot through the skirt in the horn's shape, open on one side.
  - The link slides on sideways, and the horn rides into the slot.
  - The tibia's slot runs at 45° to its length (since 2026-12-15), so it prints open upward.
  - One M3 × 6 through the arm into the servo shaft clamps the arm and the horn down onto the spline. Its head sits in a counterbore, and it reaches 3.4 mm into the shaft.
  - The flats carry the torque.
- **The other arm turns on a printed shoulder pin** (Ø8 shaft, grease it).
  - The pin goes through the arm and presses 4.5 mm into a socket in the parent. Three crush ribs grip it, and it bottoms on the socket's floor, which leaves the arm 0.3 mm of play under the flange.
  - To take it out, drive an M3 a few turns into its 2.8 mm centre hole and pull.
  - Holes that print lying down have 45° teardrop roofs: the coxa link's socket for the femur pin, and (since 2026-12-15) the femur's and tibia's pin and horn-screw holes.
- **The horn locates the child along its axis**, so the pin only carries side load.
- **The servo holds only by its tabs**, with open sides: air reaches the case, which PLA needs (see the heat section of the [reality check](reality-check.md)).
- **Why the horn is a separate part.** A spline moulded into the link would be simpler, but the link could never go on.
  - Its pivot arm sits 1 mm under the parent's pivot plate, so the link can't lift the 4 mm it would need to drop onto the spline.
  - The body's coxa joints are worse: the top plate's window and the one bottom plate shared by six legs leave no order that works.
  - Sliding sideways onto a horn needs no lift.
- **Strength:**
  - **The printed spline** sees about 12 MPa of shear at 1.2 N·m, the servo's stall, so it has a safety factor of about 2, like the servos' own plastic horns. A hard fall could strip one; spares are cheap and quick to print.
  - **The pin's root** is stronger than v1's: 4.5 mm in a socket instead of 1 mm in a counterbore.
  - **The servo** needs no more than 2 screws: its tabs rest on the ledges, and at stall each screw carries about 25 N.
- **Centring.** The horn goes onto the spline in 7.2° steps: 25 teeth, and it can face either way. The firmware trims the last ±3.6°.
- **Mass.** The printed parts of a leg (links and badges) are 80.8 g (80.1 g before the print changes of 2026-12-15), 1.8 g over the 79 g cap that Blade's finalizing set, plus 2.7 g of horns. But each leg loses about 30 g of metal (three aluminium horns, 16 screws and 11 inserts), so it is about 25 g lighter in all, and the robot roughly 150 g lighter.

**v1's joint (2026-12-11 to 13):**
- **Servo:** 4 × M3 × 6 through the tabs into inserts.
- **Horn:** one arm screwed to a 25T aluminium disc horn with 4 × M3 × 8 and threadlocker.
- **Pin:** clamped by an M3 × 10 into a 5 mm insert in a 1 mm counterbore, and fitted last.

## The final design: Blade (2026-12-13)
The founder picked Blade out of three looks (Blade, Carapace, Mech), all built on v1's functional CAD: "lets go with blade, we won't have a screen on the top". Every joint member was v1's: the arms round the horns and pins, the ledges, holes and keep-outs. Later that day the joints changed to printed horns and press-fit pins ([The joint](#the-joint-used-18-times)), and the checks below were run again on them.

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

**Checks on the final** (2026-12-13, run again after the joint change, after the print changes of 2026-12-15 and after the coxa's flat side the same day):
- **Function** (every part against v1's functional features: joint members, ledges, holes, keep-outs, the foot sphere, the deck grid under every board): **0 failures**.
  - The joint change differs from v1 in three places on purpose: the horn arm's skirt and slot, the self-tapped tab holes and the pin sockets.
  - Those are checked against the new joint's own geometry instead.
  - The new horns and the skirts stay inside v1's disc-horn envelope, so nothing new can reach a parent.
- **Assembly** (new with the joint change; the link alone before its pin and screw): **0 failures**. Each link slides onto its horn along its slot, the last 22 mm, without touching its parent, the servos, the pins or the horn:
  - all six coxa links, the femur and the tibia (along its 45° slot since 2026-12-15), at the standing pose and the model pose;
  - a whole leg built on the bench, sliding onto its coxa horn, on all six legs;
  - a femur carrying its tibia.
- **Interference:** one leg through its 12 poses and neighbouring legs, 0 overlaps. The whole robot in 8 states (stand, sit, both tripods, neighbours converging, wave, every coxa at −35° and +35°): 0 overlaps.
- **Electronics:** at least 10.7 mm of headroom under the shell, and 2 mm clear beside every board.
- **Legs can't meet the body sooner than on v1**, so v1's joint limits below stay safe:
  - everything a leg can reach of the shell lies inside v1's dome, with at least 0.3 mm to spare;
  - the deck lies inside v1's deck.
- **Mass and time:** 867 g on the robot (890 g printed, 78 prints), and about 43.8 h of printing (v1 42 h). This is the model estimate, which counts no supports, so it can't show what the print changes of 2026-12-15 saved ([below](#printing-the-legs-with-almost-no-supports-2026-12-15)).
  - The print changes added 3 g (864 g on the robot, 887 g printed and 43.7 h before them).
  - Before the joint change it was 837 g (850 g printed, 57 prints) and 41.8 h.
  - The extra 27 g is the 18 horns (16 g) and the skirts.
  - The metal that went out weighs several times that (see [The joint](#the-joint-used-18-times)).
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

## Printing the legs with almost no supports (2026-12-15)
The founder asked for the least support and less filament, mostly in the legs, keeping Blade as it is. So the leg links changed for printing only: their looks, joints and interfaces are Blade's.

**What changed:**
- **Femur: no supports.** It prints upside down, its top face on the bed.
  - The lower bridge then prints as a roof over the tibia servo's bay, in two bridges: the rail strip first, across the two ledges, then the rest 0.8 mm higher, from the slab across to that strip (21 mm). Its blade slot stops 1.2 mm short of the bay, so from outside it looks the same.
  - The slab closes both bridges' gaps (a box section), and the knee-end rails come flush with the bridges.
  - The arms' top edges run level to the hip, leaving the cuff on a 45° facet. The skirt gets a keel down to the bed, and every hole across the femur a teardrop.
- **Tibia: no supports.** It lies flat on its inner (−z) face, so everything that would hang is on that hidden face.
  - The knee cuffs are cut flush with that face, with a 45° facet at the back.
  - The horn slot runs at 45° to the tibia's length, so it opens upward and its flats print as 45° faces. At the standing pose the tibia still slides on clear of the femur; with the slot straight up, it would hit the femur 18 mm out.
  - The skirt gets a keel down to the bed, and the holes get teardrops.
  - The spike's underside is a V-ridge with its sides 33° off the bed (Bambu supports anything under 30°). The ridge rises from the bed at the fork to the foot ball's lowest point, so the ball grows off its end.
- **Coxa: a few supports, from the build plate only.** It prints upside down, the horn arm's top face on the bed.
  - The horn arm, its skirt and slot, and the web grow off the bed. The cradle's column and short ledge come down to the bed with them, and the femur pin's socket gets its teardrop.
  - The horn screw's counterbore opens on the bed, so the print file adds a one-layer skin over the screw hole at its floor. The floor then prints as a bridge, and the screw pokes through the skin.
  - The pivot arm, the lower tab ledge and the slab still need tree supports (3.6 g). One piece can't do without them: the yoke and the cradle are clevises on crossed axes.
  - **One flat side** (later on 2026-12-15, the founder's ask). The web's side face, the column and the tab ledges share one plane, and both arms now end flush with it. Before, they stood 4.15 and 2.15 mm proud of it as two faceted knuckles, because v1's arms (24 and 20 mm wide) were already wider than the web on that side.
    - The arms keep their width, so each leans a little toward the femur's pin side. The weakest straight cut across either arm is now 25.5 and 21.8 mm, against 25.3 and 21.5 before (v1: 24 and 20).
    - Each arm's edge meets the web where the web's corner facet starts, so the facet runs on unbroken. Above the column, the web's other corner on that face is square now, where its facet left a small notch.

**Strength:**
- Every link keeps at least v1's sections along its length (area and both second moments).
- All three keep their long axis in the layers, as before, so the bending along them still runs along the layers.
- **The tibia keeps everything its FEA solved.** Its V-ridge is deep enough to hold the old octagon whole (3.15 mm under it at x 71, 2.9 at x 82, 1.85 at the foot), and the beam's root keeps the octagon too.
  - So at every x the beam has at least the FEA's section. In the spike that means 7-10 % more area, 27-36 % more stiffness in the leg plane and 4-7 % more sideways. The fork is the FEA's.
  - The FEA table above therefore still holds: its peaks are in the fork, and the beam is at least as stiff.
  - One local cost: from x 67 to 71, the beam's own bending stress at the ridge is up to 9 % higher than at the octagon's flat face, because a V's apex sits further out. It stays under half the part's peak.

**Checks:** all passed again: function, assembly (the tibia along its 45° slot), one leg in 12 poses, neighbouring legs and the whole robot in 8 states. They passed again after the coxa's flat side (every coxa at −35° and +35° too).

**Filament and time** (Bambu Studio, A1, 0.20 mm Standard, PLA Basic, the print guide's walls and infill, bridges not supported):

| Link | Third push, tree supports | Now |
|---|---|---|
| coxa | 26.5 g (3.8 g of it support), 68 min | 26.6 g (3.6 g of it support, from the plate), 67 min |
| femur | 41.4 g (6.9 g), 109 min | 36.8 g, no supports, 69 min |
| tibia | 28.7 g (5.6 g), 84 min | 25.4 g, no supports, 53 min |
| **a leg** | **96.6 g, 4.4 h** | **88.7 g, 3.2 h** |

- Six legs use about 48 g less filament and print 7.2 h faster. On Bambu's default settings, which support every bridge, the third push's links took 102.3 g and 4.8 h a leg.
  - The coxa's flat side added 0.2 g of support and a minute (26.3 g and 66 min before): the slicer routes its trees differently, though the area that needs support is 1 % smaller.
- **The links themselves got heavier:** sliced without supports, a leg's three links weigh 85.1 g, against 80.3 g. The keels, roofs, slab and the tibia's ridge replace the supports. The model estimate below gives the robot 867 g (864 g before).

**Not done; the founder's call:**
- **3 walls instead of 4** on the coxa and femur: 7.4 g and 4 min less a leg (44 g a robot), but their walls would be thinner than v1's.
- **A two-piece coxa** would print with no supports at all: a separate pivot arm on a sliding dovetail, locked by the horn and the pin (no screws).
- **Lightening windows** don't pay in FDM: each adds perimeters, so a femur would lose only about 0.7 g.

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
| **spline_gauge** | 1 | flat, socket up, no supports, ~15 min | **Print this first** (below); 100 % infill |
| fit_coupon | 1 | flat, no supports, ~20 min | optional (below) |
| coxa_link | 6 | upside down, the horn arm's top face on the bed; tree supports from the build plate only, under the pivot arm, the lower tab ledge and the slab | 4 walls, 25 % gyroid |
| femur_link | 6 | upside down, its top face on the bed; no supports | 4 walls, 25 % gyroid |
| tibia_link | 6 | flat, its inner (−z) face on the bed; no supports | 3 walls, 20 % gyroid |
| spline_horn (size 3, or the gauge's pick) | 18 + 2 | socket up, no supports | 100 % infill, orange |
| pivot_pin | 18 + 2 | flange down, no supports | 100 % infill, orange |
| joint_badge | 12 | flat, no supports | orange; two per leg |
| top_plate | 1 | flat, its deck pillars up | 3 walls, 15 % |
| bottom_plate | 1 | flat, its pillars up | 3 walls, 15 % |
| deck | 1 | flat, the shell blocks up | 3 walls, 15 % |
| fairing | 2 | standing on its bottom edge, pegs up, with a brim | |
| shell | 1 | upside down, the table on the bed; no supports | 3 walls, 10 %, 0.2-0.28 mm layers |

**No support goes in the horn slots.** For the coxa's supports, tick "Don't support bridges" and set "Max bridge length" to 80 mm: the A1's presets support every bridge otherwise. Then scrape the lower tab ledge's face toward the servo smooth: the servo's end slides 0.25 mm over it. The coxa's horn screw pokes through a one-layer print skin at the bottom of its counterbore.

**Material:** PLA Basic for the legs, horns and pins (matte PLA is more brittle); matte is fine elsewhere.

**Filament:** 890 g printed by the model estimate, before supports. Sliced, a leg's links take 89 g with the coxa's supports ([above](#printing-the-legs-with-almost-no-supports-2026-12-15)). By colour:
- light grey, about 0.6 kg (the legs and shell);
- black, about 0.25 kg (the plates, deck and fairings);
- orange, about 35 g (the horns, pins and badges).

**Print time:** about 40 h on the A1 at standard settings (Bambu Studio's times for the leg links, the model estimate for the rest). The legs are the critical path, so print in this order:
1. **spline_gauge** (15 min), to pick the horns' size. The fit coupon is optional.
2. **One full leg** (coxa, femur, tibia, 3 horns, 3 pins and 2 badges, ~4.5 h). Build it, and run it on the bench with the servo tester.
3. **The other five legs** (~22 h), two or three parts per plate.
4. **Plates, deck and fairings** (~8 h; 0.28 mm layers are fine).
5. **Shell** (~5 h), last: the robot walks without it.

## The spline gauge (print first) and the fit coupon
**The spline gauge** picks the printed horns' size. A printed spline's grip depends on the printer more than any other fit here.
- It is five horns on a strip, with dots beside each giving its size. They are sizes 1 to 5, from 0.2 mm tighter than the design to 0.2 mm looser in the socket. Size 3 is the design's.
- Push each onto a servo's spline with your thumb, still on the strip.
- Keep the tightest size that goes all the way on without rocking.
- Print 20 of that size: `spline_horn_size3_x20`, or the matching file in `horn_sizes/`.
- On our Bambu A1, size 3 was the best fit (2026-12-13), so the design's size stands.

**The fit coupon** is optional now: the founder's first coupon passed its inserts and the servo's fit (2026-12-13), and he skipped the rest. The new coupon has:
- the servo frame, with the self-tapped tab holes;
- the pivot arm and a pin pressed into its ribbed socket;
- the badge boss.

The 25T disc horn's recess is gone with the metal horns.

**Inserts:** only the body takes them now (11). Measure their outside diameter before printing the plates: the holes are 4.2 mm, for inserts of 4.6-5 mm.

## Hardware per robot

| Item | Qty | Where |
|---|---|---|
| M3 heat-set inserts, 5 mm | 6 + 3 | plate pillars; three of the six deck pillars |
| M3 heat-set inserts, 4 mm | 2 | shell screws, set sideways into two of the deck's four blocks |
| M3 × 6 | 36 + 18 | servo tabs, 2 per servo, self-tapped; one horn screw per joint (the servo's own works if it's M3 × 6) |
| M3 × 8 | 3 + 2 | the deck onto three of its pillars, (30, 0) and (−16, ±30), heads in 0.7 mm counterbores; the shell, at 45° and 225° |
| M3 × 10 | 6 | top plate onto the body pillars |
| Grease | a little | on each pivot pin's shaft |
| Velcro strap | 2 | the battery, under the bottom plate |
| Zip ties | ~30 | electronics on the deck grid, cables along the legs |

**Total: 47 screws and 11 inserts, plus the 18 horn screws.** v1 took 178 screws, 106 inserts and 18 aluminium horns. No threadlocker is needed: the horn screws go into the servos' metal shafts, so a drop is optional.

## Assembly order
Every joint goes together the same way: servo in, centre it, horn on, link slides on, pin pressed in, horn screw. The CAD checks that each link slides on at the standing pose, and that a finished leg slides onto its coxa horn as one piece (above).

1. **Set the 11 inserts** with a soldering iron (about 220 °C for PLA), straight and flush:
   - 6 in the bottom plate's pillars;
   - 3 in the top plate's deck pillars: the one at (30, 0) and the two at (−16, ±30);
   - 2 sideways in the deck's blocks at 45° and 225°.
2. **Centre all 18 servos** with the servo tester (1500 µs) before fitting any horn. Screen them while you're at it ([bench tests](reality-check.md#bench-tests-what-no-simulation-can-settle)).
3. **Legs, on the bench.**
   - The femur servo goes into the coxa link's cradle, and the tibia servo into the femur link's. Drop each in from the horn side, then drive 2 × M3 × 6 through diagonally opposite tab holes. They cut their own thread, so stop when snug.
   - **Horns at the standing pose:** femur up 30°, tibia hanging straight down.
     - Hold the link in that pose beside its servo, and push the horn onto the spline all the way, its flat sides lined up with the link's slot.
     - The flats can only point in 7.2° steps, so take the closest. The firmware trims the rest.
   - **The femur link** (with its tibia servo already in it) comes down onto its horn from its top side, along its slot.
   - **The tibia** comes in from below and toward the body's side, and slides up and outward at 45° along its slot onto its horn. A third-push tibia slides along its own length toward the knee.
   - **Each pin:**
     - grease its shaft;
     - push it through the link's pivot arm (the arm opposite the horn);
     - press it into the parent's socket until it bottoms. A small clamp helps.
   - **Horn screw:** an M3 × 6 through the horn arm into the servo shaft.
   - Press an orange badge over the round boss on each femur's and tibia's horn face. The horn screws stay reachable through it.
4. **Body.**
   - Coxa servos into the top plate's windows (2 × M3 × 6 each).
   - Top plate onto the bottom plate's pillars (6 × M3 × 10 from above).
   - Coxa horns on, with each slot's direction pointing straight out from the body (coxa 0).
   - **Each finished leg** slides in along its coxa link's length, from outside, onto its coxa horn.
   - Its pin goes up from below, through the coxa link's bottom arm into the bottom plate's socket.
   - Then its horn screw goes in from above, before the deck goes on.
5. **Battery** strapped under the bottom plate.
6. **Electronics** on the deck:
   - the bucks on edge in the middle;
   - the PCA9685s on the left and right;
   - the ESP32-S3 at the left side, the receiver at the right, the MP1584 beside the receiver.
   - Stand a fairing on the top plate between the front legs, and one between the rear legs, their tabs inward.
   - Then lower the deck onto the top plate's pillars, so each fairing's two pegs go up into the deck's grid holes at (±70, ±10). Fix it with 3 × M3 × 8 at (30, 0) and (−16, ±30). The other three holes are spares.
   - The deck traps the fairings: no screw or glue. They come out when the deck lifts off.
7. **Shell** over the deck: 2 radial M3 × 8 through the skirt into the deck's blocks at 45° and 225°. Its foot locates it all round.

**Taking a joint apart:** take out the horn screw, then the pin (drive an M3 a few turns into its centre hole and pull), and slide the link back off its horn.

## Firmware numbers
- **IK:** coxa 45, femur 80, tibia 140 (mm).
- **Leg plane:** the femur axis sits 15 mm below the coxa horn face. The foot lies on the plane through the coxa axis.
- **Mounts** (body frame, mm, outward angle): LF (60, 45, 45°), LM (0, 65, 90°), LR (−60, 45, 135°), and the mirror images.
- **Standing pose:** femur +30°, tibia −119.7°.
- **Horn trims:** the printed horns go on in 7.2° steps, so each joint's centre needs a trim of up to ±3.6°, measured once per joint after assembly.
- **All six legs are identical parts**, so servo directions are the same on every leg. The right side's coxa angles mirror in software.
- Respect the joint limits above and the 40° neighbour rule.

Related: [BOM](bom.md) · [reality check](reality-check.md) · [simulation](simulation.md) · [hexapod-budget](hexapod-budget.md)
