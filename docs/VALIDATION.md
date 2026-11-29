# Validation — method, evidence, limits

Results are generated, not typed: `ouroboros validate` writes
`output/reports/validation.json` and `docs/VALIDATION_RESULTS.md`. This file explains what
those numbers mean and what they do not prove.

## Commands

    uv sync --extra dev                          # locked environment (see uv.lock, Python 3.12)
    uv run ouroboros build                       # exports + manifest + BOM + rig + coupons
    uv run ouroboros validate                    # about three hours (three worker processes); --quick for a coarse pass
    uv run ouroboros validate --checkpoint DIR   # the same, resumable: each stage and case is saved under DIR as it
                                                 # finishes, keyed by the source code and configuration
    xvfb-run -a uv run ouroboros render          # stills, contact sheet, looped MP4/GIF
    uv run pytest                                # fast suite
    uv run pytest --runslow                      # adds exact gear-mesh, surface and joint checks

## What is checked

| Check | Method | Pass criterion |
|---|---|---|
| Solid validity | OpenCascade `isValid`, one solid, positive volume, per part | all 24 designs |
| Closure / periodicity / DOF | closed-form tests on the reference field and drive graph | half twist, 1 DOF, 5 crank turns per repeat |
| Gear mesh | exact boolean intersection of the pinion and ring tooth solids at the kinematic pose, at phases across one tooth pitch; then bisection on extra pinion rotation until interference starts, both senses | 0 mm³ at nominal; free play ≈ design backlash, symmetric and constant |
| Bearer | exact distance and boolean between the pinion's bearer cone and the ring's lip | in contact (< 0.02 mm), no interference |
| Mesh at the crank's tolerance extremes | each of 34 extremes solved (below; pure motions, tilt/yaw mixes every 30°, float then tilt or mix) with every clearance 0.05 mm larger than drawn; rotor at rest on rollers (sitting back in their fits, same envelope) and bearer; teeth centred in their backlash; then exact interference (tooth solids plus both gears' root lands), free play both ways at three phases, lip-to-pinion overlap, tip clearance (FCL, 0.005 mm meshes) and the rim's gaps to the notch and the bottom catcher | 0 mm³; play > 0.05° each side; no lip overlap; tip clearance ≥ 0.1 mm; rotor never on the notch, ≥ 0.3 mm from it and from the catcher |
| Rotor seating | quasi-static linear programme: unilateral roller-flank and bearer contacts; **one friction coefficient μ** for the roller drag (pin and thrust friction scaled to the rim, plus slip) and the tooth flanks (friction +μ, 0 or −μ along the tooth profile); the tooth force on the drive flank, or on the coast flank when gravity overruns the crank; the bearer's static friction not relied on; centre of mass ± 2.5 mm; rotor angle every 30°. Also: the largest load the lightest seat can carry at zero friction | steady turning exists in both crank directions for every μ from 0.02 up to 0.5; every seat ≥ 0.05 N at zero friction |
| Surface clearances | contact parts split into zones (roller groove / rest; rim, teeth with their root cone, lip, rest of the ring; teeth with their root cone, bearer, rest of the pinion); every zone may touch only its partner; FCL on 0.01 mm tessellations of the exact zone solids, nominal and at the same 34 envelope extremes as the mesh check (rollers back in their fits) | ≥ 0.2 mm |
| Pinion against its housing | the pinion minus its spigot and end face (which are running fits) against the tower part of the stand and the hood; FCL on 0.01 mm tessellations, nominal and at the 34 envelope extremes | ≥ 0.2 mm |
| Hood key | the wedge's plane statics after an assumed 30 N push (band, stand edge, roof; friction μ on every face): net clamp, bending stress, self-locking; the hood rigid on its two seat pads (spigot cheek, last 2 mm of the journal wall), loads shared by the lever rule in y and z, each pad inside the friction cone of its 90° V; bearing loads (bearer and tooth forces, any direction; a force on the knob, any direction square to the crank) reach the hood only outside the stand's 90° arc; μ 0.2–0.4 for key and pads alike | both pads hold at ten times the cranking force in every direction, at every μ; the key self-locks by ≥ 2× |
| Joints | exact boolean intersection of every pair inside one rigid group (tenon in slot, key in window, hex in bore, pins in holes, hood and stand) | 0 mm³ |
| Collision sweep | every part of the full assembly at 2° of crank over the whole repeat (900 poses), the rotor at rest with both rollers back in their fits and turned to centre its teeth in their backlash (it is free to turn); bounding-box broad phase, then FCL triangle-mesh distance for every close pair, filed by class (below) | no collision; no penetration of a contact; fits ≥ 0.10, guards ≥ 0.15, free ≥ 1.0 mm |
| Tolerance cases | the sweep again (10° steps) at: the rotor turned through its backlash either way, stopping 0.04 mm short of tooth contact; every crank extreme 0.06 mm short of contact with the rotor at rest; every band segment turned about its tenon, or tilted about its seat pads, by its seat's print tolerance, neighbours in opposite senses, with the band joints measured | no collision, no penetration, free ≥ 0.5 mm, joints open |
| Segment location | one band segment turned about its tenon (yaw) or tilted about the radial line through its seat pads (tilt), neighbours fixed, bisection on the meshes; against what a rib printed 0.05 mm off would leave once the key clamps the seat: across the groove at one end (yaw), or deeper or shallower over the 9.5 mm from the pads (tilt) | a joint closes only beyond twice each |
| Assembly access | every step walked on the meshes in 0.5–1 mm steps, in order: rollers into forks, roller pins, rotor lowered in its plane, crank in level from behind, crank up the ramp into mesh (rotor resting on the notch, then lifted by the bearer), hood, hood key | no collision along any path; nothing dips below the desk |
| Printability | every exported STL (production, rig, coupons) in its print pose: layer on layer (*reach*), down-facing facets steeper than 60° (+0.5° tolerance; cantilevers), and wall thickness (below) | on every production part: reach ≤ 3 mm; no cantilever region > 3 mm²; no wall < 0.6 mm over > 1 mm² on a functional part. Rig parts and coupons are measured and listed |
| Orientation | exact radial-plane sections of the band solids, principal axis vs reference α, 3 per slat | ≤ 5° |
| Envelope | world bounding box of all meshes over the cycle, crank sweep included | ≤ 195 mm |
| Exports | STL re-imported: watertight, consistent winding, no non-manifold edge, one body, volume within 1 % of CAD, bounding box within 0.25 mm | all parts |
| Parts = BOM | manifest quantities vs assembly instance counts vs `BOM.csv` | identical |

