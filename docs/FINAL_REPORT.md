# OUROBOROS — final report (stage 08)

**Release label: DIGITAL PROTOTYPE — version 0.4.0.**
Independently reviewed twice (v0.3.0 and v0.4.0; see the last section). The latest full
validation is BLOCKED on four checks, explained there. **Never printed, never physically
tested.**

| Label | Meaning | Is this release there? |
|---|---|---|
| **DIGITAL PROTOTYPE** | CAD exists, mechanism proven on solids, not ready to print the full set | **this release** |
| PRINT-READY PROVISIONAL | printable files, BOM, guides and digital evidence complete; every fit is an *assumed* value | **not yet** — open design margins, see "Independent review" |
| PHYSICALLY VERIFIED | a real printed assembly has run its full motion and the owner confirmed it | **no — nothing has been printed** |

## Start here (owner)

1. Look: `output/renders/view_hero.png`, `output/renders/contact_sheet.png` (one full repeat;
   the knot reads differently through the turn), `output/renders/loop_hero.gif`,
   `output/renders/exploded_rear.png`.
2. Your printer is an ELEGOO Centauri Carbon 2 with ELEGOO PLA+. Read `PRINT_GUIDE.md`, "Your
   printer and filament": everything fits, one 1 kg spool is enough, and the PETG is not
   used. Print the coupons with the exact profile you will use for the parts.
3. Print the coupons now: `calibration/stl/` → follow `calibration/MEASUREMENT_SHEET.md`. They do
   not depend on the open design items.
4. Fill in `calibration/measurements.yaml` and send it back. I adjust the clearances and
   regenerate.
5. Wait for v0.4.1 before printing the sector rig (`docs/RIG.md`) and the full set. The open
   design margins in the last section change rig parts.
6. Then: the rig, the full set (`docs/PRINT_GUIDE.md`, `output/release/stl/`, `docs/BOM.csv`),
   assembly (`docs/ASSEMBLY.md`) and commissioning (`docs/COMMISSIONING.md`).

You decide when anything is printed. Stop and report at the first binding, crack or rub.

## What was built

A hand-cranked desk sculpture: a wide **slatted Möbius "knot" band** — 60 flat slats, blue to
purple, constant 7 mm thickness — that turns as one piece on a hidden bevel ring gear. One
crank, one gear mesh, one degree of freedom. All parts are rigid PLA+. Nothing is purchased;
four self-adhesive bumper pads are recommended.

![hero](../output/renders/view_hero.png)

| | |
|---|---|
| Envelope incl. crank sweep | 191.6 × 172.0 × 166.8 mm (target 195, limit 203.2) |
| Band | centreline radius 52 mm, width 68 mm, thickness 7 mm, half twist per turn |
| Slats / printed segments | 60 flat slats (3° steps) in 12 segments of 5, joints 0.40 mm |
| Drive | crank → hex shaft → bevel pinion 16 T → bevel ring gear 80 T (module 1.5) → 12 tusk tenons → 12 segments |
| Ratio / repeat period | 5 crank turns = 1 turn of the band = one full repeat (colours included) |
| Rotor support | V rim Ø126 on **two V rollers**; the ring's lip rests on the pinion's **pitch-cone bearer**, so the mesh depth is set by the gears; plane leaning back 45° |
| Crank | axis 53.4 mm above the desk, handle radius 18 mm, on the right; two bearings straddle the pinion; end float −0.15 / +0.30 mm |
| Base | round plinth Ø172 × 12 mm, A-frame legs with roller forks, bottom post with catcher, crank tower with notch and pinned hood |
| Parts | 37 printed (24 unique designs): stand, hood, cap pin, 2 rollers + 2 pins, track ring, 12 segments, 12 tusk keys, pinion, sleeve, crankshaft, knob, shaft pin |
| Mass (estimate) | ≈ 356 g |
| Colours | blue ×6 and purple ×6 segments, charcoal stand and hood, gray gears, rollers and shaft, accent knob / keys / pins; all-white works the same |

