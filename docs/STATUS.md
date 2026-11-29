# Status

**Release label: DIGITAL PROTOTYPE (version 0.4.2), kept by the fourth independent review.**
Never printed. v0.4.2 answers the third review's findings and its full validation passes every
digital check (37 of 37, `VALIDATION_RESULTS.md`). The fourth review found that the hood key,
which replaced the cap pin, does not hold the hood as modelled (U1: the hood's moment about the
crank axis was never balanced; it relies on friction even at rest) and cannot be pushed home and
pulled out as documented (U2) (`reviews/REVIEW_v0.4.2.md`, `FINAL_REPORT.md`, last section).
Every fit is an assumed baseline until the owner's coupon and rig measurements (gates G2, G5).
Print the coupons now; the rig's hood-key checks and the full set wait for the fix.

| Gate | Meaning | State | Evidence |
|---|---|---|---|
| G1 | mathematical target, selected transmission, DOF/closure | **passed (digital)** | `ARCHITECTURE.md`, `tests/test_kinematics.py` |
| G2 | coupons + sector rig pass digital checks; owner fit test | **digital part passed; physical part PENDING OWNER** | `calibration/`, `output/rig/`, `calibration/MEASUREMENT_SHEET.md` |
| G3 | complete assembly valid over the full repeat cycle, including the tolerance extremes | **not passed**: with the hood held where it is drawn, the full-cycle sweep, 32 tolerance cases and the exact mesh at 34 crank extremes clean; seating, notch, catcher, surface, housing, and segment margins met and the complete test suite passes (101 tests with `--runslow`); but the hood's hold is not supported (fourth review, U1) | `VALIDATION_RESULTS.md`, `FINAL_REPORT.md` |
| G4 | printable release, parts = BOM | **files and BOM complete; not released for the full print (fourth review: U1, U2)** | `output/release/manifest.json`, `BOM.csv`, `PRINT_GUIDE.md` |
| G5 | physical commissioning | **PENDING OWNER** | `COMMISSIONING.md`, `PHYSICAL_TEST_LOG.md` |

## Stage log

| Stage | Outcome |
|---|---|
| 01 Architecture | Five candidates compared with real volumes. The pivoting-vane ring (C) was fully prototyped in CAD and verified, then set aside when the owner asked for the knot shape; the knot-band rotor (E) was selected. |
| 02 Calibration + rig | 9 coupons and a 17-part sector rig (crops of production parts + production parts) exported; rig sweep clean. Waiting for prints. |
| 03 Drive + ring | Bevel 16:80 on spherical-involute solids, track ring with V rim and bearer lip, tusk-tenon carrier, crank train with spigot and journal bearings. |
| 04 Sculpture + stand | 60-slat knot band in 12 segments, each on two seat pads and a V rib; round plinth, A-frame legs with two V-roller forks, bottom post with catcher, crank tower with a rear V-mouth, asymmetric notch and a hood clamped by a wedge key. |
| 05 Verification + animation | Full-cycle sweep at 2° of crank (900 poses) with the rotor at rest and the rollers back in their fits; exact mesh at 34 crank extremes of a three-body crank model with every clearance 0.05 mm larger; zone and housing gates at the same poses; 32 tolerance cases; every assembly step walked on the meshes; renders and a 144-frame looped animation from CAD transforms. |
| 06 Print release | 24 unique parts (37 in all) as oriented watertight STL + canonical STEP, assembly STEP, manifest with hashes, BOM, plate layouts. Support-free printability and wall thickness measured on every STL. |
| 07 Commissioning | Plan, measurement templates and failure-to-fix table written; updated for the owner's printer. No physical data exists. |
| 08 Independent review | v0.3.0 reviewed and downgraded (C1, M1–M5), fixed in v0.4.0; v0.4.0 reviewed (N1–N10: open margins), closed in v0.4.1; v0.4.1 reviewed (T1–T3 major, T4–T10 minor), answered in v0.4.2; v0.4.2 reviewed: T1 not closed, U1 and U2 major (hood key), U3–U9 minor. See `FINAL_REPORT.md` and `reviews/`. |

## What is measured, simulated, assumed

| Kind | Items |
|---|---|
| **Measured physically** | nothing yet |
| **Simulated on the CAD solids / exported meshes** | gear mesh interference (root lands included), backlash and tip clearance at nominal and at every crank tolerance extreme; bearer contact; rotor rest pose (rollers back in their fits) and its gaps to the notch and the catcher; joint interference; clearances by contact surface over the cycle and at the envelope crank poses; the pinion against its housing at the same poses; band joints with segments at their seat tolerance in yaw and tilt; envelope; orientation error; mesh watertightness; nine assembly paths; layer-on-layer support, steep-overhang regions and wall thickness of every STL |
| **Model-based analysis** | rotor seating (quasi-static LP, one assumed μ for rollers and teeth, tooth friction along the profile); crank extremes (LP over linearised gaps of three bodies, 34 directions); segment location (seat tolerance in yaw and tilt); hood key (the wedge's statics, the hood on two pads in their friction cones, knob force in every direction) |
| **Estimated** | mass (volume × 1.24 g/cm³ × per-part solidity: ≈ 438 g), hand torque (assumed μ), tooth strength (assumed 20 MPa), tipping push (2.0 N at the top) |
| **Assumed** | all fit clearances (`config.Fits`), the push on the hood key (30 N, about 3 kg) and its friction (0.2–0.4), PLA+ density, friction coefficients |

## Owner's setup (as reported)

ELEGOO Centauri Carbon 2 Combo (256 × 256 × 256 mm), ELEGOO PLA+ white for the sculpture. The
black PETG is not used. Printer-specific notes: `PRINT_GUIDE.md`.

## Exact measurements needed from the owner

1. Nozzle (stock 0.4 mm?) and the PLA+ profile you will use for every part.
2. Coupon results (`calibration/measurements.yaml`): best hole clearance (vertical and
   horizontal), best tenon slot, tightest hex bore, roller pin and roller in the fork coupon,
   the rim rolling in the roller (reprint the fork coupon if you printed an earlier version's:
   v0.4.2 has a larger roller and a D-shaped pin hole).
3. Rig results:
   - does the ring sector turn freely both ways;
   - backlash at the crank, at four ring positions 30° apart;
   - does pushing and pulling the knob change the mesh;
   - is the rim clear of the notch;
   - with the hood key pushed home (about 3 kg): does the hood move at all, and how far does
     the key stand proud of the hood;
   - does a segment move with its key in, and are its joints even;
   - handle force;
   - any tooth marks after 50 slow cycles.

## Open risks

See the risk register in `ARCHITECTURE.md` §5 and `FINAL_REPORT.md`, "Unresolved risks".