## Contact classes (no pair is excluded)

Pairs are classified once, by name and surface (`analysis.classify`):

- **contact:** roller ↔ ring, pinion ↔ ring.
  - The sweep reports any triangle-level penetration.
  - Separately, every zone of the two parts other than the touching pair must keep 0.2 mm
    (surface clearances).
  - The touching zones themselves are checked exactly: the gear mesh, the bearer, and the
    rotor's rest pose on the rollers.
- **fit:** sleeve, pinion and cross pin against the stand and hood: ≥ 0.10 mm, never
  penetrating.
- **guard:** ring ↔ the stand's notch and catcher (the stand is checked as two bodies,
  `stand@guards` and `stand@main`): ≥ 0.15 mm.
- **rigid:** parts of the same rigid group (rotor, crank or base) are checked once by the
  joint test. In the tolerance poses the pinion, the shaft and the sleeve move on their own
  inside their fits (the hood is clamped by its key), and the rollers and their pins sit back
  in their fits; in the segment yaw and tilt cases the band segments are measured against each
  other too.
- **free:** everything else, which must keep clearance at every pose.

On an assembly path the part being moved is checked against *everything*, including the
parts it will later be fixed to.

## The tolerance model

**Crank extremes** (`tolerance.crank_cases`). Three bodies move on their own:

- the hex shaft: three translations, tilt and yaw (its turn is the drive);
- the pinion on it: a shift and a rock inside its hex bore's play (a 12-sided bound round the
  hexagon's corner circle, valid at any shaft angle);
- the sleeve on it: the same, plus its slide between the pinion hub and the crank arm.

The hood does not move: its wedge key drives it into the tower's 90° V and holds it on two
seat pads with preload (checked separately, "Hood key" above, with an assumed push). Up to v0.4.1 the hood was held
by a vertical pin with clearance and could turn about it; that freedom (about 1°) has gone.

How the constraints are made:

- From the meshes, every surface point of a moving part (faces sampled every 1.5 mm, since a
  flat face has few vertices) within 1.2 mm of what holds it, and every such point of the
  holder within 1.2 mm of the moving part, gives a linearised gap constraint. Only gaps that
  meet the inside of a face, square to it, are kept; a corner facing an edge would linearise
  into a false wall.
