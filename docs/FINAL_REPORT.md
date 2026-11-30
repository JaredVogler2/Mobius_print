# OUROBOROS — final report (stage 08)

**Release label: PRINT-READY PROVISIONAL — version 0.4.4 (sixth independent review, snapshot
`e6bbac4`).** The fifth independent review found the label justified for v0.4.3 (snapshot
`0e5e1eb`), with seven minor findings. v0.4.4 fixes
them in the model and the CAD: the key's stroke estimate counts the gaps it closes first and
every friction, the key has 2 mm more stroke and a `key_fit` adjustment, and the hood model
includes the couple of an axial knob force. Its full validation passes every digital check
(37 of 37, `VALIDATION_RESULTS.md`), and the sixth, focused review confirmed that the label
carries over, with six minor findings (last section). Every fit is still an
assumed value. **Never printed, never physically tested.**

| Label | Meaning | Is this release there? |
|---|---|---|
| DIGITAL PROTOTYPE | CAD exists, mechanism proven on solids, not ready to print the full set | v0.3.0–v0.4.2 |
| **PRINT-READY PROVISIONAL** | printable files, BOM, guides and digital evidence complete; every fit is an *assumed* value | **this release: v0.4.3 (fifth review) and v0.4.4 (sixth review, snapshot `e6bbac4`)** |
| PHYSICALLY VERIFIED | a real printed assembly has run its full motion and the owner confirmed it | **no — nothing has been printed** |

## Start here (owner)

1. Look: `output/renders/view_hero.png`, `output/renders/contact_sheet.png` (one full repeat;
   the knot reads differently through the turn), `output/renders/loop_hero.gif`,
   `output/renders/exploded_rear.png`.
2. Your printer is an ELEGOO Centauri Carbon 2 with ELEGOO PLA+. Read `PRINT_GUIDE.md`, "Your
   printer and filament": everything fits, one 1 kg spool is enough, and the PETG is not
   used. Print the coupons with the exact profile you will use for the parts.
3. Print the coupons now: `calibration/stl/` → follow `calibration/MEASUREMENT_SHEET.md`. If you
   already printed coupons for an earlier version, their results still count, except the fork
   coupon if it was printed before v0.4.2 (larger roller, D-shaped pin hole): reprint it. No
   coupon changed in v0.4.3.
4. Fill in `calibration/measurements.yaml` and send it back. I adjust the clearances and
   regenerate.
