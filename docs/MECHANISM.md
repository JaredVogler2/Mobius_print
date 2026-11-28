# Mechanism (stage 03)

## Parts and drive graph

| ID | Part | Qty | Group | Role |
|---|---|---|---|---|
| CRK-01 | crankshaft (hex bar + arm + knob post) | 1 | crank | input |
| KNB-01 | knob | 1 | crank | grip |
| SLV-01 | crank journal sleeve | 1 | crank | round journal on the hex bar, thrust flange |
| PNN-01 | bevel pinion 16 T | 1 | crank | drives the ring; weak link |
| PIN-S1 | shaft cross pin Ø2.2 | 1 | crank | fixes pinion to shaft |
| RNG-01 | track ring (bevel ring gear 80 T + V rim) | 1 | rotor | driven gear, bearing race, segment carrier |
| BND-01…12 | band segments | 12 | rotor | the knot |
| KEY-01…12 | tusk keys | 12 | rotor | lock each tenon behind the ring |
| STD-01 | stand (plinth, A-frames, 3 shoes, tower) | 1 | base | frame, bearings, pinion pocket |
| CAP-01 | crank rear plug | 1 | base | rear half of the crank bearing, guard plate over the pinion slot |
| PIN-C1 | cap pin Ø3 | 1 | base | vertical pin through tower roof and plug |

    CRANK ──hex──> PINION ══bevel 16:80══> RING ──tusk tenon ×12──> BAND-01 … BAND-12

`kinematics.drive_graph()` returns exactly this; `kinematics.mobility()` gives 15 bodies,
14 constraints, 1 degree of freedom. Every band segment is driven: there is no joint that is
merely assumed to be synchronised.

## Ratios and repeat

- Rotor angle ψ = −φ · 16/80. Five crank turns = one rotor turn = one trip of the twist
  round the loop = the full repeat (colours included).
- At a fixed place θ the band orientation is α = (θ − ψ)/2 + 90°.

## Bevel pair

See `ARCHITECTURE.md` §4 for the full table (pitch cones 78.690° + 11.310° = 90°, common apex,
cone distance 61.188 mm, module 1.5, face 6 mm, backlash 0.20 mm).

Verified on the actual solids (`analysis.bevel_mesh_check`): interference volume at the
nominal pose is zero at every sampled phase; the pinion's free play with the rotor held is
symmetric and constant, which means a constant velocity ratio and correct phasing.

**Axial alignment.** Both gears are located from the same stand: the ring by the V shoes
(±0.25 mm), the pinion by the sleeve flange against the tower (±0.15 mm). Moving the ring
0.35 mm along its axis towards the pinion is one of the tolerance cases in the sweep.

## Bearings, retention, anti-drop

| Interface | Type | Clearance | Retention |
|---|---|---|---|
| ring V rim in 3 shoes | plain sliding, V 60° flanks | 0.25 mm | V captures both axial directions; weight seats it radially |
| crank sleeve in tower | plain journal Ø10 | 0.20 mm radial, 0.15 mm axial | rear plug + vertical cap pin |
| pinion on hex shaft | snug hex + cross pin | 0.10 mm | cross pin is flush inside the collar |
| segment tenon in ring slot | snug slot 7 × 3 | 0.10 mm | tusk wedge behind the ring |
| knob on post | light press | 0.05 mm | friction |

The rotor cannot fall forward or back: the rim would have to leave three V grooves. It can be
lifted straight up out of the shoes (that is how it is assembled); do not turn the sculpture
upside down.

## Assembly order (no part passes through another)

1. Plug the 12 segments into the ring from the front (slot numbers match); drive a tusk key
   through each tenon window behind the ring.
2. Lower the rotor in its own plane into the three shoes, coming from the upper side away
   from the crank tower (30° off the in-plane vertical), rim into the grooves, ring behind
   the band.
3. Slide the sleeve and the pinion on the hex shaft and fit the cross pin. Push this crank
   assembly into the tower **from the rear, along the rotor axis** (forward and up at 45°):
   the journal runs up its loading slot and the pinion engages the ring.
4. Push the rear plug in behind the journal and drop the cap pin through the tower roof;
   press on the knob.

A bevel pair can only be engaged along the ring gear's axis, and the V shoes only accept the
rim radially — hence rotor first, crank second, from behind. Both paths are checked on the
meshes in `ouroboros validate` ("assembly access"): no collision over 40 mm of travel each.
(Two earlier variants failed this check and were redesigned: a top-loading crank saddle,
where the pinion would have had to pass through the ring teeth, and a tower set only 0.25 mm
from the ring, which blocked a straight vertical lift of the rotor.)

## Backlash and phase error

| Source | Rotor angle | Band orientation |
|---|---|---|
| bevel mesh backlash 0.20 mm | 0.19° | ±0.10° |
| flat-slat faceting | — | ≤ 1.5° at slat edges, 0 at slat centres |
| tenon position in slot (±0.1 mm at r 48) | — | ±0.12° per segment about the axis |

On reversal the crank turns 0.95° before the rotor follows.

## Torque (estimate, assumed friction — not measured)

Rotor ≈ 200 g on two V shoes: 15, 24, 38 N·mm at the crank for μ = 0.2, 0.3, 0.45, i.e.
0.8–2.1 N at the 18 mm handle. Pinion tooth bending at an assumed 20 MPa allows ≈ 0.59 N·m
at the crank; the pinion is the deliberate first-to-fail, replaceable part. This is not a
safety rating.

## Guarding

The only gear mesh sits behind the ring inside the tower: the pinion pocket is roofed by the
tower, closed at the rear by the plug's guard plate, and the ring itself covers the mesh side.
Residual risk: a fingertip can reach the ring teeth from behind, away from the mesh — moving
teeth, not a nip. Low-speed hand operation only; this is a display object, not a toy.
