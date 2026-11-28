# Validation — method, evidence, limits

Results are generated, not typed: `ouroboros validate` writes
`output/reports/validation.json` and `docs/VALIDATION_RESULTS.md`. This file explains what
those numbers mean and what they do not prove.

## Commands

    uv sync --extra dev                          # locked environment (see uv.lock)
    uv run ouroboros build                       # exports + manifest + BOM + rig + coupons
    uv run ouroboros validate                    # ~10 min; --quick for a coarse pass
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
| Assembly access | every assembly step walked in 0.5 mm steps on the meshes, in order: rotor lowered into the shoes; crank brought in level from behind; crank pushed up the ramp into mesh; hood slid in from behind; cap pin dropped in | no collision along any path; nothing dips below the desk |
| Printability | every exported STL (production, rig, coupons) cut at every layer; each layer compared with the one below; *reach* = largest horizontal distance from new material to material underneath (a bridge of span L has reach L/2) | reach ≤ 3 mm on every part (≤ 1 mm is covered by ordinary perimeters) |
| Orientation | exact radial-plane sections of the band solids, principal axis vs reference α, 3 per slat | ≤ 5° |
| Envelope | world bounding box of all meshes over the cycle, crank sweep included | ≤ 195 mm |
| Exports | STL re-imported: watertight, consistent winding, no non-manifold edge, one body, volume within 1 % of CAD, bounding box within 0.25 mm | all parts |
| Parts = BOM | manifest quantities vs assembly instance counts vs `BOM.csv` | identical |

## Intended contacts (the only exclusions)

Pairs are classified once, by name (`analysis.classify`):

- **mesh** — pinion ↔ track ring. Not excluded from checking: verified separately by exact
  booleans, and the sweep still reports any triangle-level penetration.
- **bearing** — ring V rim ↔ stand shoes; crank sleeve ↔ stand and ↔ crank hood. The sweep
  reports penetration; clearance is modelled (0.25 / 0.20 mm), so there must be none.
- **rigid** — parts of the same rigid group (rotor, crank or base) never move relative to
  each other; they are checked once by the joint test rather than at every pose.

Everything else is non-mating and must keep clearance at every pose. On an assembly path the
part being moved is checked against *everything*, including the parts it will later be
fixed to.

Negative controls in the test suite (each must be flagged): the rotor shifted 6 mm into the
stand; the crank lifted straight up out of mesh; the hood pulled out with the cap pin in;
a mushroom-shaped test solid that needs support.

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
- **No slicer was available.** In its place `printability.py` measures, on the exported
  STLs, whether every layer rests on the layer below. It found and removed three real
  defects (an upside-down print orientation, hanging walls in the first crank tower, 1.9 mm
  ledges under the band's slat steps). It is a geometric screen at 0.12 mm resolution: it
  knows nothing about cooling, speed, stringing, warping or bed adhesion. Look at the
  sliced preview before printing.
- **Friction, mass and strength are estimates** from assumed coefficients, density and an
  assumed allowable stress. They are screening numbers, not ratings.
- **Rigid-body model.** Creep, warping, elephant foot, layer shift and assembly error are
  not simulated; that is what the coupons, the rig and commissioning are for.
- **Nothing here is a physical test.**

## Diagnostic visuals

`output/renders/` holds the stills, the phase strip (0 / 90 / 180 / 270 / 360° of rotor),
the 16-frame contact sheet, two exploded views (every part on its real assembly path), a
capped section through the crank and rotor axes and the looped animation. All frames are rendered from `assembly.build(phi)` — the same transforms the
collision sweep uses.
