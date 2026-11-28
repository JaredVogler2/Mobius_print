# OUROBOROS — final report (stage 08)

**Release label: PRINT-READY PROVISIONAL — version 0.3.0.**
Digitally validated and independently reviewed. **Never printed, never physically tested.**

| Label | Meaning | Is this release there? |
|---|---|---|
| DIGITAL PROTOTYPE | CAD exists, mechanism proven on solids, not ready to print | passed |
| **PRINT-READY PROVISIONAL** | printable files, BOM, guides and digital evidence complete; every fit is an *assumed* value | **this release** |
| PHYSICALLY VERIFIED | a real printed assembly has run its full motion and the owner confirmed it | **no — nothing has been printed** |

## Start here (owner)

1. Look: `output/renders/view_hero.png`, `output/renders/loop_hero.gif`,
   `output/renders/exploded_rear.png`.
2. Tell me your printer (model, usable X × Y × Z, nozzle) and PLA+ colours.
3. Print the coupons: `calibration/stl/` → follow `calibration/MEASUREMENT_SHEET.md`.
4. Print the sector rig: `docs/RIG.md` (two rig parts in `output/rig/stl/` plus 13
   production parts listed there). It is a full-scale slice of the real machine.
5. Fill in `calibration/measurements.yaml` and send it back. I adjust the clearances,
   regenerate, and tell you which files changed.
6. Only then print the full set: `docs/PRINT_GUIDE.md`, `output/release/stl/`,
   `docs/BOM.csv`; assemble with `docs/ASSEMBLY.md`; commission with `docs/COMMISSIONING.md`.

You decide when anything is printed. Stop and report at the first binding, crack or rub.

## What was built

A hand-cranked desk sculpture: a wide **slatted Möbius "knot" band** — 60 flat slats, blue to
purple, constant 7 mm thickness — that turns as one piece on a hidden bevel ring gear. One
crank, one gear mesh, one degree of freedom. All parts are rigid PLA+; nothing is purchased
except optional bumper pads.

![hero](../output/renders/view_hero.png)

| | |
|---|---|
| Envelope incl. crank sweep | 191.2 × 172.0 × 166.8 mm (target 195, limit 203.2) |
| Band | centreline radius 52 mm, width 68 mm, thickness 7 mm, half twist per turn |
| Slats / printed segments | 60 flat slats (3° steps) in 12 segments of 5 |
| Drive | crank → hex shaft → bevel pinion 16 T → bevel ring gear 80 T (module 1.5) → 12 tusk tenons → 12 segments |
| Ratio / repeat period | 5 crank turns = 1 turn of the band = one full repeat (colours included) |
| Rotor support | V rim Ø126.4 in three fixed V shoes, plane leaning back 45° |
| Crank | axis 53.4 mm above the desk, handle radius 18 mm, on the right |
| Base | round plinth Ø172 × 12 mm, A-frame legs, crank tower with pinned hood |
| Parts | 33 printed (22 unique designs): stand, hood, cap pin, track ring, 12 segments, 12 tusk keys, pinion, sleeve, crankshaft, knob, shaft pin |
| Mass (estimate) | ≈ 343 g |
| Colours | blue ×6 and purple ×6 segments, charcoal stand and hood, gray gears and shaft, accent knob / keys / pins |

Motion, one full repeat (16 frames, rendered from the CAD assembly transforms):

![contact sheet](../output/renders/contact_sheet.png)

Mechanism (capped section through the crank and rotor axes; exploded view on the real
assembly paths):

![section](../output/renders/section_mechanism.png)
![exploded](../output/renders/exploded_rear.png)

More: `ARCHITECTURE.md` (mathematics, candidates, gear table, risk register), `MECHANISM.md`
(drive graph, bearings, tower), `DECISIONS.md` (D1–D25).

## Where it differs from the brief and from the reference picture — stated plainly

