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

Release v0.4.3: the label and what may be printed now are in `STATUS.md`. Print step 1 first
in any case: every later step needs its measurements.

| Step | Print | Purpose | Go / no-go |
|---|---|---|---|
| 1 | `calibration/stl/*` (9 coupons, small) | choose real clearances | fill `measurements.yaml`; I update `config.Fits` and regenerate. If you printed coupons for an earlier version, their results still count, except the fork coupon (v0.4.2: larger roller, D-shaped pin hole): reprint it |
| 2 | `output/rig/stl/*` + the production parts listed in `output/rig/manifest.json` | sector proof of mechanism: mesh, bearer, roller, notch, crank stops, tenons | 50 slow crank cycles each way without binding, skipping or cracks (`RIG.md`) |
| 3 | track ring, two rollers and pins, stand, crank train, hood, hood key | the drive alone | with a hand resting lightly on the ring, the crank drives it a full turn both ways; no tight spot; the bearer carries the ring off the notch (see below); the hood does not move |
| 4 | one band segment + key | segment fit | tenon seats, the rib drops into its groove and the pads land, key locks, no wobble once the key is in |
| 5 | remaining segments | the knot | even 1.0 mm joints, free full turn by hand |
| 6 | whole sculpture | commissioning and seating | crank both ways with no hand on the rotor: it stays on its rollers; 100 slow crank turns (20 band turns), then inspect |

**Why step 3 needs a hand on the ring.** Without the band, the ring's centre of mass sits
about 1 mm behind the rim plane. The seating model then cannot hold it in one crank
direction, while the full rotor's mass is forward of the rim and seats it in both directions
(`statics.py`, `VALIDATION_RESULTS.md`). So step 3 checks the mesh, the bearer and the
rollers, and step 6 checks seating.

## Checks only you can make

- **Rotor on the bearer, not the notch** (steps 3, 6). Crank slowly and watch the rim where
  it passes through the tower's notch.
  - Drawn, the notch stands 0.75 mm off the rim's front flank and 1.4 mm off its rear flank.
    The model keeps at least 0.3 mm on either side in every crank position, with every
    clearance 0.05 mm larger than drawn and both rollers sitting back in their fits.
  - If the rim touches, the pinion sits lower than modelled, or the bearer or lip carries
    flash.
- **Hood key** (step 3). Push the key down with about 3 kg (feel it on a kitchen scale first;
  press with a screwdriver handle if your thumb hurts). Pass criteria:
  - its head's underside stays above the roof with the pull hole clear of it; record how far
    (the models expect about 3–10 mm: lower with low friction, higher with high; print scatter
    and the key's bending under the preload widen it, sixth review W1/W2). The reading chooses
    a reprint (below), it is not a pass/fail figure;
  - the hood does not move when you push it gently towards the rear at each end, or the knob
    sideways, up and down, and towards the rear and up, a little outwards along the crank,
    with about 0.5 kg, 1.2 times the required force (the model's weakest direction has the crank
    arm pointing forwards and down);
  - the key comes out with a straight pull on a paper clip through its hole (model about
    2.5–2.9 kg), or levered under its head, and goes back.
  The model assumes the 3 kg push and a friction coefficient between 0.2 and 0.4: the band then
  presses the hood with 22–40 N, and hood and key hold 7.1–8.6 N on the knob in their weakest
  direction (`VALIDATION_RESULTS.md`, "Hood key and hood seat"); cranking takes about
  0.4 N. The clamp is proportional to the push. If the hood moves, push the key further.
  If the head ends lower than 3 mm, print a key with `crank.key_fit` +0.1 (thicker from its
  taper up; it stops about 1.2 mm higher); if higher than 10 mm, one with −0.1. Push it home
  again after a week and after a month (PLA creep).
- **Rim and catcher** (step 3). The rim should clear the V groove on the bottom post by about
  0.6 mm (both rollers sit back in their fits under the rotor's weight; the catcher is only a
  stop). It must never touch.
- **Segments** (steps 4, 5). With the key out, a segment can rock a little about its tenon;
  with the key in, it must not move at all. If it still moves, its rib is not down in its
  groove or a pad is lifted: clean the groove's mouth (first-layer squash), the rib and the
  pads. Check the joints with feeler gauges: 1.0 mm drawn; a joint under 0.6 mm or a
  difference of more than 0.4 mm between a segment's two joints means its seat printed more
  than about 0.1 mm off (the joints touch at 0.79° of tilt).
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
| rim touches the notch in service | crank sits lower than modelled, or flash on the bearer or lip | clean the bearer and lip; `Track.notch_clear` | stand (and hood) |
| hood moves, or the key's head ends too low | key too thin, or the hood's seat pads print high | push the key; `crank.key_fit` +0.1 | key only |
| rim touches the catcher | rollers sit back further than modelled | `Track.catcher_clear`; `Fits.rotating` / `Fits.snug` for the roller | stand (rollers) |
| tenon tight or loose | clearance | `Fits.snug`; `Strut.key_w1` | ring or keys only |
| gear noisy, tight | tooth geometry or bearer | `Gear.backlash`; `Gear.toe_relief` / `heel_relief`; clean the bearer | ring + pinion |
| crank rattles, lost motion | hex fit loose | `Fits.hex` | pinion, sleeve |
| tight once per turn | eccentricity or warp | reprint the ring cooler and slower; check bed flatness | ring |
| seams uneven | rib or pads not seated (flash), or key loose | clean the groove, rib and pads; press the key; `Band.joint_gap` | segments |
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
