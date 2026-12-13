# Rocky (hexapod): print files

These are the final "Blade" design's printable parts. Every STL is already in its print orientation: drop it on the
plate as it comes. The `_xN` in a file's name is how many to print.

**Status (2026-12-13): complete.** All 11 parts are here and final.
- **Second push:** `tibia_link_x6`, `deck_x1` and `shell_x1` were added after their last checks.
- **Moved only:** `coxa_link_x6`, `top_plate_x1` and `bottom_plate_x1` were re-exported so they sit on the bed at z 0, like the rest. Their shape is the same as in the first push, so parts you've already printed or sliced from them are fine.

The design, its checks and the tibia's strength test are in [`docs/hexapod-cad.md`](../../docs/hexapod-cad.md).

## Print order
1. **`fit_coupon_x1` first** (about 20 min, no supports). It checks every fit the legs depend on before you print them:
   - the servo drops into the frame with a little play all round, and its tab holes line up with the inserts;
   - the 25T disc horn centres in its recess;
   - the printed pin turns freely in the arm's hole, with no wobble;
   - an M3 × 10 clamps the pin into a 5 mm insert;
   - an orange joint badge pressed over the round boss needs a firm push and stays on when shaken.

   If anything is tight or loose, say which one before printing the legs: each fit has its own setting in the CAD.
2. **One whole leg:** a coxa, a femur, a tibia, 3 pivot pins and 2 badges. Assemble it and bench-test it.
3. The other five legs.
4. The plates, the deck and the fairings.
5. The shell last.

## Parts

| File | Colour (as designed) | Supports | Settings |
|---|---|---|---|
| `fit_coupon_x1` | any | none | default |
| `coxa_link_x6` | light grey | tree, under the femur servo's cradle | 4 walls, 25 % gyroid |
| `femur_link_x6` | light grey | tree, under the bridges, the slab and the knee end | 4 walls, 25 % gyroid |
| `tibia_link_x6` | light grey | tree, under the struts' 45° faces and the spike | 3 walls, 20 % gyroid |
| `pivot_pin_x20` (18 + 2 spares) | orange | none | 100 % infill |
| `joint_badge_x12` | orange | none | default |
| `top_plate_x1` | black | none | 3 walls, 15 % |
| `bottom_plate_x1` | black | none | 3 walls, 15 % |
| `deck_x1` | black | none | 3 walls, 15 % |
| `fairing_x2` | black | none; add a brim (it stands on its edge) | default |
| `shell_x1` | light grey | none: it prints upside down, and every slot and vent is a self-supporting arch | 3 walls, 10 %, 0.2-0.28 mm layers |

- **Material.** Use PLA Basic, not matte, for the legs and pins: matte PLA is more brittle. Matte is fine for the
  shell, plates, deck, fairings and badges.
- **Colours.** These are the design's colours: light warm grey, black and signal orange. Any colours work.
  - Light warm grey (shell and leg links): about 0.6 kg.
  - Black (plates, deck and fairings): about 0.25 kg.
  - Orange (pins and badges): about 15 g.
- **Layers.** 0.2 mm everywhere unless the table says otherwise. Supports never go inside holes or onto the faces
  the servos and pins sit on.

## Hardware
These are the same as v1's. **Correction:** the servo tabs take 5 mm inserts. This guide's first version said 4 mm.
- **Joints:**
  - M3 × 10 through each pivot pin into a 5 mm insert.
  - 4 × M3 × 6 through each servo's tabs into 5 mm inserts.
  - 4 × M3 × 8 through each horn arm into the 25T disc horn. Use threadlocker.
- **Body:** M3 × 10 from the top plate down into the bottom plate's pillars. M3 × 8 from the deck into the
  standoffs. The deck's screw heads sit in 0.7 mm counterbores.
- **Shell:** four M3 × 8 through the skirt, sideways into the deck's blocks (4 or 5 mm inserts).
- **Fairings and badges:** no hardware. The deck traps the fairings' pegs, and the badges are a press fit.

Rocky has no display: the eye and its retainer are gone, so the GC9A01 and the eye ring's two M3 × 6 are no longer
needed.