Motion, one full repeat (16 frames, rendered from the CAD assembly transforms):

![contact sheet](../output/renders/contact_sheet.png)

Mechanism (capped section through the crank and rotor axes; exploded view on the real
assembly paths):

![section](../output/renders/section_mechanism.png)
![exploded](../output/renders/exploded_rear.png)

More:
- `ARCHITECTURE.md`: mathematics, candidates, gear table, risk register;
- `MECHANISM.md`: drive graph, rollers and bearer, crank stops, hood, tolerance extremes;
- `DECISIONS.md`: D1–D37.

## Where it differs from the brief and from the reference picture — stated plainly

- **The slats do not pivot individually.** The written brief describes a ring of vanes that
  each change orientation. The owner then asked for the knot shape of the reference picture.
  A band that wide (width / radius 0.65) with hairline seams cannot be made from individually
  pivoting rigid slats (`ARCHITECTURE.md` §3, `DECISIONS.md` D8), so the owner chose the band
  that turns whole. For the orientation field the brief defines, α = θ/2 − φ/2, this *is* the
  exact motion: the whole pattern travels round the loop, but the seams travel with it.
- **The gears are behind the band, not in front.** The reference picture shows gray gears at
  the lower front. Here the ring gear is the hidden back of the rotor (visible from the side
  and from behind), and the pinion sits inside the tower under a hood. Guarding and a single
  gear mesh were preferred over visible gear trains.
- **Proportions.** Radius 52 / width 68 instead of the suggested 60–70 / 24–32; 60 slats in
  12 segments instead of 12–24 stations; rotor tilted 45° rather than near vertical.
- **The silhouette changes through the turn.** The knot silhouette of the hero view holds for
  part of each turn; for part of it the band reads as a twisted funnel (contact sheet).
- **A Möbius-*inspired* object.** 60 rigid flat slats approximate the surface (≤ 1.5° facet
  error). It is not a continuous one-sided strip and claims no impossible motion.
- **No 3MF, no print-time estimate, no wall mount.** No slicer was available; the wall mount
  was optional and is not structurally verified.

## Evidence

Kinds:
- **S**: simulated on the CAD solids or exported meshes;
- **M**: model-based analysis;
- **E**: estimate from assumed coefficients;
- **A**: assumption;
- **P**: physical measurement (none exist).