5. Then the sector rig (`docs/RIG.md`), the full set (`docs/PRINT_GUIDE.md`,
   `output/release/stl/`, `docs/BOM.csv`), assembly (`docs/ASSEMBLY.md`) and commissioning
   (`docs/COMMISSIONING.md`), once the label allows it (`STATUS.md`).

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
| Slats / printed segments | 60 flat slats (3° steps) in 12 segments of 5, joints 1.0 mm (as wide as the slat seams), each located by a clamped seat: two pads and a V rib |
| Drive | crank → hex shaft → bevel pinion 16 T → bevel ring gear 80 T (module 1.5) → 12 tusk tenons → 12 segments |
| Ratio / repeat period | 5 crank turns = 1 turn of the band = one full repeat (colours included) |
| Rotor support | 88° V rim Ø126 on **two V rollers** (Ø32, at ±40°); the ring's lip rests on the pinion's **pitch-cone bearer**, so the mesh depth is set by the gears; plane leaning back 45° |
| Crank | axis 53.4 mm above the desk, handle radius 18 mm, on the right; two bearings straddle the pinion; end float −0.15 / +0.30 mm; backlash 1.2° at the handle |
| Base | round plinth Ø172 × 12 mm, A-frame legs with roller forks, bottom post with catcher, crank tower with notch and a hood clamped by a wedge key |
| Parts | 37 printed (24 unique designs): stand, hood, hood key, 2 rollers + 2 pins, track ring, 12 segments, 12 tusk keys, pinion, sleeve, crankshaft, knob, shaft pin |
| Mass (estimate) | ≈ 443 g (stand at 40 % infill) |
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
- `DECISIONS.md`: D1–D62.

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
| Gear pair is conjugate | S | exact boolean of the tooth solids at 5 phases; bisection for free play | 0.000 mm³ interference; play 1.20° of crank (design 1.19°); transmission error ±0.031° | same |
| The ring rests on the pinion's bearer | S | exact distance and boolean, bearer cone vs ring lip | 0.0000 mm, 0.0000 mm³ | same |
| The mesh survives every crank extreme | S + M | 34 extremes (pure motions, tilt/yaw mixes every 30°, float then tilt or mix) of a three-body crank model (shaft, pinion and sleeve in their hex plays; the hood clamped by its key, anywhere within its axial play), plus the mixes every 5° over ±15° round the two least-play directions of each float family (22 more), with every clearance 0.05 mm larger; rotor at rest on rollers (back in their fits) and bearer; exact booleans incl. both root lands; the worst case again at nine phases | 0.0000 mm³; play ≥ 0.194° (dir_305; 0.194° over nine phases; 30° cases alone 0.231°; full-float family 0.269°); tip clearance ≥ 0.217 mm; no lip overlap; rim ≥ 0.358 mm from the catcher | same |
| The rim clears the tower notch in service | S + M | rotor rest pose at each envelope crank extreme, rollers back in their fits | ≥ 0.393 mm (required 0.3) | same |
| Contact parts touch only where meant | S | zone sub-solids, FCL on 0.01 mm tessellations, nominal and the 34 envelope extremes | ≥ 0.235 mm (required 0.2) | same |
| The pinion clears its housing | S | pinion minus spigot and end face vs tower and hood, nominal and the envelope extremes | ≥ 0.248 mm (required 0.2) | same |
| The hood stays seated | M | rigid-body statics of hood and key after an assumed 30 N push (the stand carries the key: its back on a land, its tail in a channel), six equations per body, friction pyramids at every face, friction 0.2–0.4 on the key and pads alike; knob force in 62 directions incl. along the crank, an axial force with its couple about the crank arm (arm every 30°); the key's stroke with the gaps it closes first, at every friction; free play without preload bounded separately | at rest from μ 0.022 (required ≤ 0.10); 7.1–8.6 N on the knob in the weakest direction (required 4.0; frictionless pads 4.1); refined directions ≤ 5.8 % lower (6.87 N); key self-locks ×8.3, ≤ 24 MPa; stroke 3.9–7.3 mm ±1.2, deepest 8.5 (budget 9.5; taper over the band to 10.5), head 5.2–8.6 mm above the roof (4.0–9.8 with scatter); without preload the bearings move ≤ 0.32 mm (0.034 into the mesh; 0.64 / 0.089 with the CAD offsets open) | same; `scripts/hood_free_play.py`, `scripts/knob_directions.py` |
| The rotor stays seated both ways | M | quasi-static LP, one μ for rollers and teeth (tooth friction along the profile), either tooth flank, bearer friction not relied on, CoM ± 2.5 mm, every 30° of rotor | worst critical μ 0.538 (target 0.5); lightest seat 0.132 N at zero friction (required 0.05) | same |
| Rigid joints do not interfere | S | exact booleans inside each rigid group | 0.0000 mm³ over 85 pairs | same |
| Nothing collides over the full repeat | S | 900 poses at 2° of crank, FCL, by contact class, the rotor at rest with the rollers back in their fits | 0 collisions, 0 penetrations; free ≥ 1.21 mm; fits ≥ 0.15; guards ≥ 0.57 | same |
| …also at every tolerance extreme | S + M | 32 cases (backlash 0.04 mm short of contact, the crank extremes with the rotor at rest, band yaw and tilt cases with the joints measured) × 180 poses | 0 collisions, 0 penetrations; free ≥ 1.15 mm; fits ≥ 0.05; guards ≥ 0.52; band joints ≥ 0.29 mm | same |
| Segments keep their seams | S | seat tolerance (a 0.05 mm rib error) vs the yaw and tilt that close a joint, every segment | clamped ±0.28° yaw, ±0.30° tilt; a joint closes at 1.34° yaw (required 0.55°) and 0.79° tilt (required 0.60°) | same |
| Every assembly step is possible | S | 9 paths walked on the meshes, the moved part against everything, rotor resting where it would | all 9 clear | same |
| Every part prints without support | S | layer-on-layer reach and steep-facet regions of every exported STL | production parts: reach ≤ 2.52 mm (the hood key's slot, a 5 mm bridge), no drooping region over the limit; rig parts and coupons listed | same |
| No sliver on a functional part | S | wall thickness by rays to the opposite face; knife edges mapped against the bearing faces | every functional production part clear; knife edges on the stand and hood listed, none on a bearing face | same |
| Band follows the reference surface | S | 156 exact sections | max error 1.49°, rms 0.74° (target ≤ 5°) | same |
| Fits in the envelope | S | bounding box over the cycle incl. crank sweep | 191.6 × 172.0 × 166.8 mm | same |
| STL files are sound and match the BOM | S | re-import: watertight, one body, volume within 1 %; manifest = assembly = BOM | 24 production + 2 rig + 9 coupon files | `output/release/manifest.json` |
| Stable on the desk | E | centre of mass vs footprint | CoM 77 mm inside the rim; ≈ 2.0 N push at the top starts tipping | `VALIDATION_RESULTS.md` |
| Light to crank | E | seating model, μ 0.2–0.45 | 0.18–0.40 N at the handle | same |
| Pinion is the weak link | E | Lewis bending at an assumed 20 MPa (crowning concentrates load at mid-face: optimistic) | ≈ 0.53 N·m at the crank | same |
| Mass | E | volume × 1.24 g/cm³ × assumed solidity | ≈ 443 g | manifest |
| All fit clearances; the hood key's push and friction | A | `config.Fits`: rotating 0.20, snug 0.10, hex 0.05, press 0.05, axial 0.15; key pushed home with 30 N (3 kg), friction 0.2–0.4 | to be replaced by coupon, rig and commissioning results | `calibration/` |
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
| stand | 1 | charcoal | 0.20 | 4 | 40 % | no | as modelled |
| crank_cap (hood) | 1 | charcoal | 0.20 | 4 | 25 % | yes | flat rear face |
| roller | 2 (+1) | gray | 0.16 | 4 | 100 % | no | flat face |
| pinion | 1 (+2) | gray | 0.16 | 4 | 100 % | yes | collar |
| crank_sleeve | 1 | gray | 0.16 | 4 | 100 % | no | flat flange |
| crankshaft | 1 | gray | 0.20 | 4 | 100 % | yes | a hex flat |
| knob | 1 | accent | 0.20 | 3 | 30 % | no | open end |
| tusk_key | 12 (+3) | accent | 0.16 | 4 | 100 % | no | flat face |
| key_hood | 1 (+1) | accent | 0.16 | 4 | 100 % | no | on its side |
| pin_shaft, pin_roller | 1 (+2), 2 (+2) | accent | 0.16 | 4 | 100 % | no | print flat |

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
- exports every file and runs the full validation (about 175 minutes) and the complete test
  suite;
- renders, and writes the release archive `output/OUROBOROS-v0.4.4-<label>.zip`.

Single steps: `make build`, `make validate`, `make test-all`, `make render`.

## Unresolved risks (all need the physical gates)

| # | Risk | Why it is open | How it gets closed |
|---|---|---|---|
| 1 | Printed fits differ from the assumed clearances | no printer data | coupons → `config.Fits` → regenerate |
| 2 | The hood key is pushed home with less than the assumed 3 kg, friction is above 0.4, or the clamp relaxes (PLA creep) | a hand-pushed printed wedge | the stand carries the key and it self-locks, so the hood cannot back out: without preload its bearings can move ≤ 0.32 mm (0.64 with the CAD offsets open), and the rotor rides the bearer; with 3 kg and friction 0.2–0.4 it holds 7.1–8.6 N on the knob in its weakest direction, in proportion to the push; the rig checks the head height, the pull and the hood under 0.5 kg; push it home again after a week and a month |
| 3 | The pinion and sleeve rock on the hex shaft if their printed bores are loose | the model assumes 0.05 mm per flat | the hex coupon picks the tightest hand fit |
| 4 | Rollers or the rim's V print rough: ticking, uneven drag | printed profiles | fork and rim coupons; rig |
| 5 | Sculpture is light (≈ 443 g): a small push at the top (2.0 N) tips it, and the handle force can skid it | geometry + mass | stand at 40 % infill or more, bumper pads; commissioning check |
| 6 | Pinion tooth strength | estimate only | deliberate replaceable weak link, 2 spares |
| 7 | Warped ring or stand (large flat parts) | printer dependent | cool on the bed; rig ring first |
| 8 | Knife edges on the stand and hood where cut volumes meet | cosmetic: mapped, none on a bearing face | listed in `VALIDATION_RESULTS.md`; trim |
| 9 | Seating relies on the friction model: seated up to μ 0.54 with one μ for rollers and teeth (tooth friction along the profile) | analysis, not test | rig handle force; stage 6 of commissioning: crank both ways with no hand on the rotor |
| 10 | The bearer lip's contact prints as a terrace of about one layer (it lies on the ring's pitch cone, 11° from the bed) | geometry of a printed cone | 0.08 mm variable layers over the lip's band (`PRINT_GUIDE.md`); the rig measures the free play at four ring positions |
| 11 | Band seams: 1.0 mm joints read as slightly wider than v0.4.1's 0.5 mm | design choice (D53): as wide as the slat seams, open at twice the seat tolerance | owner's judgement against the reference picture after the rig's three segments |