- Each case extremises one motion of the pinion (its pitch point, a tilt, a yaw, a mix of tilt
  and yaw every 30°, the end float, a tilt and then the float, the full float and then a tilt
  or a mix) with every gap ≥ margin, then takes the smallest motion that reaches it. Positive margins (poses kept short of contact
  for the meshes) leave the internal fits alone; the envelope widens every clearance.
- The second-order error of the linearisation is under 0.01 mm. The exact mesh check uses
  clearances 0.05 mm larger than drawn to cover it and print scatter.

**Coverage between the sampled directions** (`scripts/crank_directions.py`, a check, not a
gate). At the envelope the crank's reachable tilt and yaw fill nearly a disc, about 1.78° in
every direction, and the gated cases sample its rim every 30°. The script solves the same
programme for the twelve directions halfway between (15°, 45°, …, 345°), at free and at full
outward float, and runs the same exact mesh check on all 24
(`output/reports/crank_directions.json`):
- no interference anywhere;
- free play at least 0.219° per side, at 315° (the gated cases: 0.231° at 300°, so the 30°
  sampling overstates the smallest play by about 5 %);
- tip clearance at least 0.218 mm;
- rim at least 0.604 mm from the notch and 0.406 mm from the catcher.

**Rotor at rest** (`tolerance.rotor_rest`). For any crank pose, the rotor's pose is the least
gravity potential subject to exact gaps on sampled surfaces:
- the rim's flank lines in both rollers (≥ 0.001 mm), each roller sitting back in its own fits
  under the rotor's weight: outwards by its bore and pin clearances (the pins' print flats are
  keyed along the ring, so they never set the height), rearwards by its side play;
- the ring lip above the pinion's pitch cone (0.002 mm);
- the notch and catcher (≥ the case margin).

It is solved by sequential linear programming. The rotor rocks on the ends of its flank
lines; there is no fixed tip axis.

**Backlash.** The rotor is free to turn, so a sideways shift of the pinion turns it a little.
The checks centre the teeth in their backlash for each pose (`tolerance.ring_lag`,
`tolerance.pinion_offset`).

## Negative controls in the test suite (each must be flagged)

- the rotor shifted 6 mm into the stand;
- the crank lifted straight up out of mesh;
- the hood pulled out with its key in;
- a mushroom-shaped solid that needs support;
- an inverted 79° cone (a drooping cantilever);
- three sliding V shoes (v0.3.0's) instead of rollers, which lose their seat at μ 0.25.

## Limits — read before trusting a number

- **Sampling is not proof.** 2° of crank is 0.4° of rotor (0.6 mm of travel at the band's
  rim). The only relative motions are rotations about fixed axes, so clearances are smooth
  periodic functions and the sampled minima are representative. This is evidence, not a
  continuous-collision proof.
- **Mesh distances carry the tessellation tolerance** (0.02 mm per surface, about ±0.05 mm on
  a reported gap). The gear mesh, bearer, rotor rest and joints use exact solids or exact
  sampled surfaces instead.
- **Linearised poses.** The crank extremes come from linearised gaps. Fit checks on the
  meshes confirm they are reachable (every fit stays ≥ 0 at a 0.06 mm margin), and the
  exact checks run 0.05 mm beyond them.
- **No slicer was available.** In its place `printability.py` measures three things on the
  exported STLs:
  - whether every layer rests on the layer below;
  - whether any steep down-facing region droops over more than two layers;
  - how thin the walls are (rays to the opposite face).

  It knows nothing about cooling, speed, stringing, warping or bed adhesion. Look at the
  sliced preview before printing.
- **Friction, mass and strength are estimates** from assumed coefficients, density and an
  assumed allowable stress. They are screening numbers, not ratings. The seating margin
  depends on μ.
- **Rigid-body model.** Creep, warping, elephant foot, layer shift and assembly error are not
  simulated; that is what the coupons, the rig and commissioning are for.
- **Nothing here is a physical test.**

## Diagnostic visuals

`output/renders/` holds:
- the stills and the phase strip (0 / 90 / 180 / 270 / 360° of rotor);
- the 16-frame contact sheet;
- two exploded views, every part on its real assembly path;
- a capped section through the crank and rotor axes;
- the looped animation: 144 frames per repeat (2.5° of rotor per frame), so the seams visibly travel forwards.

All frames are rendered from `assembly.build(phi)`, the same transforms the collision sweep
uses.
