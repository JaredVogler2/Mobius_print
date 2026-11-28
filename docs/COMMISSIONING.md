# Physical commissioning plan (stage 07, gate G5)

**Nothing has been printed. No physical result exists in this repository.** This is the
plan and the feedback loop. Never start a print because a document says so — you decide.

## Tell me first (once)

Printer model; usable bed X × Y × Z; nozzle; PLA+ brand, colours, and the temperature /
speed profile you normally use. Record them in `calibration/measurements.yaml`.

## Staged prints

| Step | Print | Purpose | Go / no-go |
|---|---|---|---|
| 1 | `calibration/stl/*` (9 coupons, small) | choose real clearances | fill `measurements.yaml`; I update `config.Fits` and regenerate |
| 2 | `output/rig/stl/*` + the production parts listed in `output/rig/manifest.json` | sector proof of mechanism | 50 slow crank cycles each way without binding, skipping or cracks |
| 3 | track ring, pinion, sleeve, crankshaft, stand, crank hood, pins | the drive alone | ring turns a full turn in the shoes; crank drives it both ways |
| 4 | one band segment + keys | segment fit | tenon seats, key locks, no wobble |
| 5 | remaining segments | the knot | even joints, free full turn |
| 6 | whole sculpture | commissioning | 100 slow crank turns (20 band turns), then inspect |

Inspect the drive (step 3) before fitting all segments.

## Stop and report if you see

binding or a tight spot · cracks at a tenon, key or tooth · warm parts · a rocking or
tipping base · crank force clearly above a light finger push · gear skipping · anything
touching that should not.

## What to record (`PHYSICAL_TEST_LOG.md`)

Fits chosen on coupons; measured diameters; backlash at the crank (degrees of free handle
movement with the band held); handle force (spring scale at the knob, optional); smallest
gap you can see between moving and fixed parts; wobble of the band's rim (mm); photos of any
failure; slicer time and filament per plate.

## Failure → root cause → fix

| Observation | Root cause class | Change | Regenerate |
|---|---|---|---|
| journal / rim tight or loose | clearance | `Fits.rotating`, `Fits.sliding` | stand, sleeve or ring |
| hood loose or tight in the tower | clearance | `stand.HOOD_FIT` | hood only |
| tenon tight or loose | clearance | `Fits.snug`; `Strut.key_w1` | ring or keys only |
| gear noisy, tight | tooth geometry / depth | `Gear.backlash`; `Fits.axial_play` | ring + pinion |
| tight once per turn | eccentricity / warp | reprint ring cooler and slower; check bed flatness | ring |
| segments out of line | indexing / first-layer flash | clean; `Band.joint_gap` | segments |
| tooth or tenon breaks along layers | layer anisotropy | more walls, hotter, slower; never reorient the pinion flat | that part |
| legs or shoes sag | support deformation | `Layout.leg_w`, `Track.shoe_wall` | stand |
| cannot insert a part | assembly access | report with a photo — this is a design fault | affected parts |

After each change: `ouroboros build && ouroboros validate`; only the parts whose STL hash
changed in `output/release/manifest.json` need reprinting. Record the revision in
`DECISIONS.md`.

## Gate G5

Passed only when you confirm: full repeat motion both ways, 100 crank turns without loosening
or wear that matters, stable on the desk. Until then the release stays **PRINT-READY
PROVISIONAL** and is never called physically verified.