## Independent review (stage 08)

Stage 08 asks for a skeptical independent audit, fixes for every critical and major issue
(or a blocked release), and a re-run after edits. It has been done for v0.3.0, v0.4.0, v0.4.1,
v0.4.2 and v0.4.3, and as a focused re-review for v0.4.4, each time by a separate reviewer
agent. Each worked on a read-only clone, reproduced
the build, and ran its own exact OpenCascade and mesh checks rather than relying on the
project's tests. The reports are in `docs/reviews/`.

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

v0.4.0's own final validation reported **BLOCKED** on four checks:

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

All four are closed in v0.4.1 (below).

### v0.4.1: what changed for the second review's findings

| ID | Finding (short) | What v0.4.1 changed | Evidence now (v0.4.1 validation) |
|---|---|---|---|
| N1 process | the v0.4.0 evidence was not in the reviewed snapshot | v0.4.0's evidence was committed after the review; v0.4.1's validation, renders and figures are generated from the final code and committed with it | `output/reports/validation.json`, `VALIDATION_RESULTS.md`, `output/renders/`, `docs/images/` |
| N2 major | seating gate held tooth friction at 0.30; bearer preload 0.24–0.55 N | one μ for rollers and teeth, either tooth flank, bearer friction not relied on, plus a zero-friction seat load (D41); rollers at ±40°, wheel r 14, 88° rim V (D40) | worst critical μ 0.547 (target 0.5); lightest seat 0.135 N at zero friction; bearer 0.52–0.54 N at μ 0.3 |
| N3 major | rim 0.17 mm from the notch in the settled pose | asymmetric notch: rear flank 1.40, front 0.75 mm (D42); gated at ≥ 0.3 mm at every crank extreme, with every clearance 0.05 mm larger | smallest rim-to-notch gap 0.353 mm over 18 extremes |
| N4 minor/major | tolerance model held the hex fits rigid, ignored the hood's turning, never tried tilt at full float | five-body crank model: shaft, pinion and sleeve in their hex plays, hood free on its pin; float-then-tilt cases (D43); hex fits 0.05 mm (D44); crowned pinion, toe tip relief, backlash 0.25 mm (D45) | extremes (envelope): tilt +2.5 / −2.8°, yaw ±2.8°; interference 0 incl. root lands; free play ≥ 0.119° per side; tip clearance ≥ 0.158 mm |
| N5 minor | fit class covered whole parts | the pinion's teeth, bearer, collar and hub checked against the tower and hood (D48) | ≥ 0.237 mm (required 0.2) |
| N6 minor | roller pins held by friction only | pins enter from the front and rest on a blind floor in the rear cheek; the stand leans back, so gravity keeps them home (D47) | `tests/test_checks.py::test_roller_pins_rest_on_their_floor`; assembly path walked |
| N7 + M5 | segment yaw relied on the key's friction; band joints not checked in the yaw cases | V-seat: the key clamps a radial V rib into a V groove in the ring; joints 0.50 mm; slot 0.25 mm along the ring (D46); band joints measured in the yaw cases | a joint closes only at 0.66°, twice the 0.25° a 0.05 mm rib error gives is 0.50°; yaw cases: joints ≥ 0.14 mm |
| N8 minor | the lip's contact prints as a 1–2 layer terrace | not changed: the contact must lie on the ring's pitch cone, 11° from the bed. The rig ring carries the real lip and bearer, so its backlash measurement checks the depth | `RIG.md` test 3 |
| N9 minor | GIF seams crawled backwards | 144 frames per repeat, every frame in the GIF (D36) | `output/renders/loop_hero.gif` |
| N10 minor | package version 0.3.0 | aligned: 0.4.1 in `config.py`, `pyproject.toml`, `uv.lock` | — |

