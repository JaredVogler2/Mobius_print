# Sector rig (stage 02, gate G2) — PROTOTYPE

A full-scale slice of the real machine. Print it after the coupons and before the full set.
With v0.4.0 (DIGITAL PROTOTYPE), wait for v0.4.1: its fixes change the ring's teeth and the
tower notch, both part of this rig.

![rig](../output/renders/rig.png)

## What it is

- `rig_ring`: a 150° sector of the production track ring, with real bevel teeth, the real V
  rim and bearer lip, and four real tenon slots.
- `rig_stand`: the production stand cropped at x = −24 mm. It keeps the bottom post with the
  catcher, the right roller fork and the complete crank tower with its notch.
- Production parts, unchanged:
  - band segments 11, 12 and 01, with three tusk keys;
  - one V roller and its pin;
  - pinion, sleeve, crankshaft, knob, shaft cross pin, crank hood, cap pin.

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
| Bevel | 16 : 80, module 1.5, cone distance 61.19, pitch cones 11.31° / 78.69° |
| Bearer | pinion cone on its pitch cone at cone distance 61.5–63.6; ring lip 62.1–63.2 |
| Crank bearings | spigot Ø9.6 in Ø10.0 (cheek), journal Ø10 in Ø10.4 (tower) |
| Crank end float | −0.15 / +0.30 |
| Roller | V wheel r 12, on a Ø2.5 pin |
| Tenon | 7 × 3 in a 7.2 × 3.2 slot; key 2.8 high, 2.6 → 3.4 wide, 11 long |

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
3. Hold the ring and rock the crank: note the free play in degrees (design about 1° at the
   crank). Push and pull the knob along the shaft, about 0.45 mm in all: it must not change
   the feel of the mesh. Push it sideways and up and down: note any rattle.
4. 50 slow cycles each way. Stop at any binding, clicking or crack.
5. Pull the cap pin, slide the hood out and withdraw the crank, then reinsert it. Push out
   one key by its thin end, then remove and refit a segment. Both must work without forcing.
6. Fill in `calibration/measurements.yaml`.

Digital checks on the rig assembly (`ouroboros validate`, "rig sweep"): no collision and no
penetration at the running fits over the full travel.
