# Status

**Release label: PRINT-READY PROVISIONAL (version 0.4.4, sixth independent review, snapshot
`e6bbac4`).** Never printed. The fifth independent review granted the label to v0.4.3; v0.4.4
fixes its minor findings, passes its full validation (37 of 37) and the complete test suite
(111 passed), and the sixth (focused) review confirmed that the label carries over, with six
minor findings (W1–W6, `reviews/REVIEW_v0.4.4.md`). Every fit is an assumed baseline until the
owner's coupon and rig measurements (gates G2, G5).
- **Print the coupons now.** Their results set the real fits.
- **Then the sector rig, then the full set.** On the rig the hood key's head height is a
  reading that chooses a `key_fit` reprint, not a pass/fail figure (D63).
- **Open for the regeneration with the coupons' fits:** W1, W2, W5 (`FINAL_REPORT.md`, last
  section).

| Gate | Meaning | State | Evidence |
|---|---|---|---|
| G1 | mathematical target, selected transmission, DOF/closure | **passed (digital)** | `ARCHITECTURE.md`, `tests/test_kinematics.py` |
| G2 | coupons + sector rig pass digital checks; owner fit test | **digital part passed; physical part PENDING OWNER** | `calibration/`, `output/rig/`, `calibration/MEASUREMENT_SHEET.md` |
| G3 | complete assembly valid over the full repeat cycle, including the tolerance extremes | **passed (digital)**: full-cycle sweep, 32 tolerance cases and the exact mesh at 56 crank extremes clean; seating, notch, catcher, surface, housing, hood and segment margins met | `VALIDATION_RESULTS.md`, `FINAL_REPORT.md` |
| G4 | printable release, parts = BOM | **PRINT-READY PROVISIONAL** (fifth review): files, BOM and guides complete; fits assumed | `output/release/manifest.json`, `BOM.csv`, `PRINT_GUIDE.md` |
| G5 | physical commissioning | **PENDING OWNER** | `COMMISSIONING.md`, `PHYSICAL_TEST_LOG.md` |

## Stage log

| Stage | Outcome |
|---|---|
| 01 Architecture | Five candidates compared with real volumes. The pivoting-vane ring (C) was fully prototyped in CAD and verified, then set aside when the owner asked for the knot shape; the knot-band rotor (E) was selected. |
| 02 Calibration + rig | 9 coupons and a 17-part sector rig (crops of production parts + production parts) exported; rig sweep clean. Waiting for prints. |
| 03 Drive + ring | Bevel 16:80 on spherical-involute solids, track ring with V rim and bearer lip, tusk-tenon carrier, crank train with spigot and journal bearings. |
| 04 Sculpture + stand | 60-slat knot band in 12 segments, each on two seat pads and a V rib; round plinth, A-frame legs with two V-roller forks, bottom post with catcher, crank tower with a rear V-mouth, asymmetric notch and a hood clamped by a wedge key that bears on the stand. |
| 05 Verification + animation | Full-cycle sweep at 2° of crank (900 poses) with the rotor at rest and the rollers back in their fits; exact mesh at 54 crank extremes of a three-body crank model (the hood anywhere in its axial play) with every clearance 0.05 mm larger, directions refined to 5° round the least play; zone and housing gates; 32 tolerance cases; every assembly step walked on the meshes; renders and a 144-frame looped animation from CAD transforms. |
| 06 Print release | 24 unique parts (37 in all) as oriented watertight STL + canonical STEP, assembly STEP, manifest with hashes, BOM, plate layouts. Support-free printability and wall thickness measured on every STL; knife edges checked against the bearing faces. |
| 07 Commissioning | Plan, measurement templates and failure-to-fix table written, with pass criteria for the hood key (head height, pull-out) and the band joints. No physical data exists. |
| 08 Independent review | v0.3.0 reviewed and downgraded (C1, M1–M5), fixed in v0.4.0; v0.4.0 reviewed (N1–N10), closed in v0.4.1; v0.4.1 reviewed (T1–T10), answered in v0.4.2; v0.4.2 reviewed (U1, U2 major; U3–U9 minor), answered in v0.4.3; v0.4.3 reviewed: PRINT-READY PROVISIONAL, minor V1–V7, fixed in v0.4.4; v0.4.4 re-reviewed (focused): PRINT-READY PROVISIONAL carries over, minor W1–W6. See `FINAL_REPORT.md` and `reviews/`. |

## What is measured, simulated, assumed

| Kind | Items |
|---|---|
| **Measured physically** | nothing yet |
| **Simulated on the CAD solids / exported meshes** | gear mesh interference (root lands included), backlash and tip clearance at nominal and at every crank tolerance extreme; bearer contact; rotor rest pose (rollers back in their fits) and its gaps to the notch and the catcher; joint interference; clearances by contact surface over the cycle and at the envelope crank poses; the pinion against its housing at the same poses; band joints with segments at their seat tolerance in yaw and tilt; envelope; orientation error; mesh watertightness; nine assembly paths; layer-on-layer support, steep-overhang regions and wall thickness of every STL |
| **Model-based analysis** | rotor seating (quasi-static LP, one assumed μ for rollers and teeth, tooth friction along the profile); crank extremes (LP over linearised gaps of three bodies and the hood's axial play, 54 directions); segment location (seat tolerance in yaw and tilt); hood and key (complete rigid-body statics with friction, knob force in every direction; free play without preload); the key's stroke (compliance estimate) |
| **Estimated** | mass (volume × 1.24 g/cm³ × per-part solidity: ≈ 443 g), hand torque (assumed μ), tooth strength (assumed 20 MPa), tipping push (2.0 N at the top), the key's stroke and pull-out force |
| **Assumed** | all fit clearances (`config.Fits`), the push on the hood key (30 N, about 3 kg) and its friction (0.2–0.4), PLA+ density and stiffness, friction coefficients |

## Owner's setup (as reported)

ELEGOO Centauri Carbon 2 Combo (256 × 256 × 256 mm), ELEGOO PLA+ white for the sculpture. The
black PETG is not used. Printer-specific notes: `PRINT_GUIDE.md`.

## Exact measurements needed from the owner

1. Nozzle (stock 0.4 mm?) and the PLA+ profile you will use for every part.
2. Coupon results (`calibration/measurements.yaml`): best hole clearance (vertical and
   horizontal), best tenon slot, tightest hex bore, roller pin and roller in the fork coupon,
   the rim rolling in the roller (reprint the fork coupon if you printed one before v0.4.2).
3. Rig results:
   - does the ring sector turn freely both ways;
   - backlash at the crank, at four ring positions 30° apart;
   - does pushing and pulling the knob change the mesh;
   - is the rim clear of the notch;
   - with the hood key pushed home (about 3 kg): how far its head's underside stands above
     the roof (models about 3–10 mm; a reading), does the hood move under 0.5 kg, and does the
     key pull out;
   - does a segment move with its key in, and its two joints with feeler gauges;
   - handle force;
   - any tooth marks after 50 slow cycles.

## Open risks

See the risk register in `ARCHITECTURE.md` §5 and `FINAL_REPORT.md`, "Unresolved risks".
