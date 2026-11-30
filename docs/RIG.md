# Sector rig (stage 02, gate G2) — PROTOTYPE

A full-scale slice of the real machine (v0.4.3). Print it after the coupons and before the
full set. Whether it may be printed now is stated in `STATUS.md`.

![rig](../output/renders/rig.png)

## What it is

- `rig_ring`: a 150° sector of the production track ring, with real bevel teeth, the real V
  rim and bearer lip, and four real tenon slots with their V grooves.
- `rig_stand`: the production stand cropped at x = −24 mm. It keeps the bottom post with the
  catcher, the right roller fork and the complete crank tower with its notch.
- Production parts, unchanged:
  - band segments 11, 12 and 01, with three tusk keys;
  - one V roller and its pin;
  - pinion, sleeve, crankshaft, knob, shaft cross pin, crank hood, hood key.

17 parts. Files and hashes: `output/rig/manifest.json`; assembly:
`output/rig/step/OUROBOROS_rig_assembly.step`.

It exercises every interface of the design:
- the bevel mesh at the real cone geometry, and the bearer cone under the ring's lip;
- the rim in a V roller and through the tower notch;
- both crank bearings in the tower's V-mouth and hood, and the crank's end stops;
- tenon, slot and tusk key; segment joints and numbering;
- the tightest clearances in the assembly (band and ring past the tower).

## Key dimensions (mm)

| | |
|---|---|
| Ring sector | 150°, rim radius 61.0–63.0 |
| Bevel | 16 : 80, module 1.5, cone distance 61.19, pitch cones 11.31° / 78.69°, backlash 0.25 (1.2° at the crank); pinion crowned, ring teeth short of both face ends (0.35 heel, 0.25 toe) |
| Bearer | pinion cone on its pitch cone at cone distance 61.45–63.6; ring lip 62.55–63.2 |
| Crank bearings | spigot Ø9.6 in Ø10.0 (cheek), journal Ø10 in Ø10.4 (tower); pinion and sleeve on the hex at 0.05 per flat |
| Crank end float | −0.15 / +0.30 |
| Rim and roller | V rim 4.2 × 2.2 (88°); V wheel r 16 on a Ø2.5 pin in D holes, in from the front |
| Tower notch | 0.75 off the rim's front flank, 1.40 off its rear flank |
| Tenon and seat | 7 × 3 in a 7.2 × 3.5 slot at r 48.6; two seat pads at the joint end of a 12 mm foot, V rib at its far end in a V groove in the ring; key 2.8 high, 2.6 → 3.4 wide, 11 long; joints 1.0 |
| Hood key | 4.8 wide, 5.45 thick, 71 long: a 4.2 mm tail in a narrow channel in the stand, a 1:12 taper over 15.0 mm on a 4 mm band of the hood, a T-head with a Ø1.8 pull hole; pushed home with about 3 kg it drives the hood onto its two seat pads. Head's underside 5.2–8.6 above the roof (model; 4.0–9.8 with print scatter) |

A dimensioned section through the drive is in `images/fig_drive_section.png`.

## Assembly

Same steps as the full sculpture (`ASSEMBLY.md` §1–4), with one roller and three segments.
The sector rests on the right roller and, once the crank is in, on the pinion's bearer.
Steady the free (left) end lightly by hand. The missing left roller is the one compromise of
a sector, so the rig shows fits, mesh and bearer, not the rotor's seating.

## Test

1. Crank slowly forwards until the end of the toothed sector approaches the pinion (about
   0.7 crank turn, 25° of ring), then backwards the same amount. The ring must follow the
   crank in both directions without slipping: positive coupling.
2. Watch the rim in the tower notch: it should not touch either side while the bearer
   carries the ring.
3. Hold the ring and rock the crank: note the free play in degrees (design about 1.2° at the
   crank). Push and pull the knob along the shaft, about 0.45 mm in all: it must not change
   the feel of the mesh. Push it sideways, up and down, and towards the rear and up, a little
   outwards along the crank, with about 0.5 kg (1.2 times the required force, near the model's
   weakest direction, the crank arm pointing forwards and down): note any rattle; the hood must
   not move.
   - **Hood key.** Measure how far the head's underside stands above the roof after the 3 kg
     push and record it; the pull hole must stay above the roof. The models expect about 3–10 mm;
     below 3 mm reprint the key with `crank.key_fit` +0.1, above 10 mm with −0.1. This is an
     action band, not a pass/fail figure, until the key's bending under the preload is settled
     (sixth review, W1/W2). Then pull the key with a paper clip through
     its hole: it must come out with a straight pull (model about 2.5–2.9 kg) and go back.
   - **Mesh depth on the real lip.** The ring's bearer lip prints as about one layer (its
     contact face lies on the 11° pitch cone, `PRINT_GUIDE.md`). Measure the free play at four
     ring positions 30° apart: a spread of more than about 0.3° means the lip's terrace edge
     sets the depth unevenly; print the next ring with 0.08 mm layers over the lip's band.
4. 50 slow cycles each way. Stop at any binding, clicking or crack.
5. Pull the hood key, slide the hood out and withdraw the crank, then reinsert it. Push out
   one key by its thin end, then remove and refit a segment. Both must work without forcing.
   With its key in, a segment must not move at all (its rib and pads are clamped). Measure
   the two joints of the middle segment with feeler gauges: about 1.0 mm each, neither under
   0.6 mm.
6. Fill in `calibration/measurements.yaml`.

Digital checks on the rig assembly (`ouroboros validate`, "rig sweep"): no collision and no
penetration at the running fits over the full travel.
