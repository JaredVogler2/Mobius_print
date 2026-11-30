# OUROBOROS — PLA+ kinetic Möbius-inspired desk sculpture

Build one real, hand-cranked, segmented kinetic sculpture using Python and CadQuery. A ring of rigid vanes changes orientation in a synchronized traveling twist. The object should look like a premium scientific desk display, with a dark pedestal, sculpted blue/purple vanes, and a visible but guarded transmission. It is not a CAD generator product, web app, or software platform. The visual animation is an aesthetic reference, not evidence of mechanical feasibility.

## Start here

Read [the agent master brief](prompt_series/00_MASTER.md), then execute prompts 01–08 in numerical order. They are implementation tasks, not requests for speculative prose. Preserve decisions and evidence between stages. Stop at physical measurement gates; do not pretend a physical test has occurred. Any capable coding agent can execute these instructions.

## Non-negotiable design intent

- PLA+ FDM, nominal 0.4 mm nozzle, 0.16–0.20 mm layers; assume no other filament.
- Finished sculpture including crank sweep and base: target at most 195 × 195 × 195 mm; absolute limit 203.2 × 203.2 mm in each axis. Verify actual printer Z and usable XY before final slicing.
- No electronics, motors, belts requiring flexible filament, or required software during use. Hand crank; replaceable parts; desktop stand first. Optional wall mounting only if structurally verified.
- Prefer all-printed mechanisms; ordinary metal pins/screws/bearings only if necessary, justified and listed in BOM. No hidden purchases.
- Rigid discrete vanes approximate a Möbius surface; a segmented ring is not literally a continuous one-sided surface. No claim of impossible motion.
- Final deliverable: editable CadQuery source, STEP assembly and parts, individual oriented watertight STLs, validated assembly motion, BOM, slicer guidance, assembly manual, calibration coupons, and physical test checklist.

## Workflow
01 Geometry and mechanical architecture; 02 fit coupons and proof of mechanism; 03 ring and transmission; 04 sculpture and stand; 05 verification and motion renders; 06 manufacturing release; 07 physical prototype and correction; 08 independent review.

Do not label the final design physically validated until a real printed assembly has been tested. Begin with low part count and robust motion, then improve aesthetics.

---

## Project status (added by the build)

**PRINT-READY PROVISIONAL — version 0.4.4, never printed. The fifth independent review granted the label to v0.4.3 (printable files, BOM, guides and digital evidence complete; every fit an assumed value); v0.4.4 fixes its minor findings and passes its validation; print the calibration coupons first (`docs/STATUS.md`, `docs/FINAL_REPORT.md`, `docs/reviews/`).** The sculpture built here is
the owner-selected **slatted Möbius knot band**: a 68 mm wide, 7 mm thick band of 60 flat
slats (12 printable segments) that turns as one piece on a hidden bevel ring gear, driven by
a side crank. The rotor rides on two V rollers and rests on the pinion through a pitch-cone
bearer, so the gear mesh depth is set by the gears themselves; a wedge key that bears on the stand
clamps the crank's hood in its tower. Why the band turns whole
instead of each vane pivoting: `docs/ARCHITECTURE.md` §3.

| I want to… | Go to |
|---|---|
| see it | `output/renders/view_hero.png`, `output/renders/contact_sheet.png`, `output/renders/loop_hero.gif` |
| know what was decided and why | `docs/FINAL_REPORT.md`, `docs/DECISIONS.md` |
| read the independent reviews | `docs/FINAL_REPORT.md` (last section), `docs/reviews/` |
| print the test pieces first | `calibration/MEASUREMENT_SHEET.md`, then `docs/RIG.md` |
| print the sculpture | `docs/PRINT_GUIDE.md` (with notes for an ELEGOO Centauri Carbon 2), `output/release/stl/`, `docs/BOM.csv` |
| assemble it | `docs/ASSEMBLY.md` |
| check the evidence | `docs/VALIDATION.md`, `docs/VALIDATION_RESULTS.md` |
| report test results | `calibration/measurements.yaml`, `docs/PHYSICAL_TEST_LOG.md` |

Rebuild everything from source (needs [uv](https://docs.astral.sh/uv/), ffmpeg, and Xvfb when headless):

    make all        # environment, build, validate, tests, renders, figures, release archive
    make build      # only the printable files
    make validate   # only the digital validation (about three hours)
