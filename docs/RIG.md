# Sector rig (stage 02, gate G2) — PROTOTYPE

A full-scale slice of the real machine. Print it after the coupons and before the full set.

![rig](../output/renders/rig.png)

## What it is

- `rig_ring` — a 150° sector of the production track ring: real bevel teeth, real V rim,
  four real tenon slots.
- `rig_stand` — the production stand cropped at x = −24 mm: bottom shoe, right shoe, the
  complete crank tower.
- Production parts, unchanged: band segments 11, 12 and 01, three tusk keys, pinion, sleeve,
  crankshaft, knob, shaft pin, crank hood, cap pin.

15 parts. Files and hashes: `output/rig/manifest.json`; assembly:
`output/rig/step/OUROBOROS_rig_assembly.step`.

It exercises every interface of the design: bevel mesh at the real cone geometry, ring rim in
two shoes, crank journal in the tower's V-mouth and hood, tenon / slot / tusk key, segment joints and numbering,
and the tightest clearances in the assembly (band and ring past the tower).

## Key dimensions (mm)

| | |
|---|---|
| Ring sector | 150°, outer radius 63.2, 12.4 thick |
| Bevel | 16 : 80, module 1.5, cone distance 61.19, pitch cones 11.31° / 78.69° |
| Crank axis | 53.4 above the desk, 42.5 behind the band centre |
| Shoe centres above the desk | bottom 20.6, right 37.0 |
| Journal | Ø10 in Ø10.4 |
| Tenon | 7 × 3 in a 7.2 × 3.2 slot; key 3 high, 2.6 → 3.4 wide, 11 long |
| Rig stand footprint | 110 × 172, 71 high |

A dimensioned section through the drive is in `images/fig_drive_section.png`.

## Assembly

Same steps as the full sculpture (`ASSEMBLY.md` §1–3) with three segments. The sector rests
in the bottom and right shoes; hold the free (left) end lightly — the missing left shoe is
the one compromise of a sector.

## Test

1. Crank slowly forwards until the end of the toothed sector approaches the pinion (about
   0.7 crank turn, 25° of ring), then backwards the same amount. The ring must follow the
   crank in both directions without slipping: positive coupling.
2. Hold the ring and rock the crank: note the free play in degrees (design 0.95°). Push
   and pull the crank shaft sideways and up and down: note any rattle of the journal in the
   tower (the hood sets the rear half of the bearing).
3. 50 slow cycles each way. Stop at any binding, clicking or crack.
4. Pull the cap pin, slide the hood out and withdraw the crank; reinsert. Push out one key, remove and refit a
   segment. Both must be possible without forcing.
5. Fill in `calibration/measurements.yaml`.

Digital checks on the rig assembly (`ouroboros validate`, "rig sweep"): no collision and no
penetration at the running fits over the full travel.