- **The slats do not pivot individually.** The written brief describes a ring of vanes that
  each change orientation. The owner then asked for the knot shape of the reference picture.
  A band that wide (width / radius 0.65) with hairline seams cannot be made from individually
  pivoting rigid slats (`ARCHITECTURE.md` §3, `DECISIONS.md` D8); the owner chose the band
  that turns whole. For the orientation field the brief defines, α = θ/2 − φ/2, this *is* the
  exact motion — the whole pattern travels round the loop — but the seams travel with it.
- **The gears are behind the band, not in front.** The reference picture shows gray gears at
  the lower front. Here the ring gear is the hidden back of the rotor (visible from the side
  and from behind) and the pinion sits inside the tower under a hood. Guarding and a single
  gear mesh were preferred over visible gear trains.
- **Proportions.** Radius 52 / width 68 instead of the suggested 60–70 / 24–32; 60 slats in
  12 segments instead of 12–24 stations; rotor tilted 45° rather than near vertical.
- **A Möbius-*inspired* object.** 60 rigid flat slats approximate the surface (≤ 1.5° facet
  error). It is not a continuous one-sided strip and claims no impossible motion.
- **No 3MF, no print-time estimate, no wall mount.** No slicer was available; the wall mount
  was optional and is not structurally verified.

## Evidence

Kinds: **S** simulated on the CAD solids or exported meshes · **E** estimate from assumed
coefficients · **A** assumption · **P** physical measurement (none exist).

| Claim | Kind | Method | Result | Where |
|---|---|---|---|---|
| Half twist closes; pattern travels; 1 DOF | S | closed-form tests; mobility count | pass; 15 bodies − 14 constraints = 1 | `tests/test_kinematics.py` |
| Every part is a valid single solid | S | OpenCascade `isValid`, solid count | 22 / 22 | `VALIDATION_RESULTS.md` |
| Gear pair is conjugate | S | exact boolean of pinion and ring at 6 phases; bisection for free play | 0 mm³ interference; play 0.93° of crank (design 0.95°); transmission error ± 0.04° | same |
| Rigid joints do not interfere | S | exact booleans inside each rigid group | 0 mm³ | same |
| Nothing collides over the full repeat | S | 900 poses at 2° of crank, FCL mesh distances, all non-mating pairs | 0 collisions; minimum clearance 1.40 mm | same |
| …also with backlash and running clearance used up | S | 7 tolerance cases × 180 poses | 0 collisions; minimum 1.24 mm | same |
| Every assembly step is possible | S | 5 paths walked in 0.5 mm steps, moved part against everything | all clear | same |
| Every part prints without support | S | layer-on-layer analysis of all 33 exported STLs | largest reach 1.0 mm on production parts (1.4 mm on one coupon) | same |
| Band follows the reference surface | S | 156 exact sections | max error 0.94°, rms 0.61° (target ≤ 5°) | same |
| Fits in the envelope | S | bounding box over the cycle incl. crank sweep | 191.2 × 172.0 × 166.8 mm | same |
| STL files are sound and match the BOM | S | re-import: watertight, one body, volume within 1 %; manifest = assembly = BOM | 22 production + 2 rig + 9 coupon files | `output/release/manifest.json` |
| Stable on the desk | E | centre of mass vs footprint | CoM 78 mm inside the rim; ≈ 1.6 N push at the top starts tipping | `VALIDATION_RESULTS.md` |
| Light to crank | E | sliding friction μ 0.2–0.45 on two shoes | 0.9–2.1 N at the handle | same |
| Pinion is the weak link | E | Lewis bending at an assumed 20 MPa | ≈ 0.59 N·m at the crank | `MECHANISM.md` |
| Mass | E | volume × 1.24 g/cm³ × assumed solidity | ≈ 343 g | manifest |
| All fit clearances | A | `config.Fits`: rotating 0.20, sliding 0.25, snug 0.10, press 0.05; hood 0.15 mm | to be replaced by coupon and rig results | `calibration/` |
| It works when printed | P | — | **no data** | `PHYSICAL_TEST_LOG.md` (empty) |

The collision sweep is sampled, not a continuous proof; mesh distances carry about ±0.05 mm;
the printability check is a geometric screen, not a slicer. `VALIDATION.md` lists every limit.

## Printing in one table