Found while closing them (before the third review):

- **The bigger model found bigger extremes.** With the hood free to turn on its single pin
  and the hex plays included, the crank tilts and yaws up to about 2.8°. At the first
  attempt the teeth jammed at full yaw and the tip clearance fell to 0.03 mm at full toe-in
  tilt: hence the crowning, the toe tip relief and the 0.25 mm backlash (D45).
- **The ring lip's ends** then came within 0.15–0.17 mm of the pinion's bearer ends: the lip
  now starts 0.9 mm past the pinion's tooth ends, the ring's heel is trimmed 0.35 mm, and the
  pinion steps down 0.5 mm behind its bearer (D38). Every non-contact zone keeps ≥ 0.30 mm.
- **The far roller's front flank** was nearly slack at ±45° and went negative at ±39°: the
  roller position alone could not raise the bearer load and keep both flanks loaded, which is
  why the rim V is now 88° (D40).
- **The shoulder of each band segment's web** still touched the ring after the foot was
  lifted for the V-seat; it is lifted too.

v0.4.1's full validation (`VALIDATION_RESULTS.md`): **DIGITAL CHECKS PASS** (35 of 35 checks, 70 minutes).

### Third review (v0.4.1, snapshot `0c43410`): keep DIGITAL PROTOTYPE

> "PRINT-READY PROVISIONAL is not yet justified, but it is now close." The second review's
> conditions were met (N1 fully), the build reproduced byte for byte, and the reviewer's own
> mesh check matched the project's within 0.04° of play. What blocked the label were three
> places where a gated claim rested on a freedom the model left out.

| ID | Finding (short) | What v0.4.2 changed | Evidence now (v0.4.2 validation) |
|---|---|---|---|
| T1 major | the crank model was incomplete: the cap pin could tilt in its 11.5 mm blind hole, every printed pin carried a 0.25 mm print flat, combined tilt+yaw poses were never tried; under the 0.05 mm envelope this left 0.03–0.11° of play and 0.20 mm at the notch | **hood key** (D50): a 1:12 wedge drives the hood into the tower's V onto two seat pads and holds it with preload; the cap pin and the hood's freedoms are gone (three-body model); tilt/yaw mixes every 30° at free and full float, 34 cases (D51) | extremes at the envelope: tilt -1.76…+1.75°, yaw -1.75…+1.75° (were ±2.8°); free play ≥ 0.231° per side (≥ 0.219° at the 24 extremes between the 30° directions); tip clearance ≥ 0.217 mm; notch ≥ 0.393 mm; hood seated to 5.6 N on the knob in its worst direction (3 kg push, friction 0.4; D58) |
| T2 major | the rotor rest kept the rollers at their drawn place; in their own fits the ring sat 0.39 mm lower and the "never touched" catcher was 0.108 mm away (0 with a pin flat facing the load) | rollers sit back in their fits in every rest pose and in the sweep, with the parts moved; catcher 1.0 mm; roller pins keyed by D holes, flat along the ring (D52) | catcher ≥ 0.36 mm at every envelope crank extreme (rollers back in their fits, every clearance 0.05 mm larger); notch and catcher ≥ 0.57 mm over the full-cycle sweep |
| T3 major | the tusk key pulled 5.1 mm from the single V rib while the foot stood 0.15 mm off the ring: every segment tipped 1.3°, ±0.43° per 0.05 mm seat error; joints touched at 0.39–0.68° | two seat pads at the foot's joint end, the rib at the far end of a 12 mm foot, the key's pull between them (9.5 mm apart); 1.0 mm joints; tilt added to the segment gate (D53) | clamped ±0.30° tilt and ±0.28° yaw; joints close only at 0.79° tilt and 1.34° yaw (twice the tolerance: 0.60° and 0.55°) |
| T4 minor | with tooth friction along the profile the seating margin fell to μ 0.495 | profile friction in the model; rollers r 16 (D54) | worst critical μ 0.539; lightest seat 0.132 N |
| T5 minor | zone and housing gates ran at the drawn poses (lip 0.145, housing 0.154 mm at the envelope) | both gates at the same envelope poses as the mesh check (D51) | zones ≥ 0.235 mm, housing ≥ 0.250 mm (required 0.2) |
| T6 minor | the lip's contact prints as about one layer (N8) | 0.08 mm variable layers over the lip's band; the rig measures the free play at four ring positions (D57) | band 9.59–9.71 mm above the bed (`VALIDATION_RESULTS.md`, minimum features) |
| T7 minor | the roller pins cannot be drawn out with pliers | ASSEMBLY: tip the stand forward until the pin slides out; warning not to tip the sculpture | `ASSEMBLY.md`, Service |
| T8 minor | stale hand-typed numbers in the documents | regenerated from this validation | this report, `MECHANISM.md`, `ARCHITECTURE.md`, `PRINT_GUIDE.md` |
| T9 minor | light: 1.6 N at the top tips it | stand at 40 % infill (D56); bumper pads recommended | 2.0 N push at the top to tip |
| T10 minor | the assembly STEP's colour records came out in a different order on each build | STEP files canonicalised (D55) | two separate builds give byte-identical STEP files |

