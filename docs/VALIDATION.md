# Validation — method, evidence, limits

Results are generated, not typed: `ouroboros validate` writes
`output/reports/validation.json` and `docs/VALIDATION_RESULTS.md`. This file explains what
those numbers mean and what they do not prove.

## Commands

    uv sync --extra dev                          # locked environment (see uv.lock)
    uv run ouroboros build                       # exports + manifest + BOM + rig + coupons
    uv run ouroboros validate                    # ~25 min; --quick for a coarse pass
    xvfb-run -a uv run ouroboros render          # stills, contact sheet, looped MP4/GIF
    uv run pytest                                # fast suite
    uv run pytest --runslow                      # adds exact gear-mesh and joint booleans

## What is checked

| Check | Method | Pass criterion |
|---|---|---|
| Solid validity | OpenCascade `isValid`, one solid, positive volume, per part | all 22 designs |
| Closure / periodicity / DOF | closed-form tests on the reference field and drive graph | half twist, 1 DOF, 5 crank turns per repeat |
| Gear mesh | exact boolean intersection of pinion and ring solids at the kinematic pose, at phases across one tooth pitch; then bisection on extra pinion rotation until interference starts, both senses | 0 mm³ at nominal; free play ≈ design backlash, symmetric and constant |
| Joints | exact boolean intersection of every pair inside one rigid group (tenon in slot, key in window, hex in bore, plug in slot…) | 0 mm³ |
| Collision sweep | every part of the full assembly at 2° of crank over the whole repeat (900 poses); bounding-box broad phase, then FCL triangle-mesh distance for every close pair | no collision; no penetration at running fits; ≥ 1.0 mm elsewhere |
| Tolerance cases | the sweep again with the rotor rotated by ± backlash and displaced by ± 1.4 × running clearance along and across its axis | no collision, ≥ 0.5 mm |
| Assembly access | rotor lowered into the shoes; crank pushed into mesh along the rotor axis; 0.5 mm steps over 40 mm | no collision along either path |
| Orientation | exact radial-plane sections of the band solids, principal axis vs reference α, 3 per slat | ≤ 5° |
| Envelope | world bounding box of all meshes over the cycle, crank sweep included | ≤ 195 mm |
| Exports | STL re-imported: watertight, consistent winding, no non-manifold edge, one body, volume within 1 % of CAD, bounding box within 0.25 mm | all parts |
| Parts = BOM | manifest quantities vs assembly instance counts vs `BOM.csv` | identical |

## Intended contacts (the only exclusions)

Pairs are classified once, by name (`analysis.classify`):

- **mesh** — pinion ↔ track ring. Not excluded from checking: verified separately by exact
  booleans, and the sweep still reports any triangle-level penetration.
- **bearing** — ring V rim ↔ stand shoes; crank sleeve ↔ stand and ↔ rear plug. The sweep
  reports penetration; clearance is modelled (0.25 / 0.20 mm), so there must be none.
- **rigid** — parts of the same rigid group (rotor, crank or base) never move relative to
  each other; they are checked once by the joint test rather than at every pose.

Everything else is non-mating and must keep clearance at every pose. A negative control in
the test suite shifts the rotor 6 mm into the stand and requires the checker to flag it.

## Limits — read before trusting a number

- **Sampling is not proof.** 2° of crank is 0.4° of rotor (0.6 mm of travel at the band's
  rim). Because the only relative motions are two rotations about fixed axes, clearances are
  smooth periodic functions and the sampled minima are representative — but this is evidence,
  not a continuous-collision proof.
- **Mesh distances carry the tessellation tolerance** (0.02 mm per surface, so about ±0.05 mm
  on a reported gap). Gear mesh and joints use exact solids instead.
- **No automated wall-thickness analysis.** Minimum features are listed analytically from
  the configuration (tooth lands, webs, walls); arbitrary thin regions created by booleans
  are not searched for. Inspect the sliced preview.
- **No slicer was available.** Printability rests on orientation rules (overhang ≤ 45°,
  bridges ≤ 5 mm) applied in design, not on sliced previews.
- **Friction, mass and strength are estimates** from assumed coefficients, density and an
  assumed allowable stress. They are screening numbers, not ratings.
- **Rigid-body model.** Creep, warping, elephant foot, layer shift and assembly error are
  not simulated; that is what the coupons, the rig and commissioning are for.
- **Nothing here is a physical test.**

## Diagnostic visuals

`output/renders/` holds the stills, the phase strip (0 / 90 / 180 / 270 / 360° of rotor),
the 16-frame contact sheet, an exploded view, a section through the mechanism and the looped
animation. All frames are rendered from `assembly.build(phi)` — the same transforms the
collision sweep uses.
