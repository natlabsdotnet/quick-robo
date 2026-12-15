# Rocky (hexapod): print files

These are the final "Blade" design's printable parts. Every STL is already in its print orientation: drop it on the
plate as it comes. The `_xN` in a file's name is how many to print.

**Status (2026-12-15, fourth push): the legs print with almost no supports.** Same Blade design, same joints. Only the
three leg links changed, for printing:
- **Femur and tibia: no supports.** The femur now prints upside down, and the tibia lies flat on its inner face. On
  both, everything that would hang is now a 45° facet, a teardrop or a short bridge.
- **Coxa: a few tree supports, from the build plate only.** It now prints upside down too. It takes about the same
  filament and time as before (3.6 g of support, was 3.8 g), but none of it goes in the horn slot. A one-piece coxa
  can't do without supports: its two clevises sit on crossed axes.
- **Coxa: one flat side (updated later the same day).** Its two arms used to stick out 4.2 and 2.2 mm past the web's
  side face, as two small faceted wedges. Now they end flush, so the web, the column and the tab ledges make one flat
  face. The arms are just as wide, so just as strong. A coxa from this push's first upload works the same.
- **Nothing to dig out of the horn slots.** The tibia's slot now runs at 45° (step 4 below).
- **Per leg:** 89 g and 3.2 h of printing, supports included. Sliced the same way, the third push's links take 97 g
  and 4.4 h (102 g and 4.8 h on Bambu's defaults, which support every bridge). Six legs save about 48 g and 7 h.
  The links themselves are about 5 g heavier a leg: the keels, roofs and the tibia's ridge that replace the supports.
- **Strength:** every link keeps at least v1's sections. The tibia keeps all of the section its strength study
  solved, and more in the spike.

**Reprint only the leg links, and only if you want the savings.** Links from the third push still fit: the joints
didn't change, so a leg can mix old and new links. Nothing else changed.

**The joints (third push, 2026-12-13).** You have no metal 25T horns, so the joints use printed ones.
- **Printed horns.** Each servo gets a printed horn (orange), with the 25T spline built in. The link slides onto it
  sideways, and one screw clamps the two together.
- **Press-fit pins.** The pivot pins press into ribbed sockets: no screw, no insert.
- **Two screws per servo**, self-tapped into printed holes: no inserts in the legs at all.
- **The whole robot takes 47 screws and 11 inserts**, plus one horn screw per joint. v1 needed 178 screws, 106
  inserts and 18 aluminium horns.

The design and its checks are in [`docs/hexapod-cad.md`](../../docs/hexapod-cad.md).

## Print order
1. **`spline_gauge_x1` first** (about 15 min, no supports). This is the one fit worth testing: how tightly a printed
   spline grips depends on the printer.
   - It holds five horns, sizes 1 to 5; the dots beside each one give its size. Size 1 is the tightest, and size 3
     is the design's.
   - Push each one onto a servo's spline with your thumb, still on the strip.
   - Keep the tightest size that goes all the way on without rocking.
   - Size 3 → print `spline_horn_size3_x20`. Any other size → print that size's file from `horn_sizes/`.
   - On our Bambu A1, size 3 was the best fit (2026-12-13).
2. **`fit_coupon_x1` (optional, about 20 min).** It holds a servo frame with the self-tapped tab holes, a pin socket
   and a badge boss, in case you want to try those fits too.
3. **One whole leg:** a coxa, a femur, a tibia, 3 horns, 3 pins and 2 badges (the three links take about 3 h).
   Assemble it and bench-test it.
4. The other five legs.
5. The plates, the deck and the fairings.
6. The shell last.

## Parts

| File | Colour (as designed) | Supports | Settings |
|---|---|---|---|
| `spline_gauge_x1` | any | none | 100 % infill |
| `fit_coupon_x1` (optional) | any | none | default |
| `coxa_link_x6` | light grey | tree, **on build plate only**, bridges not supported (below): 26.6 g, 67 min | 4 walls, 25 % gyroid |
| `femur_link_x6` | light grey | **none**: 36.8 g, 69 min | 4 walls, 25 % gyroid |
| `tibia_link_x6` | light grey | **none**: 25.4 g, 53 min | 3 walls, 20 % gyroid |
| `spline_horn_size3_x20` (18 + 2 spares) | orange | none: it prints socket up | 100 % infill |
| `pivot_pin_x20` (18 + 2 spares) | orange | none | 100 % infill |
| `joint_badge_x12` | orange | none | default |
| `top_plate_x1` | black | none | 3 walls, 15 % |
| `bottom_plate_x1` | black | none | 3 walls, 15 % |
| `deck_x1` | black | none | 3 walls, 15 % |
| `fairing_x2` | black | none; add a brim (it stands on its edge) | default |
| `shell_x1` | light grey | none: it prints upside down, and every slot and vent is a self-supporting arch | 3 walls, 10 %, 0.2-0.28 mm layers |

`horn_sizes/` holds the horn's other four sizes (1, 2, 4 and 5). Print one of them only if the gauge picks it.

- **Supports, coxa only.** Turn on tree supports with "On build plate only". Under Support, also tick "Don't support
  bridges" and set "Max bridge length" to 80 mm: the A1's presets support every bridge otherwise.
  - The trees hold up the pivot arm, the lower tab ledge and the slab. None go in the horn slot or the holes.
  - When they're off, scrape the lower tab ledge's face toward the servo smooth: the servo's end slides 0.25 mm
    over it.
- **Femur and tibia: leave supports off.** Bambu flags a few slivers (along the bottom edge of the tibia's spike, two
  small web corners and one spot on the femur's skirt), but they print fine without support.
- **The coxa's horn screw hole** has a one-layer skin at the bottom of its counterbore, which prints face down. The
  screw pokes through it.
- **The grams and minutes** in the table are from Bambu Studio on the A1's 0.20 mm Standard preset with PLA Basic,
  supports included.
- **Material.** Use PLA Basic, not matte, for the legs, horns and pins: matte PLA is more brittle. Matte is fine for
  the shell, plates, deck, fairings and badges.
- **Colours.** These are the design's colours: light warm grey, black and signal orange. Any colours work.
  - Light warm grey (shell and leg links): about 0.6 kg.
  - Black (plates, deck and fairings): about 0.25 kg.
  - Orange (horns, pins and badges): about 35 g.
- **Layers.** 0.2 mm everywhere unless the table says otherwise.

## How a joint goes together
1. **Servo in:** drop it into its frame and drive two M3 × 6 through diagonally opposite tab holes. They cut their own
   thread in the printed holes, so stop when snug. The other two holes are spares.
2. **Centre the servo** with the servo tester (1500 µs). The links go on at the standing pose: coxa straight out,
   femur up 30°, tibia hanging straight down.
3. **Horn on:** hold the link at its standing pose beside the servo, and push the horn onto the spline with its flat
   sides lined up with the link's slot. Push it all the way down.
   - It goes on in 7.2° steps (25 teeth, and the horn can face either way), so pick the closest.
   - The firmware trims the last few degrees.
4. **Slide the link on** along its slot. The coxa slides in along its own length from outside, and the femur comes
   down from its top side. The tibia's slot runs at 45° (since the fourth push): hold the tibia below the knee and
   toward the body's side, then slide it up and outward at 45° onto its horn. A third-push tibia slides toward the
   knee along its length.
5. **Pin in:** grease the pin's shaft, push it through the link's pivot arm (the arm opposite the horn) and press
   it into the socket until it bottoms. A small clamp helps.
   - It turns in the arm, and its flange keeps the arm on.
   - To get it out later, drive an M3 a few turns into its centre hole and pull.
6. **Horn screw:** one screw through the horn arm into the servo shaft clamps the arm and the horn down onto the
   spline. On the coxa it first pokes through the thin print skin in its counterbore.
7. **Badges** (femur and tibia only): press one over the round boss on the horn face.

Build each leg on the bench: put the tibia servo in the femur link before the femur goes on. Then slide the finished
leg onto its coxa horn on the body. Its pin goes up from below into the bottom plate, and its horn screw goes in
from above, before the deck. The full order is in
[`docs/hexapod-cad.md`](../../docs/hexapod-cad.md#assembly-order).

## Hardware
- **Joints:**
  - 2 × M3 × 6 per servo (36), self-tapped into its tab holes.
  - 1 horn screw per joint (18), through the horn arm into the servo shaft: an M3 × 6, which reaches 3.4 mm into the
    shaft. The screw from the servo's own bag works if it's an M3 × 6.
  - The pins need no hardware.
- **Body:**
  - 6 × M3 × 10 from the top plate down into the bottom plate's pillars (5 mm inserts).
  - 3 × M3 × 8 from the deck into three of its six standoffs, set in a triangle: the one at (30, 0) and the two at
    (−16, ±30) (5 mm inserts; mm from the body centre). The other three holes are spares.
- **Shell:** 2 × M3 × 8 through the skirt, sideways into the deck's blocks at 45° and 225° (4 mm inserts). They are
  diagonally opposite, and the shell's foot locates it all round.
- **Fairings and badges:** no hardware. The deck traps the fairings' pegs, and the badges are a press fit.
- **Total:**
  - screws: 47 (36 × M3 × 6, 5 × M3 × 8, 6 × M3 × 10), plus the 18 horn screws;
  - inserts: 11 (9 × 5 mm, 2 × 4 mm).

Rocky has no display: the eye and its retainer are gone, so the GC9A01 and the eye ring's two M3 × 6 are no longer
needed.