Found while closing them:

- **The rest pose with the rollers in their fits needs the rollers moved too.** The first
  tolerance sweep saw the rim inside the drawn rollers; every check that rests the rotor now
  moves the rollers and pins by the same fit offsets (`assembly.build(roller_seat=...)`).
- **A wedge needs its two bearings close together.** A key that bore on the hood near the roof
  and on the stand below the ramp would have bent the key (about 100 MPa); its front face bears
  only on a 4 mm band just above the ramp, its back just below.
- **A vertical key cannot reach the pinion tray.** The tray's ramp is 14 mm lower than the
  journal wall's (the crank's large parts slide up it), so the key sits in the journal wall,
  1 mm of stand from the tray, and the hood's outer pad is the last 2 mm of the wall beyond it;
  the cheek pad takes about a quarter of the clamp.
- **The first hood check was optimistic (D58).** It took the assumed 30 N as the clamp and
  applied the lever rule along the clamp only. Modelled properly, the key's band is 6.8 mm
  above the stand's edge behind it, so the key tips back onto the hood's slot at the roof and
  about a sixth of the clamp returns to the hood there. Friction on the key's faces takes most
  of a push: a 2 kg push clamped the hood with only 19–35 N. A push on the knob square to one
  face of the V lifts that face first. With a 2 kg push the hood held only about 3.3 N on the
  knob (2.6 N at friction 0.4), against the required 4.0 N. Now the push is specified as
  3 kg, the key sits 0.5 mm nearer the cheek and the outer pad is narrower; every pad face is
  checked in its friction cone with the knob force in every direction.
- **The first full v0.4.2 validation was BLOCKED (D59).** Run at the envelope poses (D51), the
  zone gate found the ring's lip 0.158 mm from the pinion's tooth-heel edge with the crank
  floated out and tilted up, and the housing gate found the pinion's tooth toe corners
  0.198 mm from the cheek face in the tilt/yaw mixes (both required 0.2). The sweep had rested
  the rotor without re-centring its teeth in their backlash, and the new band-seat grooves
  left knife edges on the ring. Now:
  - the lip starts 0.2 mm further out;
  - the cheek face stands 0.3 mm back outside the pinion's end face;
  - the sweep re-centres the teeth;
  - the grooves end clear of the ring's inner chamfer.
- **The 30° sampling of the tilt/yaw mixes is close, not exact.** The twelve directions
  halfway between, at free and full float (`scripts/crank_directions.py`, the same exact
  check), give free play ≥ 0.219° (at 315°; the gated cases 0.231°), tip clearance
  ≥ 0.218 mm, notch ≥ 0.604 mm and catcher ≥ 0.406 mm: every gate holds there with the same
  margins (`output/reports/crank_directions.json`, removed in v0.4.4 once stale: V6).
- **The hood key's slot prints as a bridge**; the key is 4.8 mm wide so the bridge stays at
  5 mm (reach 2.5 mm, limit 3).
- **The STEP canonicaliser** had to number entities top-down from content-hashed roots: a plain
  hash sort still depended on the order OpenCascade wrote identical entities, and one matrix
  inverse put a −5e−17 into a roller pin's placement on some runs.

v0.4.2's full validation (`VALIDATION_RESULTS.md`): **DIGITAL CHECKS PASS** (37 of 37 checks, 107 minutes). The complete test suite passes on the same code (`pytest --runslow`: 101 passed, 71 minutes).

### Fourth review (v0.4.2, snapshot `3859ba6`): keep DIGITAL PROTOTYPE

> "v0.4.2 closes most of the third review … But T1 is closed only on the premise that the hood
> key clamps the hood motionless, and that premise is not supported." (`reviews/REVIEW_v0.4.2.md`)

The reviewer reproduced the build byte for byte, STEP included (83 of 83 manifest hashes,
122 of 122 tracked output files). The fast suite passed, and the drawn and envelope crank
extremes matched exactly. T2, T3, T4, T5, T7 and T10 were confirmed closed with the
reviewer's own scripts; T6, T8 and T9 were mitigated or improved. **T1 is not closed:**