| Claim | Kind | Method | Result | Where |
|---|---|---|---|---|
| Half twist closes; pattern travels; 1 DOF | S | closed-form tests; mobility count | pass; 15 bodies − 14 constraints = 1 | `tests/test_kinematics.py` |
| Every part is a valid single solid | S | OpenCascade `isValid`, solid count | 24 / 24 | `VALIDATION_RESULTS.md` |
| Gear pair is conjugate | S | exact boolean of the tooth solids at 5 phases; bisection for free play | 0.000 mm³ interference; play 0.98° of crank (design 0.95° at the heel); transmission error ±0.056° | same |
| The ring rests on the pinion's bearer | S | exact distance and boolean, bearer cone vs ring lip | 0.0000 mm, 0.0000 mm³ | same |
| The mesh survives every crank extreme | S + M | 14 extremes solved from the real bearing gaps with every clearance 0.05 mm larger; rotor at rest on rollers and bearer; exact booleans | 0.0000 mm³; smallest free play 0.206° (yaw_plus); lip overlap 0.00005 mm³; rotor tip down to -0.90°, never on the notch | same |
| Contact parts touch only where meant | S | zone sub-solids, FCL on 0.01 mm tessellations, nominal and crank extremes | **FAIL:** nominal ≥ 0.29 mm, but at the full spigot-down tilt a ring tooth heel passes 0.060 mm from the start of the bearer cone (required 0.2; no contact) | same |
| The rotor stays seated both ways | M | quasi-static LP: unilateral roller and bearer contacts, roller drag, tooth friction ±, CoM ± 2.5 mm, all rotor angles | worst critical μ 0.58 (target 0.5) | same |
| Rigid joints do not interfere | S | exact booleans inside each rigid group | 0.0000 mm³ over 85 pairs | same |
| Nothing collides over the full repeat | S | 900 poses at 2° of crank, FCL, by contact class | 0 collisions, 0 penetrations; free ≥ 1.53 mm; fits ≥ 0.15; guards ≥ 0.46 | same |
| …also at every tolerance extreme | S + M | 18 cases (backlash, 14 crank extremes with the rotor at rest, every segment at full fit yaw) × 180 poses | 0 collisions; free ≥ 0.88 mm; **2 flagged contacts**: the two backlash cases turn the rotor by exactly half the backlash, so the teeth touch by definition (case to be set 0.04 mm short of contact) | same |
| Segments keep their seams | S | one segment turned about its tenon, neighbours fixed | touches at 0.53°; its fit would allow 1.64° (the key's clamp holds it) | same |
| Every assembly step is possible | S | 9 paths walked on the meshes, the moved part against everything, rotor resting where it would | all clear | same |
| Every part prints without support | S | layer-on-layer reach and steep-facet regions of every exported STL | production parts: reach ≤ 1.03 mm, except **the stand: 3.81 mm** at the lower outer corner of each roller-fork block (0.5 mm², fix in v0.4.1); largest drooping region 2.6 mm²; two coupons flagged by the facet screen (bore crowns, faces at exactly 60°) | same |
| No sliver on a functional part | S | wall thickness by rays to the opposite face | every functional production part under 1 mm² below 0.6 mm (largest 0.05 mm², crankshaft); knife edges on the stand 82 mm² and hood 13 mm² (cosmetic); the line fails only because the fork coupon (a crop of the fork, with the same edges) is counted; v0.4.1 limits the rule to production parts | same |
| Band follows the reference surface | S | 156 exact sections | max error 1.49°, rms 0.74° (target ≤ 5°) | same |
| Fits in the envelope | S | bounding box over the cycle incl. crank sweep | 191.6 × 172.0 × 166.8 mm | same |
| STL files are sound and match the BOM | S | re-import: watertight, one body, volume within 1 %; manifest = assembly = BOM | 24 production + 2 rig + 9 coupon files | `output/release/manifest.json` |
| Stable on the desk | E | centre of mass vs footprint | CoM 78 mm inside the rim; ≈ 1.6 N push at the top starts tipping | `VALIDATION_RESULTS.md` |
| Light to crank | E | seating model, μ 0.2–0.45 | 0.2–0.5 N at the handle | same |
| Pinion is the weak link | E | Lewis bending at an assumed 20 MPa | ≈ 0.59 N·m at the crank | `MECHANISM.md` |
| Mass | E | volume × 1.24 g/cm³ × assumed solidity | ≈ 356 g | manifest |
| All fit clearances; the hood's settle | A | `config.Fits`: rotating 0.20, snug 0.10, press 0.05, axial 0.15; hood 0.15 per face, settle 0.43 mm | to be replaced by coupon and rig results | `calibration/` |
| It works when printed | P | — | **no data** | `PHYSICAL_TEST_LOG.md` (empty) |

The collision sweep is sampled, not a continuous proof. Mesh distances carry about ±0.05 mm.
The printability checks are geometric screens, not a slicer. `VALIDATION.md` lists every
limit.

## Printing in one table

PLA+, 0.4 mm nozzle, no supports, no other material. Starting values, not measured ones. On
your Centauri Carbon 2, use the same PLA+ profile for coupons and parts, and moderate speeds
for the precision parts (`PRINT_GUIDE.md`).

| Part | Qty (+spares) | Colour group | Layer | Walls | Infill | Brim | On the bed |
|---|---|---|---|---|---|---|---|
| band_01 … band_12 | 1 each | blue 01–06, purple 07–12 | 0.20 | 3 | 15 % | yes | numbered joint face |
| track_ring | 1 | gray | 0.16 | 4 | 40 % | yes | plain front face, teeth up |
| stand | 1 | charcoal | 0.20 | 4 | 15–40 % | no | as modelled |
| crank_cap (hood) | 1 | charcoal | 0.20 | 4 | 25 % | yes | flat rear face |
| roller | 2 (+1) | gray | 0.16 | 4 | 100 % | no | flat face |
| pinion | 1 (+2) | gray | 0.16 | 4 | 100 % | yes | collar |
| crank_sleeve | 1 | gray | 0.16 | 4 | 100 % | no | flat flange |
| crankshaft | 1 | gray | 0.20 | 4 | 100 % | yes | a hex flat |
| knob | 1 | accent | 0.20 | 3 | 30 % | no | open end |
| tusk_key | 12 (+3) | accent | 0.16 | 4 | 100 % | no | flat face |
| pin_cap, pin_shaft, pin_roller | 1 (+1), 1 (+2), 2 (+2) | accent | 0.16 | 4 | 100 % | no | print flat |

Full guide, plates and slicer notes: `PRINT_GUIDE.md`. Quantities and masses: `BOM.csv`.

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
| Independent reviews | `docs/reviews/` |
| Source | `src/ouroboros/`, `tests/`, `scripts/` |

## Rebuild and verify everything with one command

```bash
make all
```

It needs [uv](https://docs.astral.sh/uv/), ffmpeg, and Xvfb when headless. It:
- creates the locked environment (Python 3.12);
- exports every file and runs the full validation (about an hour) and the complete test
  suite;
- renders, and writes the release archive `output/OUROBOROS-v0.4.0-DIGITAL-PROTOTYPE.zip`.

Single steps: `make build`, `make validate`, `make test-all`, `make render`.

## Unresolved risks (all need the physical gates)

| # | Risk | Why it is open | How it gets closed |
|---|---|---|---|
| 1 | Printed fits differ from the assumed clearances | no printer data | coupons → `config.Fits` → regenerate |
| 2 | The hood settles more or less than modelled (0.43 mm along its ramp): the pinion then sits lower or higher | two printed 45° faces and a pin fit | the bearer keeps the mesh depth; the notch allows ~0.9° of rotor tip; rig check of the hood and the notch gap |
| 3 | Band seams close if a tusk key loosens: a segment turns about its tenon (touches its neighbour at 0.53°, fit allows 1.64°) | the key's clamp holds it; PLA relaxes | re-seat the keys after the first week; key coupon |
| 4 | Rollers or the rim's V print rough: ticking, uneven drag | printed profiles | fork and rim coupons; rig |
| 5 | Sculpture is light (≈ 356 g): a small push at the top tips it, and the handle force can skid it | geometry + mass | bumper pads, more plinth infill; commissioning check |
| 6 | Pinion tooth strength | estimate only | deliberate replaceable weak link, 2 spares |
| 7 | Warped ring or stand (large flat parts) | printer dependent | cool on the bed; rig ring first |
| 8 | Knife edges on the stand and hood where cut volumes meet | cosmetic | listed in `VALIDATION_RESULTS.md`; trim |
| 9 | Seating relies on the friction model (μ assumed) | analysis, not test | stage 6 of commissioning: crank both ways with no hand on the rotor |

## Independent review (stage 08)

Stage 08 asks for a skeptical independent audit, fixes for every critical and major issue
(or a blocked release), and a re-run after edits. It was done twice, each time by a separate
reviewer agent. Each worked on a read-only clone, reproduced the build, and ran its own exact
OpenCascade and mesh checks rather than relying on the project's tests. Both reports are in
`docs/reviews/`.

### First review (v0.3.0): downgraded to DIGITAL PROTOTYPE

The reviewer reproduced the build byte for byte. It then found that the evidence covered only
the nominal pose:

| ID | Finding (short) | What v0.4.0 changed | Evidence now |
|---|---|---|---|
| C1 critical | the crank shaft could slide 1.2 mm towards the sculpture and jam the teeth | the pinion's toe face stops 0.15 mm off a cheek bearing; hub → sleeve flange → tower stop it 0.30 mm out; the arm is never a stop; two bearings straddle the pinion | second review: stops at exactly −0.150 / +0.300 mm; exact mesh at all 14 crank extremes, clearances 0.05 mm looser, 0 mm³ |
| M1 major | gravity seated the ring 0.38 mm into mesh, beyond the backlash; the verdict ignored the mesh hits | two V rollers + a **pitch-cone bearer**: the ring rests on the pinion, so the gears set the depth; every penetration now fails the verdict | second review: resolved within the modelled clearances (free play 0.93–1.02° in drawn, end-float and settled poses) |
| M2 major | the rotor climbed out of its sliding shoes above μ ≈ 0.2 in one direction | rolling V rollers; bearer; seating LP for both directions | second review: the climb-out is gone, but the margin is overstated (N2 below) |
| M3 major | whole-pair exclusions hid real minima | classes by surface: contact zones, fits, guards, free | second review: largely resolved (residual N5) |
| M4 major | printability could not see steep overhangs | facet-angle screen; 45° heel cone on the pinion; band bevels in the print frame; wall-thickness screen | second review: resolved |
| M5 major | joints 0.11 mm at the inner edge; segments located by one wedge | constant 0.40 mm offset-plane joints; 9 × 15 mm clamped foot; segment-play check; full-yaw sweep | second review: partly resolved (yaw still relies on the key's clamp) |
| m1–m9 minor | interpreter, assembly steps, chamfers, stale figures and text, animation sampling, thin features | `.python-version`; ASSEMBLY rewritten; bed chamfers on precision faces; figures and text regenerated; 144-frame animation; thickness screen | second review: m1–m5 and m7 resolved. m6 (figures) and m8 (animation) were still stale or aliased at the reviewed snapshot and are regenerated here (144 frames, full-rate GIF). m9: the cross-pin bridge is fixed; the stand and hood knife edges remain (cosmetic, listed) |

### Found while re-validating the fixes (before the second review)

- **The lip reached the tooth heels.** The crank's end float and tilt slide the bearer up to
  0.48 mm under the ring's lip, which started only 0.30 mm past the pinion's tooth heels. The
  lip contact now starts 0.6 mm past them, relieved at 45°, with an 0.8 mm root (D34).
- **The hood settles 0.43 mm.** Its weight drops it onto its ramp, and weight plus crank load
  slide it down the ramp until the vertical cap pin binds. With the 0.25 mm notch the ring
  would have hung on the notch in service, so the notch was opened to 0.75 mm (D35). The
  enlarged notch block then overlapped the hood by 3.8 mm³, and the hood is now cut clear of
  it.
- **The first tolerance poses were unreachable.** They tilted the shaft about its bearing
  mid-points and moved the sleeve with the shaft, which showed false fit penetrations. The
  poses are now solved from the real bearing gaps (D32), and the rotor's rest pose from exact
  surfaces (D33).
- **Thin features.** The new thickness screen found the 0.40 mm lip root, a 0.40 mm floor
  under each roller pin, and a 0.65 mm bridge over the pinion's cross pin. They are now
  0.8, 0.8 and 1.15 mm.

### Second review (v0.4.0, snapshot `3391571`): keep DIGITAL PROTOTYPE

> "v0.4.0 is much closer than v0.3.0. The bearer redesign works in principle." C1, M1 and M4
> resolved; M2 and M3 largely; M5 partly.

New findings:

- **N1 (process, major).** The v0.4.0 evidence (validation report, renders, figures) was not
  yet in the reviewed snapshot. *This release adds it:* full validation, renders and figures
  regenerated from the final code.
- **N2 (analysis, major).**
  - The ring rests on the bearer with only 0.24–0.55 N.
  - The seating gate "seated both ways up to μ 0.5" holds tooth friction at 0.30 while it
    scans roller friction to 0.5. With tooth friction 0.4 or 0.5 the same LP fails (critical
    μ 0.50, 0.44).
  - Once the bearer unloads, the ring lifts towards the notch: a shallower mesh, and sliding
    in the notch.
- **N3 (analysis, major).** In the settled service pose the rim runs about 0.17 mm from the
  notch's rear flank (0.11–0.16 mm by the project's own rest solver), not "about half a
  millimetre on both sides".
- **N4 (model gap, minor, could be major).** The tolerance model holds the two snug hex fits
  rigid and never tries the largest tilt at full outward end float. The reviewer's cruder
  stacking cuts the play to about 0.01° or binds, though it could not show those poses are
  reachable.
- **N5–N10 (minor).**
  - N5: the fit class still covers whole parts.
  - N6: the roller pins are held by friction only.
  - N7: band-to-band contact is not checked in the yaw cases.
  - N8: the lip's contact face prints as a 1–2 layer terrace.
  - N9: the GIF seams crawled backwards (*fixed here*: 144 frames, full-rate GIF).
  - N10: the `pyproject` version.

The final validation of this release (`VALIDATION_RESULTS.md`) reports **BLOCKED**. Four checks
fail:

1. **Surface clearance (real, design).** At the full spigot-down tilt, a ring tooth heel
   passes 0.060 mm from the start of the pinion's bearer cone (required 0.2 mm; no contact).
2. **Printability.**
   - Real, minor: the lower outer corner of each roller-fork block overhangs 3.8 mm
     (0.5 mm²; limit 3 mm).
   - Screen definition: two coupons are flagged by the facet screen. One is the crowns of
     Ø10 horizontal bores, which print as short bridges; the other is hex faces at exactly
     60°.
3. **Thin walls (rule definition).** Only the fork coupon fails, a crop of the fork with the
   same cosmetic edges. Every functional production part passes.
4. **Tolerance cases (case definition).** The two backlash cases turn the rotor by exactly
   half the backlash, so the teeth touch by definition. Every other case is clean.

Items 2–4 are fixed in v0.4.1 together with item 1, followed by a fresh validation run.

### Label decision

**DIGITAL PROTOTYPE.** The mechanism is sound in principle and every critical finding of the
first review is fixed and verified. But N2, N3, N4, the residual of M5, and the tooth heel
clearance at full tilt are open design margins. Fit calibration alone cannot close them.

What you can do now:
- **Print the calibration coupons.** They do not depend on any open item, and their
  measurements are needed for every next step.
- **Hold the sector rig and the full set** for v0.4.1. Its fixes change rig parts (the ring's
  teeth, the tower notch).

### The path to PRINT-READY PROVISIONAL (v0.4.1)

1. Trim the ring's teeth 0.25 mm at both ends, so the tooth ends clear the pinion's bearer
   and toe by ≥ 0.2 mm at every extreme. Support the fork blocks' outer corners. Set the
   backlash cases 0.04 mm short of contact, add a small angle tolerance to the facet screen,
   and limit the thin-wall and support gates to production parts (coupons listed).
2. Make the tower notch asymmetric: rear flank ≥ 1.0 mm, so the settled service pose keeps
   ≥ 0.3 mm. Gate that in the verdict and correct ASSEMBLY §5.
3. Make the seating gate use one friction value for teeth and rollers, with bearer traction of
   either sign. Raise the bearer preload (roller positions) or cut roller drag until it passes
   at μ 0.5, or state a lower μ with dry PTFE and a rig friction test as a hard gate.
4. Add the hex fits and the hood's rotation as LP variables, plus a "float out, then tilt"
   stage; re-run the exact mesh.
5. Check band-to-band contact in the segment-yaw cases, or add a second locating feature.
6. Retain the roller pins (a head, or a measured press fit); align the package version.
7. A third independent review.

## Version

`0.4.0`, label DIGITAL PROTOTYPE. No version tag: a tag follows verification (v0.4.1 and the next review). The label changes to PHYSICALLY
VERIFIED only when the owner confirms gate G5 (`COMMISSIONING.md`). Until then no document
here claims a successful print.