PLA+, 0.4 mm nozzle, no supports, no other material. Starting values, not measured ones.

| Part | Qty (+spares) | Colour | Layer | Walls | Infill | Brim | On the bed |
|---|---|---|---|---|---|---|---|
| band_01 … band_12 | 1 each | blue 01–06, purple 07–12 | 0.20 | 3 | 15 % | yes | numbered joint face |
| track_ring | 1 | gray | 0.16 | 4 | 40 % | yes | plain front face, teeth up |
| stand | 1 | charcoal | 0.20 | 4 | 15–40 % | no | as modelled |
| crank_cap (hood) | 1 | charcoal | 0.20 | 4 | 25 % | yes | flat rear face |
| pinion | 1 (+2) | gray | 0.16 | 4 | 100 % | yes | collar |
| crank_sleeve | 1 | gray | 0.16 | 4 | 100 % | no | flat flange |
| crankshaft | 1 | gray | 0.20 | 4 | 100 % | yes | a hex flat |
| knob | 1 | accent | 0.20 | 3 | 30 % | no | open end |
| tusk_key | 12 (+3) | accent | 0.16 | 4 | 100 % | no | flat face |
| pin_cap, pin_shaft | 1 (+1), 1 (+2) | accent | 0.16 | 4 | 100 % | no | print flat |

Full guide, plates and slicer notes: `PRINT_GUIDE.md`; quantities and masses: `BOM.csv`.

## Release files

| What | Where |
|---|---|
| Oriented STL, one per unique part | `output/release/stl/` |
| STEP parts and full assembly | `output/release/step/`, `output/release/step/OUROBOROS_assembly.step` |
| Manifest (dimensions, orientation matrix, settings, mass, SHA-256) | `output/release/manifest.json` |
| Plate layouts | `output/release/plates.png`, `plates.json` |
| Sector rig (prototype) | `output/rig/` |
| Calibration coupons (prototype) | `calibration/` |
| Renders and looped animation | `output/renders/` |
| Validation data | `output/reports/validation.json`, `docs/VALIDATION_RESULTS.md` |
| Source | `src/ouroboros/`, `tests/`, `scripts/` |

## Rebuild and verify everything with one command

    make all

(needs [uv](https://docs.astral.sh/uv/), ffmpeg, and Xvfb when headless). It creates the
locked environment, exports every file, runs the full validation and the complete test suite,
renders, and writes the release archive `output/OUROBOROS-v0.3.0-PRINT-READY-PROVISIONAL.zip`.
Single steps: `make build`, `make validate`, `make test-all`, `make render`.

## Unresolved risks (all need the physical gates)

| # | Risk | Why it is open | How it gets closed |
|---|---|---|---|
| 1 | Printed fits differ from the assumed clearances | no printer data | coupons → `config.Fits` → regenerate |
| 2 | Ring drags in the three plain V shoes | friction only estimated | rig: handle force; dry PTFE; clearance |
| 3 | Hood loose or tight between the tower jaws; crank journal rattles | two printed 45° faces, 0.15 mm assumed | rig uses the real tower and hood; `stand.HOOD_FIT` |
| 4 | Tusk keys do not lock, or tenons crack along layers | untested joint | tenon coupon; rig segments |
| 5 | Sculpture is light (≈ 343 g): a ≈ 1.6 N push at the top tips it | geometry + mass | bumper pads, more plinth infill; commissioning check |
| 6 | Pinion tooth strength | estimate only | deliberate replaceable weak link, 2 spares |
| 7 | Warped ring or stand (large flat parts) | printer dependent | cool on the bed; rig ring first |
| 8 | Sampled collision check could miss a near-miss between samples | method limit | 1.2 mm margin; watch the first slow turns |

## Independent review (stage 08)

REVIEW_PLACEHOLDER

## Version

`0.3.0`, label PRINT-READY PROVISIONAL. Suggested tag after merge: `v0.3.0-provisional`.
The label changes to PHYSICALLY VERIFIED only when the owner confirms gate G5
(`COMMISSIONING.md`); until then no document here claims a successful print.