| ID | Severity | Finding (short) | Checked by the author |
|---|---|---|---|
| U1 | MAJOR | `statics.hood_seat` never balances the hood's moment about the crank axis. The key pushes the hood low at its band and, once tipped back, high at the roof; the stand holds the key at an edge 4.1 mm below the lowest line on which the V pads can react without friction. A complete rigid-body friction model needs μ ≥ 0.11 just to stand still and holds only 1.6 / 2.4 / 3.7 N on the knob (μ 0.2 / 0.3 / 0.4, worst direction rearwards and upwards), against the 4.04 N required and the 9.3 / 7.0 / 5.6 N claimed. Beyond that, hood and key rock together about an axis behind the tower with nothing to stop them | **Confirmed.** Two frictionless faces of a 90° V react through z = z_c + (y_jaw − y_ramp); with the pad faces spanning y 41.74–62.55 the lowest line is z 32.60 mm, and the key's net push acts at about z 28–28.5 mm |
| U2 | MAJOR | The key cannot reach the modelled clamp with its head and pull hole above the roof: the hood's band is drawn at 1:15.5, not the key's 1:12 (a line contact at its top edge), the taper ends 0.65 mm above the band, and tipping back plus bending need 2.8–4.1 mm of travel. The head ends −0.1 to +1.2 mm above the roof (not "about 4 mm"); the pull hole is inside the slot, so the hood cannot be removed as documented | **Confirmed** (code: the band wall runs straight from z0 − 5 mm, where the key's thickness law is clamped, to the band top); the travel figures are the reviewer's beam estimate |
| U3 | minor | the hood's axial position (±0.15 mm between its steps) is not located or modelled | – |
| U4 | minor | the key's bearing band is the underside of a 5 mm bridge in print; the "cosmetic" knife edges lie on bearing faces | – |
| U5 | minor | obsolete v0.4.1 cap-pin files still tracked in `output/release` and `output/rig` | confirmed; deleted with this report |
| U6 | minor | stale v0.4.1 text, and owner numbers that U1/U2 contradict (key proud, hood capacity) | – |
| U7 | minor | the 0.05 mm print tolerance assumed for the band seat is optimistic for 0.13 mm pads | – |
| U8 | minor | STEP bytes depend on export order through OpenCascade's per-session product counter | – |
| U9 | minor | the direction sampling misses the smallest mesh play: 0.194° at 305° (gated 0.231°, coverage set 0.219°), still about 4 × the 0.05° gate | – |

### v0.4.3: what changed for the fourth review's findings

| ID | Change | Result (v0.4.3 validation) |
|---|---|---|
| U1 | The stand carries the key's moment: its back bears on a level land 0.65 mm under the ramp's edge and its 4.2 mm tail runs 8 mm into a channel 0.10 mm off its front wall; the key stands 1.5 mm off the hood behind it. `hoodkey.py`: hood and key as rigid bodies, six equations each, every face as corner points with friction pyramids, the hood's axial steps, knob force in 62 directions incl. along the crank (D60) | at rest from μ 0.021; 7.3 / 9.2 N on the knob in its weakest direction (rearwards and up) at μ 0.4 / 0.2, 18–23× the cranking force; 4.2 N with frictionless pads; refined round the weakest direction ≤ 1.3 % lower (7.24 N; 4.18 N frictionless); without preload the bearings move ≤ 0.33 mm (0.035 mm into the mesh, inside the 0.05 mm envelope) |
| U2 | The band is drawn on the key's 1:12 taper (4 mm, 0.9 mm above the hood's bottom face); the taper (15.0 mm) covers it over the whole 7.5 mm stroke budget; T-head with a pull hole under it; stroke from a compliance estimate; rig and commissioning criteria for the head height and the pull | travel 4.9–5.9 mm ±1.2; head's underside 4.6–5.6 mm above the roof; pull-out about 25–28 N |
| U3 | The hood's axial play (±0.15 mm, ±0.20 at the envelope) is a variable of every crank case | `float_out_tilt_down` reaches −1.55° at the envelope (the reviewer: −1.55°; v0.4.2: −1.41°); every gate still met |
| U4 | Every knife edge on the stand and hood mapped against the bearing faces: the key bears on a land, not on the ramp's 45° edge; the band starts 0.9 mm above the hood's bottom face; the slot's mouth has no sliver; the seat pads stand 0.3 mm off over their first layers and under the roof; the band (a bridge underside) counts as a yielding line in the stroke | no wall under 0.6 mm on any bearing face |
| U5 | The build deletes files it did not write | it removed ten v0.3.0 copies of production parts from `output/rig` |
| U6 | Owner documents regenerated from the corrected models | `ASSEMBLY.md`, `COMMISSIONING.md`, `RIG.md`, `PRINT_GUIDE.md`, `MECHANISM.md`, `ARCHITECTURE.md`, `measurements.yaml` |
| U7 | The segments' seat pads stand 0.28 mm proud (were 0.13; the foot 0.30 mm off the ring); feeler-gauge check of the joints on the rig | joints touch at 0.79° of tilt: seat errors up to about 0.13 mm |
| U8 | Each part's STEP product is named after the part | a part exported alone or twice gives the same bytes (`test_step_export_does_not_depend_on_the_export_order`) |
| U9 | The tilt/yaw mixes are refined to 5° round the least-play direction of each family; the worst case is measured at nine phases | least play 0.194° (dir_305), 0.194° over nine phases (gate 0.05°) |

Found while doing it: the deeper tower put the hood's rear corner 1 mm into the plinth, so it
could not slide out level (the assembly-path test); the hood now stays 0.3 mm above the plinth.

The full validation now takes about 2.7 hours, longer than one background run may last in the
environment that ran it. `ouroboros validate --checkpoint DIR` makes it resumable: every stage
and every mesh and tolerance case is saved as it finishes, under a fingerprint of the package's
source files and the configuration, so a stopped run continues with exactly the same code.
This release's validation was assembled from 2 runs of the same code (`validation.json`, `checkpoint`).

v0.4.3's full validation (`VALIDATION_RESULTS.md`): **DIGITAL CHECKS PASS** (37 of 37 checks,
164 minutes in two runs of the same code). The complete test suite passes on the same code
(`pytest --runslow`: 107 passed, 63 minutes).

### Fifth review (v0.4.3, snapshot `0e5e1eb`): PRINT-READY PROVISIONAL

> "PRINT-READY PROVISIONAL is justified at `0e5e1eb`. v0.4.3 closes both MAJOR findings of the
> fourth review on evidence I reproduced independently." (`reviews/REVIEW_v0.4.3.md`)

The reviewer rebuilt the release byte for byte (83 of 83 manifest hashes, 100 of 100 tracked
output files) and ran the fast suite (101 passed, 6 slow ones skipped). The checkpoint
fingerprint recorded in `validation.json` matches the committed code, settings and libraries,
and the stages carried over between the validation's two runs, the hood seat, the worst mesh
case and a tolerance sweep recomputed without the checkpoint are identical.
- **U1 closed.** On the CAD the key's back bears on the land and its tail in the channel, 1.5 mm
  off the hood behind it, so the stand carries the key's moment. At rest the hood needs no pad
  friction: the only friction needed, μ 0.021, is the wedge's own self-locking.
