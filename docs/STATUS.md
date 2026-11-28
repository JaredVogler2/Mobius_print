# Status

**Release label: DIGITAL PROTOTYPE (version 0.4.0).** Never printed. The latest full validation
is BLOCKED on four checks, and the second independent review left open design margins
(`FINAL_REPORT.md`, "Independent review"). Every fit is an assumed baseline until the owner's
coupon and rig measurements (gates G2, G5). Print the coupons now; the rig and the full set
wait for v0.4.1.

| Gate | Meaning | State | Evidence |
|---|---|---|---|
| G1 | mathematical target, selected transmission, DOF/closure | **passed (digital)** | `ARCHITECTURE.md`, `tests/test_kinematics.py` |
| G2 | coupons + sector rig pass digital checks; owner fit test | **digital part passed; physical part PENDING OWNER** | `calibration/`, `output/rig/`, `calibration/MEASUREMENT_SHEET.md` |
| G3 | complete assembly valid over the full repeat cycle, including the tolerance extremes | **open**: full-cycle sweep clean and exact mesh clean at every extreme; surface margin at full tilt and seating margin open | `VALIDATION_RESULTS.md`, `FINAL_REPORT.md` |
| G4 | printable release, parts = BOM | **files and BOM complete; not released for the full print** | `output/release/manifest.json`, `BOM.csv`, `PRINT_GUIDE.md` |
| G5 | physical commissioning | **PENDING OWNER** | `COMMISSIONING.md`, `PHYSICAL_TEST_LOG.md` |

## Stage log

| Stage | Outcome |
|---|---|
| 01 Architecture | Five candidates compared with real volumes. The pivoting-vane ring (C) was fully prototyped in CAD and verified, then set aside when the owner asked for the knot shape; the knot-band rotor (E) was selected. |
| 02 Calibration + rig | 9 coupons and a 17-part sector rig (crops of production parts + production parts) exported; rig sweep clean. Waiting for prints. |
| 03 Drive + ring | Bevel 16:80 on spherical-involute solids, track ring with V rim and bearer lip, tusk-tenon carrier, crank train with spigot and journal bearings. |
| 04 Sculpture + stand | 60-slat knot band in 12 segments, round plinth, A-frame legs with two V-roller forks, bottom post with catcher, crank tower with a rear V-mouth, notch and pinned hood. |
| 05 Verification + animation | Full-cycle sweep at 2° of crank (900 poses); 18 tolerance cases; every assembly step walked on the meshes; renders and a 144-frame looped animation from CAD transforms. |
| 06 Print release | 24 unique parts (37 in all) as oriented watertight STL + STEP, assembly STEP, manifest with hashes, BOM, plate layouts. Support-free printability and wall thickness measured on every STL. |
| 07 Commissioning | Plan, measurement templates and failure-to-fix table written; updated for the owner's printer. No physical data exists. |
| 08 Independent review | v0.3.0 reviewed independently and downgraded (C1, M1–M5). Fixed in v0.4.0 and re-validated; v0.4.0 re-reviewed independently. See `FINAL_REPORT.md` and `reviews/`. |

## What is measured, simulated, assumed

| Kind | Items |
|---|---|
| **Measured physically** | nothing yet |
| **Simulated on the CAD solids / exported meshes** | gear mesh interference and backlash at nominal and at every crank tolerance extreme; bearer contact; rotor rest pose; joint interference; clearances by contact surface over the cycle and at tolerance poses; envelope; orientation error; mesh watertightness; nine assembly paths; layer-on-layer support, steep-overhang regions and wall thickness of every STL |
| **Model-based analysis** | rotor seating (quasi-static LP with assumed friction); crank extremes (LP over linearised gaps); segment play |
| **Estimated** | mass (volume × 1.24 g/cm³ × per-part solidity), hand torque (assumed μ), tooth strength (assumed 20 MPa) |
| **Assumed** | all fit clearances (`config.Fits`), the hood's settle on its pin clearances, PLA+ density |

## Owner's setup (as reported)

ELEGOO Centauri Carbon 2 Combo (256 × 256 × 256 mm), ELEGOO PLA+ white for the sculpture. The
black PETG is not used. Printer-specific notes: `PRINT_GUIDE.md`.

## Exact measurements needed from the owner

1. Nozzle (stock 0.4 mm?) and the PLA+ profile you will use for every part.
2. Coupon results (`calibration/measurements.yaml`): best hole clearance (vertical and
   horizontal), best tenon slot, best hex bore, roller pin and roller in the fork coupon, the
   rim rolling in the roller.
3. Rig results:
   - does the ring sector turn freely both ways;
   - backlash at the crank;
   - does pushing and pulling the knob change the mesh;
   - is the rim clear of the notch;
   - handle force;
   - any tooth marks after 50 slow cycles.

## Open risks

See the risk register in `ARCHITECTURE.md` §5 (R1–R11) and `FINAL_REPORT.md`, "Unresolved
risks".
