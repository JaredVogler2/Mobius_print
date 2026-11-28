# Physical commissioning plan (stage 07, gate G5)

**Nothing has been printed. No physical result exists in this repository.** This is the plan
and the feedback loop. Never start a print because a document says so: you decide.

## Your setup (as you told me)

| | |
|---|---|
| Printer | ELEGOO Centauri Carbon 2 Combo: CoreXY, 256 × 256 × 256 mm, multicolour unit |
| Filament for the sculpture | ELEGOO PLA+ (white, 1 kg) |
| Also on hand | ELEGOO Rapid PETG (black): **not used** for this design; see `PRINT_GUIDE.md` |

Still needed:
- the nozzle, if not the stock 0.4 mm;
- the PLA+ profile you print the coupons with.

Record both in `calibration/measurements.yaml`.

## Staged prints

Release v0.4.1: the label and what may be printed now are in `STATUS.md`. Print step 1 first
in any case: every later step needs its measurements.

| Step | Print | Purpose | Go / no-go |
|---|---|---|---|
| 1 | `calibration/stl/*` (9 coupons, small) | choose real clearances | fill `measurements.yaml`; I update `config.Fits` and regenerate. If you printed the v0.4.0 coupons, their results still count, except the fork and rim coupons (the roller is larger, the rim V narrower, the pin enters from the front): reprint those two |
| 2 | `output/rig/stl/*` + the production parts listed in `output/rig/manifest.json` | sector proof of mechanism: mesh, bearer, roller, notch, crank stops, tenons | 50 slow crank cycles each way without binding, skipping or cracks (`RIG.md`) |
| 3 | track ring, two rollers and pins, stand, crank train, hood, cap pin | the drive alone | with a hand resting lightly on the ring, the crank drives it a full turn both ways; no tight spot; the bearer carries the ring off the notch (see below) |
| 4 | one band segment + key | segment fit | tenon seats, the rib drops into its groove, key locks, no wobble once the key is in |
| 5 | remaining segments | the knot | even 0.5 mm joints, free full turn by hand |
| 6 | whole sculpture | commissioning and seating | crank both ways with no hand on the rotor: it stays on its rollers; 100 slow crank turns (20 band turns), then inspect |

**Why step 3 needs a hand on the ring.** Without the band, the ring's centre of mass sits
about 1 mm behind the rim plane. The seating model then cannot hold it in one crank
direction, while the full rotor's mass is forward of the rim and seats it in both directions
(`statics.py`, `VALIDATION_RESULTS.md`). So step 3 checks the mesh, the bearer and the
rollers, and step 6 checks seating.

## Checks only you can make

- **Rotor on the bearer, not the notch** (steps 3, 6). Crank slowly and watch the rim where
  it passes through the tower's notch.
  - Drawn, the notch stands 0.75 mm off the rim's front flank and 1.4 mm off its rear flank;
    once the hood has settled the rim moves towards the rear flank. The model keeps at least
    0.35 mm on either side in every crank position.
  - If the rim touches, the pinion sits lower than modelled, or the bearer or lip carries
    flash.
- **Hood give** (step 3). With the crank fitted, push the hood gently towards the rear at
  each end: it should move a few tenths of a millimetre and stop. The model allows about
  0.35 mm down the ramp at the pin and a turn of up to 0.8° about the pin (the inner end
  moving more). Record what you see: much more give than that means the cap pin or its holes
  are loose.
- **Segments** (steps 4, 5). With the key out, a segment can rock a little about its tenon;
  with the key in, it must not move at all. If it still moves, its rib is not down in its
  groove: clean the groove's mouth (first-layer squash) and the rib.
- **Seams** (steps 5, 6, and again after a week). Each key must be tight; a loose key lets
  its segment turn about its tenon and close a seam.

## Stop and report if you see

- binding or a tight spot;
- cracks at a tenon, key, tooth or roller fork;
- warm parts;
- a rocking or tipping base;
- crank force clearly above a light finger push;
- gear skipping;
- the rim rubbing the notch or the catcher;
- anything touching that should not.

## What to record (`PHYSICAL_TEST_LOG.md`)

- Fits chosen on the coupons, and measured diameters.
- Backlash at the crank: degrees of free handle movement with the band held.
- Handle force (spring scale at the knob, optional).
- Gap between the rim and the notch on both sides.
- Smallest gap you can see between moving and fixed parts.
- Wobble of the band's rim (mm).
- Photos of any failure.
- Slicer time and filament per plate.

## Failure → root cause → fix

| Observation | Root cause class | Change | Regenerate |
|---|---|---|---|
| journal tight or loose | clearance | `Fits.rotating` | stand, hood, sleeve, pinion |
| roller tight on its pin | clearance | `Fits.rotating` (roller bore), `Fits.snug` (pin in the fork) | rollers, stand |
| rim touches the notch in service | hood or crank sits lower than modelled | check hood settle; `Track.notch_clear`; or a tighter cap pin (`Fits.snug`) | stand (and hood) |
| hood loose or tight in the tower | clearance | `stand.HOOD_FIT` | hood only |
| tenon tight or loose | clearance | `Fits.snug`; `Strut.key_w1` | ring or keys only |
| gear noisy, tight | tooth geometry or bearer | `Gear.backlash`; `Gear.toe_relief` / `heel_relief`; clean the bearer | ring + pinion |
| crank rattles, lost motion | hex fit loose | `Fits.hex` | pinion, sleeve |
| tight once per turn | eccentricity or warp | reprint the ring cooler and slower; check bed flatness | ring |
| seams uneven | rib not seated (flash), or key loose | clean the groove and rib; press the key; `Band.joint_gap` | segments |
| tooth or tenon breaks along layers | layer anisotropy | more walls, hotter, slower; never reorient the pinion flat | that part |
| legs or forks sag | support deformation | `Layout.leg_w`; fork size in `stand._fork` | stand |
| cannot insert a part | assembly access | report with a photo: this is a design fault | affected parts |

After each change:

```bash
ouroboros build && ouroboros validate
```

Only the parts whose STL hash changed in `output/release/manifest.json` need reprinting.
Record the revision in `DECISIONS.md`.

## Gate G5

Passed only when you confirm all three:
- full repeat motion in both directions with no hand on the rotor;
- 100 crank turns without loosening or wear that matters;
- stable on the desk.

Until then the release is never called physically verified.