- **The reviewer's own model,** built from contact faces measured on the meshes, holds 8.2–9.3 N
  on the knob in the weakest direction (project 7.2–9.2 N; required 4.03 N), and reproduces the
  frictionless-pad bound exactly (4.18 N). A 1,200-direction search confirms the weakest
  direction found by `scripts/knob_directions.py`. An all-faces mesh model gives the same
  no-preload free play as `scripts/hood_free_play.py` with the CAD's 0.02 mm offsets closed.
- **U2 closed in substance.** The band is drawn on the taper, its whole 4 mm face touches, and
  the head and pull hole stay above the roof in every case.
- **U3–U9:** U3, U4, U5, U6, U8 and U9 closed; U7 mostly (the pads are still 0.7 mm long along
  the ring).

New findings, all minor:

| ID | Finding (short) | Checked by the author |
|---|---|---|
| V1 | The stroke estimate leaves out the drawn gaps the key closes before it bears on its tail: 0.10 mm of tip-back through the tail's channel clearance, the back wall's 0.02 mm offset, and the pads' offsets on 45° faces, together 1.2 mm more travel. It also uses only the largest band force. With the gaps, the deepest stroke is 7.2–8.5 mm against the 7.5 mm budget, so the gate as coded would fail. Over μ 0.2–0.4 the head ends 2.0–7.6 mm above the roof, wider than the rig's pass band of 3.4–6.8 mm. The head and pull hole stay above the roof, and the taper covers the band to 8.7 mm | **Confirmed** in the code: `key_stroke` closes only the band's and one pad's 0.02 mm offsets before its elastic terms |
| V2 | The documented remedy for a head out of range, a key printed with `crank.key_t` ±0.1, changes nothing where the key bears. The taper is fixed by the tail and the taper's start; only the body above it grows | **Confirmed** in `stand.key_geom` |
| V3 | An axial knob force is applied without its couple about the 18 mm crank arm. With it, the limits are 6.8 / 7.2 / 8.4 N at μ 0.4 / 0.3 / 0.2, and the frictionless-pad bound is 3.84 N | **Confirmed**: `hoodkey._load_vec` applies only the axial share at the end stop |
| V4 | The margin is proportional to the hand push and to a preload that PLA relaxes (4 N at half the preload). The rig's knob check uses about 3 N | agreed (the model is linear in the preload) |
| V5 | With the CAD's 0.02 mm offsets open, the no-preload free play grows to 0.48 mm at the bearings and 0.046 mm into the mesh | not re-run; `hood_free_play.py` closes those offsets |
| V6 | `output/reports/crank_directions.json` is v0.4.2's | **Confirmed** |
| V7 | The direction refinement finds the free family's minimum, not the full-float family's: 0.269° at 310–315°, against the 0.2875° its gated cases show. The global minimum of 0.194° stands | plausible: the refinement window was centred on 0°; not re-run |

### v0.4.4: what changed for the fifth review's findings

| ID | Change | Result (v0.4.4 validation) |
|---|---|---|
| V1 | `hoodkey.key_stroke` first closes the drawn gaps (the band's and the back wall's 0.02 mm offsets, the pads' on 45° faces, the tip-back about the land through the tail's channel clearance), takes every friction's band force and both stiffnesses, and evaluates the lever at the final depth. The key gets room for it: stroke budget 9.5 mm (was 7.5), the taper starting 0.5 mm below the band (was 2.3), so the taper covers the band for 10.5 mm and its start reaches the channel at 10.0 mm; the key is 71 mm long | travel 3.9–7.3 mm ±1.2, deepest 8.5 mm; head's underside 5.2–8.6 mm above the roof (4.0–9.8 with scatter), the pull hole's centre 2.7–8.5 mm; the rig's pass band is that spread |
| V2 | `crank.key_fit` makes a printed key thicker or thinner from its taper's start up (run in over 2 mm), the tail, stand and hood unchanged; the tail's channel clearance is `Fits.snug` | +0.1 mm moves the head 1.2 mm (`test_key_fit_thickens_only_the_printed_keys_taper`); COMMISSIONING, ASSEMBLY and the fault table use it |
| V3 | An axial knob force acts 18 mm off the crank axis: its couple goes to the two bearings, with the crank arm in its worst direction (every 30°) | 7.1 / 7.5 / 8.6 N at μ 0.4 / 0.3 / 0.2; frictionless pads 4.1 N; refined ≤ 5.8 % lower (6.87 N; 3.88 N frictionless) |
| V4 | The rig and commissioning check the hood with about 0.5 kg rearwards and up (the weakest direction), and the key is pushed home again after a week and after a month; the documents state that the clamp is proportional to the push | – |
| V5 | `scripts/hood_free_play.py` gives the bound with the touching faces' 0.02 mm CAD offsets closed and open; the documents add the bearer argument (the mesh depth follows the pinion) | 0.32 mm, 0.034 mm into the mesh (offsets closed); 0.64 / 0.089 mm (open; this simpler model's figure is above the fifth review's all-faces model, 0.48 / 0.046) |
| V6 | The stale v0.4.2 `crank_directions.json` is removed; every report records its version, and a test checks that the evidence set is of one version | `test_reports_carry_the_version_of_the_evidence` |
| V7 | The refinement takes the mixes every 5° over ±15° round the two least-play sampled directions of each float family | 22 refined cases; least play 0.194° (dir_305); full-float family 0.269° (dir_315_out) |

