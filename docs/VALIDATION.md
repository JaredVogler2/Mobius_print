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
| Mesh at the crank's tolerance extremes | each of 34 extremes solved (below; pure motions, tilt/yaw mixes every 30°, float then tilt or mix), then the mixes every 5° over ±15° round the two least-play directions of each float family, with every clearance 0.05 mm larger than drawn; rotor at rest on rollers (sitting back in their fits, same envelope) and bearer; teeth centred in their backlash; then exact interference (tooth solids plus both gears' root lands), free play both ways at three phases (nine at the worst case), lip-to-pinion overlap, tip clearance (FCL, 0.005 mm meshes) and the rim's gaps to the notch and the bottom catcher | 0 mm³; play > 0.05° each side; no lip overlap; tip clearance ≥ 0.1 mm; rotor never on the notch, ≥ 0.3 mm from it and from the catcher |
| Rotor seating | quasi-static linear programme: unilateral roller-flank and bearer contacts; **one friction coefficient μ** for the roller drag (pin and thrust friction scaled to the rim, plus slip) and the tooth flanks (friction +μ, 0 or −μ along the tooth profile); the tooth force on the drive flank, or on the coast flank when gravity overruns the crank; the bearer's static friction not relied on; centre of mass ± 2.5 mm; rotor angle every 30°. Also: the largest load the lightest seat can carry at zero friction | steady turning exists in both crank directions for every μ from 0.02 up to 0.5; every seat ≥ 0.05 N at zero friction |
| Surface clearances | contact parts split into zones (roller groove / rest; rim, teeth with their root cone, lip, rest of the ring; teeth with their root cone, bearer, rest of the pinion); every zone may touch only its partner; FCL on 0.01 mm tessellations of the exact zone solids, nominal and at the 34 envelope extremes of the mesh check (rollers back in their fits; the refined directions are for the mesh alone) | ≥ 0.2 mm |
| Pinion against its housing | the pinion minus its spigot and end face (which are running fits) against the tower part of the stand and the hood; FCL on 0.01 mm tessellations, nominal and at the 34 envelope extremes | ≥ 0.2 mm |
| Hood key | rigid-body statics of hood and key after an assumed 30 N push: the key on the hood's band, the stand's edge land and its channel; the hood on its two seat pads (both V faces each) and its axial steps; six equations per body, every face as its corner points with an 8-sided friction pyramid; the band force fixed at the preload; weights; bearing loads (bearer and tooth forces; a force on the knob in 62 directions, along the crank too, an axial force with its couple about the crank arm in the arm's worst direction) reach the hood only outside the stand's 90° arc; μ 0.2–0.4 for key and pads alike; the key's stroke from a compliance estimate that first closes the drawn gaps, at every friction, with ±0.1 mm print scatter | hood and key stand at rest with friction ≤ 0.10; they hold ten times the cranking force on the knob in every direction at every μ; the key self-locks by ≥ 2×; the deepest stroke stays within the budget (short of the end of the taper and of the channel) and the pull hole above the roof |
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
  inside their fits (the hood is clamped by its key, within its axial play), and the rollers
  and their pins sit back in their fits; in the segment yaw and tilt cases the band segments
  are measured against each other too.
- **free:** everything else, which must keep clearance at every pose.

On an assembly path the part being moved is checked against *everything*, including the
parts it will later be fixed to.

## The tolerance model

**Crank extremes** (`tolerance.crank_cases`). Three bodies move on their own:

- the hex shaft: three translations, tilt and yaw (its turn is the drive);
- the pinion on it: a shift and a rock inside its hex bore's play (a 12-sided bound round the
  hexagon's corner circle, valid at any shaft angle);
- the sleeve on it: the same, plus its slide between the pinion hub and the crank arm.

The hood is clamped: its wedge key drives it into the tower's 90° V and holds it on two seat
pads with preload (checked separately, "Hood key" above, with an assumed push). Along the crank
it may sit anywhere within its steps' play (±0.15 mm as drawn, ±0.20 mm at the envelope), a
variable of every case, so every gap to the hood moves with it (fourth review, U3). Up to v0.4.1
the hood was held by a vertical pin with clearance and could turn about it; that freedom (about
1°) has gone. Without preload the hood could move each bearing at most 0.32 mm, of which
0.034 mm into the mesh (0.64 / 0.089 mm with the touching faces' 0.02 mm CAD offsets taken as
gaps; `scripts/hood_free_play.py`, a bound, not a gate); the rotor rides the pinion's bearer,
so the mesh depth follows the pinion, and the push takes the play out. The hood-seat gate
samples the knob force in 62 directions and an axial force's crank arm every 30°; refined
round the weakest direction and arm (`scripts/knob_directions.py`, a check) the limits are at
most 5.8 % lower (6.87 N against the required 4.03 N; 3.88 N with frictionless pads, so in that
one direction the pads' friction carries the last few percent).

How the constraints are made:

- From the meshes, every surface point of a moving part (faces sampled every 1.5 mm, since a
  flat face has few vertices) within 1.2 mm of what holds it, and every such point of the
  holder within 1.2 mm of the moving part, gives a linearised gap constraint. Only gaps that
  meet the inside of a face, square to it, are kept; a corner facing an edge would linearise
  into a false wall.
- Each case extremises one motion of the pinion (its pitch point, a tilt, a yaw, a mix of tilt
  and yaw every 30°, the end float, a tilt and then the float, the full float and then a tilt
  or a mix) with every gap ≥ margin, then takes the smallest motion that reaches it. Round the
  two directions with the least play in each family (free float, full outward float) the mixes
  are then taken every 5° over ±15°, and the case with the least play of all is measured again
  at nine mesh phases. Positive margins (poses kept short of contact for the meshes) leave the
  internal fits alone; the envelope widens every clearance.
- The second-order error of the linearisation is under 0.01 mm. The exact mesh check uses
  clearances 0.05 mm larger than drawn to cover it and print scatter.

**Direction refinement** (part of the gate since v0.4.3). At the envelope the crank's reachable
tilt and yaw form a nearly round polygon, about 1.8° in every direction, with long straight
edges whose normals are exactly the 30° directions (the hex plays enter as 12-sided bounds).
A case at a multiple of 30° therefore lands on one end of such an edge, or on its middle, and
can miss the vertices: the fourth review found 0.194° of play at 305° against the 0.231° gated
at 300° (U9), and the fifth found that v0.4.3's ±25° window round one direction per family
missed the full-float family's own minimum at 310–315° (V7). Since v0.4.4 the mixes are taken
every 5° over ±15° round the two least-play sampled directions of each family (300°, 330° at
free float, 0°, 330° at full float; 22 more cases), and the worst case of all is measured at
nine phases. Smallest play: 0.194° (dir_305), 0.194° over nine phases, against
0.231° (comb_300) with the 30° cases alone; in the full-float family 0.269°
(dir_315_out). `scripts/crank_directions.py` runs the same programme and mesh check at any other
direction.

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
- **Thin walls on the stand and hood** are exempt from the sliver gate: their 45° cut volumes
  meet in knife edges. In v0.4.3 every such edge was mapped back to the design (fourth review,
  U4) and none lies on a bearing face: the key's land, the band's lower edge and the slot's
  mouth have no wall under 0.6 mm; the seat pads stand 0.3 mm off where the jaw's top or the
  first printed layers end in an edge. The band itself is the underside of a 5 mm bridge in
  print; the stroke estimate counts it as a yielding line.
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
