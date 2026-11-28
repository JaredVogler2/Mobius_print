# Status

**Release label: PRINT-READY PROVISIONAL** — digitally validated, never printed. Every fit is
an assumed baseline until the owner's coupon and rig measurements (gates G2, G5).

| Gate | Meaning | State | Evidence |
|---|---|---|---|
| G1 | mathematical target, selected transmission, DOF/closure | **passed (digital)** | `ARCHITECTURE.md`, `tests/test_kinematics.py` |
| G2 | coupons + sector rig pass digital checks; owner fit test | **digital part passed; physical part PENDING OWNER** | `calibration/`, `output/rig/`, `calibration/MEASUREMENT_SHEET.md` |
| G3 | complete assembly valid over the full repeat cycle | **passed (digital)** | `VALIDATION_RESULTS.md` |
| G4 | printable release, parts = BOM | **passed, provisional** | `output/release/manifest.json`, `BOM.csv`, `PRINT_GUIDE.md` |
| G5 | physical commissioning | **PENDING OWNER** | `COMMISSIONING.md`, `PHYSICAL_TEST_LOG.md` |

## Stage log

| Stage | Outcome |
|---|---|
| 01 Architecture | Five candidates compared with real volumes; pivoting-vane ring (C) fully prototyped in CAD and verified, then set aside when the owner asked for the knot shape; knot-band rotor (E) selected. |
| 02 Calibration + rig | 9 coupons and a 15-part sector rig (crops of production parts + production parts) exported; rig sweep clean. Waiting for prints. |
| 03 Drive + ring | Bevel 16:80 on spherical-involute solids, track ring, tusk-tenon carrier, crank train; mesh verified on solids. |
| 04 Sculpture + stand | 60-slat knot band in 12 segments, round plinth, A-frame legs with V shoes, crank tower with a rear V-mouth and a pinned hood (third tower design; see D21–D23). |
| 05 Verification + animation | Full-cycle sweep at 2° of crank (900 poses), tolerance cases, every assembly step walked on the meshes, renders and looped animation from CAD transforms. |
| 06 Print release | 22 unique parts as oriented watertight STL + STEP, assembly STEP, manifest with hashes, BOM, plate layouts within 195 × 195 mm. Support-free printability measured on every STL. |
| 07 Commissioning | Plan, measurement templates and failure-to-fix table written. No physical data exists. |
| 08 Independent review | See `FINAL_REPORT.md`. |

## What is measured, simulated, assumed

| Kind | Items |
|---|---|
| **Measured physically** | nothing yet |
| **Simulated on the CAD solids / exported meshes** | gear mesh interference and backlash, joint interference, clearances over the cycle, envelope, orientation error, mesh watertightness, all five assembly paths, layer-on-layer support of every STL |
| **Estimated** | mass (volume × 1.24 g/cm³ × per-part solidity), hand torque (assumed μ), tooth strength (assumed 20 MPa) |
| **Assumed** | all fit clearances (`config.Fits`), printer bed 195 × 195 × 195 mm, PLA+ density |

## Exact measurements needed from the owner

1. Printer model, usable X/Y/Z, nozzle, PLA+ brand and colour for each group.
2. Coupon results (`calibration/measurements.yaml`): best hole clearance, best tenon slot,
   best hex bore, V-rim-in-shoe feel.
3. Rig results: does the ring sector turn freely both ways, measured backlash at the crank,
   handle force, any tooth marks after 50 slow cycles.

## Open risks

See the risk register in `ARCHITECTURE.md` §5 (R1–R8).