v0.4.4's full validation (`VALIDATION_RESULTS.md`): **DIGITAL CHECKS PASS** (37 of 37 checks,
175 minutes in 2 runs of the same code). The complete test suite passes on the same code
(`pytest --runslow`: 111 passed, 74 minutes).

### Sixth review (v0.4.4, snapshot `e6bbac4`): PRINT-READY PROVISIONAL carries over

> "PRINT-READY PROVISIONAL carries over to v0.4.4. … No finding is CRITICAL or MAJOR in my
> judgement." (`reviews/REVIEW_v0.4.4.md`)

The reviewer worked on a read-only clone:
- rebuilt the release byte for byte (83 of 83 manifest hashes, 99 of 99 tracked output
  files);
- ran the fast suite (105 passed, 6 skipped);
- matched the checkpoint fingerprint to `validation.json`, and recomputed `hood_seat` and the
  refined mesh case `dir_315_out` without the checkpoint, with no differences.

**V2–V7 closed** on the reviewer's own evidence:
- `key_fit` thickens the printed key from its taper up and nowhere else, and moves its final
  position 1.2 mm per 0.1 mm;
- the axial couple has the right sign and size;
- a 3-D search over direction and crank arm finds the same weakest combination (6.865 N
  against the project's 6.866 N; frictionless pads 3.871 N);
- the open-offset free-play figure is conservative against an all-faces mesh model;
- every report is versioned;
- the full-float family's least play (0.269°) is in the gate, and the one vertex region the
  gate skips gives the same 0.269°.

**V1 improved, not finished.**

New findings, all minor:

| ID | Finding (short) | Checked by the author |
|---|---|---|
| W1 | Under the preload at low friction the key bends far enough to lean back on the hood's slot at the roof (1.6–2.9 mm of travel there against 1.47 mm of room). D60's "the key never leans on the hood" holds only unloaded. The hood then takes up to 2.4–3.0 N at its top edge, about 30 % of the key's moment. With that load the weakest knob limit is 6.79 N (required 4.03 N), and the hood still stands at rest with friction ≤ 0.03. Present since v0.4.3 | **Confirmed** by a hand estimate: at μ 0.2 (40 N on the band, E 2.5 GPa) the key's slope at the band (0.038 rad) and its tip-back through the tail's clearance (0.008 rad) move its back about 1.7 mm at the roof; at μ 0.4 about 1.1 mm, no contact |
| W2 | `key_stroke` takes the lever at the final depth but the band force at first touch. At the final depth the same push gives 10–17 % more band force, and a 0.02·a/L gap term is missing. For a freely bending key the deepest stroke reaches 9.5–9.7 mm against the 9.5 mm budget, and the head drops to about 2.8 mm. With W1's roof contact the deepest stroke is 7.1 mm. Head and pull hole stay above the roof, and the taper on the band, in every case | agreed (`key_push` uses the first-touch tail lever); not re-run |
| W3 | ASSEMBLY and COMMISSIONING gave the head's friction dependence backwards | **Confirmed**: low friction gives more band force, more travel and a lower head; corrected |
| W4 | The deeper channel reaches into the corbel's underside, leaving 1.0 mm of floor at one corner; the floor carries nothing | agreed; no action |
| W5 | `key_fit` is not carried through `hoodkey`: `contacts` and `_loads` use the default key's tip, and `key_stroke` uses the default head, cover and channel figures | **Confirmed** in the code |
| W6 | The 0.5 kg knob check was called the weakest direction. The model's weakest also pulls 16–23° outwards along the crank, with the crank arm pointing forwards and down | agreed; wording corrected |


### Label decision

**PRINT-READY PROVISIONAL (v0.4.4, sixth review, snapshot `e6bbac4`).** The printable files,
BOM, guides and digital evidence are complete; every fit is an assumed value; nothing has been
printed. Two independent reviews in a row found the label justified: the fifth for v0.4.3, the
sixth (focused) for v0.4.4. None of the conditions the fifth review named for taking the label
back is met.

**Print the coupons first** (`calibration/`). Their measurements set the real clearances, and
every later step uses them. Then the sector rig, then the full set.

**The hood key's head height on the rig is a reading, not a pass/fail figure,** until the key's
bending under the preload is settled (W1, W2). The models expect about 3–10 mm. Below 3 mm,
reprint the key with `crank.key_fit` +0.1; above 10 mm, with −0.1. The pass/fail checks on the
key are:
- the pull hole above the roof;
- the hood not moving under 0.5 kg;
- the key pulling out and going back.

W3 and W6 are corrected in this release.

**Open for the regeneration with the coupons' fits**, which needs a full validation anyway:
- W1: decide whether the key may lean on the hood at the roof, and model the contact or give
  the key room;
- W2: take the band force at the final depth inside the stroke estimate, add the missing gap
  term, and derive the head band from the result;
- W5: carry `key_fit` through `hoodkey`;
- the 0.7 mm length of the band segments' seat pads (fifth review).

**What PHYSICALLY VERIFIED needs:**
- the coupons measured and `config.Fits` updated;
- the sector rig passing its checks: the drive both ways, the rotor on the bearer, the key's
  head reading recorded, the key pulled and refitted, the hood still under 0.5 kg, and the
  segment seat and joints;
- the full build commissioned per `COMMISSIONING.md`.

## Version

`0.4.4`, label PRINT-READY PROVISIONAL (granted by the fifth independent review, confirmed for
v0.4.4 by the sixth, snapshot `e6bbac4`). No version tag has been pushed; tagging is left to the
owner. The label changes to PHYSICALLY VERIFIED only when the owner confirms gate G5
(`COMMISSIONING.md`). Until then no document here claims a successful print.
