# Mechanism (v0.4.1)

## Parts and drive graph

| ID | Part | Qty | Group | Role |
|---|---|---|---|---|
| CRK-01 | crankshaft (hex bar + arm + knob post) | 1 | crank | input |
| KNB-01 | knob | 1 | crank | grip |
| SLV-01 | journal sleeve | 1 | crank | round journal on the hex bar (close hex fit); slides along it between the pinion hub and the arm |
| PNN-01 | bevel pinion 16 T with spigot and bearer cone | 1 | crank | drives the ring; carries the ring's lip on its bearer; weak link |
| PIN-S1 | shaft cross pin Ø2.2 | 1 | crank | fixes the pinion to the shaft (press fit, recessed 0.2 mm each end) |
| RNG-01 | track ring (bevel ring gear 80 T + V rim + bearer lip) | 1 | rotor | driven gear, rolling race, segment carrier |
| BND-01…12 | band segments | 12 | rotor | the knot |
| KEY-01…12 | tusk keys | 12 | rotor | lock each tenon behind the ring |
| STD-01 | stand (plinth, two roller forks, bottom post with catcher, crank tower with notch) | 1 | base | frame; front halves of both crank bearings |
| ROL-01/02 | V rollers | 2 | base | carry the rotor |
| PIN-R1/R2 | roller pins Ø2.5 | 2 | base | roller axles: in from the front, resting on a blind floor in the rear cheek |
| CAP-01 | crank hood | 1 | base | rear halves of both crank bearings, guard over the pinion |
| PIN-C1 | cap pin Ø3 | 1 | base | vertical pin through the hood into the tower |

    CRANK ──hex──> PINION ══bevel 16:80══> RING ──tusk tenon ×12──> BAND-01 … BAND-12

`kinematics.drive_graph()` returns exactly this; `kinematics.mobility()` gives 15 bodies,
14 constraints, 1 degree of freedom (the rollers are idlers on fixed pins). Every band
segment is driven: there is no joint that is merely assumed to be synchronised.

## Ratios and repeat

- Rotor angle ψ = −φ · 16/80. Five crank turns = one rotor turn = one trip of the twist
  round the loop = the full repeat (colours included).
- At a fixed place θ the band orientation is α = (θ − ψ)/2 + 90°.

## How the rotor is held: two V rollers and a pitch-cone bearer

![drive section](images/fig_drive_section.png)

The track ring has a V rim (4.2 × 2.2 mm, an 88° V with a flat tip) on its outer edge. It
sits in **two V rollers** at ±40° from the bottom. Each roller (radius 14 mm) has a groove that
is the rim's V mapped through the roller, so rim and groove touch along the whole flank line on
both flanks. Each roller turns on a Ø2.5 pin. The pin goes in from the front through the front
cheek and rests on the floor of a blind hole in the rear cheek: the rotor axis leans back, so
the pin's own weight keeps it home. The roller has running clearance on the pin, 0.15 mm side
play, and small thrust bosses on the cheeks.

Two rollers fix four of the ring's five free motions; its spin is the drive. The fifth, a
rocking about the rollers, is taken by the **bearer**:

- On the pinion, beyond the heels of its teeth, a smooth cone lies **on the pinion's pitch
  cone** (cone distance 61.45–63.6 mm); behind its end the pinion steps 0.5 mm down.
- On the back of the ring, a lip lies **on the ring's pitch cone** (contact at cone distance
  62.55–63.2 mm). It starts 1.1 mm past the pinion's tooth heels and is relieved at 1.45:1
  inside that. Its root on the ring is 0.8 mm wide.
- Pitch cones roll on each other without slipping, so the ring can rest its weight on the
  pinion. Gravity and the tooth forces press the lip onto the bearer.
- **The mesh depth is therefore set by the two gears themselves**, not by a stack of bearing
  clearances. When the pinion moves inside its bearings, the ring follows it.

**Why ±40° and an 88° V.** The mesh, and with it the bearer, is at 3 o'clock, beside the
ring, not above it. The band's mass sits 28 mm in front of the rim, so the axial weight acts
low on the ring, and the roller on the far side carries about two thirds of it. A roller's V
can only take axial load in proportion to its radial load. With the rollers at ±45° and the
old 97° V, the far roller's front flank was nearly slack (0.10 N); lower rollers would have
unloaded it completely. The steeper V lets each roller take as much axial as radial load, and
the lower rollers put more of the weight on the bearer (0.63 N at rest). At zero friction the
lightest seat (a roller flank or the bearer) still carries 0.137 N in the worst case.

Two stops never touch in service:

- the **tower notch**, a V groove round the rim at the mesh: 0.75 mm clear at its front flank
  and inner face, **1.40 mm at its rear flank**;
- the **catcher**, a V groove on the bottom post, 0.5 mm clear.

They catch the ring if it is knocked, and hold it when the crank is out. The notch is
asymmetric because the rotor follows the pinion: when the hood gives under the crank load
(below), the pinion sits up to 1 mm low, the ring tips back on its rollers to stay on the
bearer, and its rim moves towards the notch's rear flank. At every crank extreme, with every
clearance 0.05 mm larger than drawn, the rim still clears the notch by at least 0.35 mm.

When the crank moves the ring does not pivot about a fixed axis: it rocks on the ends of
the flank lines. `tolerance.rotor_rest` solves its resting pose exactly on sampled surfaces
(both rollers, the bearer cone, notch and catcher).

**Seating.** The rotor stays seated in both crank directions up to μ = 0.55 with one friction
coefficient for everything: the rollers' pin and thrust friction, the tooth flanks (friction
pushing the teeth apart or together), and the tooth force on either flank (on the coast flank
when gravity runs the rotor ahead of the crank). The bearer's static friction is not relied
on. Model: `statics.py`; numbers: `VALIDATION_RESULTS.md`, "Rotor seating".

## The crank train and its stops

Stations along the crank axis, mm from the bevel apex:

| Station | x | |
|---|---|---|
| spigot front end (cross pin at 47.97) | 46.17 | |
| cheek bearing (spigot Ø9.6 in Ø10.0) | 49.77–53.27 | front half stand, rear half hood |
| pinion toe face | 53.42 | **0.15 mm off the cheek: the inward stop** |
| bearer cone (on the pitch cone) | 60.31–62.36 | |
| pinion hub end | 64.84 | 0.15 mm to the sleeve's flat flange |
| tower journal (sleeve Ø10.0 in Ø10.4) | 66.54–77.54 | front half stand, rear half hood |
| sleeve cone flange | 77.69–80.79 | outside the tower |
| crank arm | 81.39 | 0.6 mm off the sleeve: **never a stop** |

- **Inwards**, the pinion's toe face meets the cheek after 0.15 mm.
- **Outwards**, the hub pushes the sleeve's flat flange onto the tower's inner face after
  0.15 + 0.15 = 0.30 mm. The sleeve slides along the hex between the hub and the arm.
- The two bearings straddle the pinion, so the shaft cannot cantilever the gear.
- The mesh and bearer forces push the pinion outwards and away from the ring.

## Crank tower, hood and cap pin

![tower section](images/fig_tower_section.png)

Seen along the crank axis, the tower is split by a 90° V that opens to the rear, with its
corner on the crank axis:

- **lower jaw:** a 45° ramp parallel to the rotor axis. The crank slides up it into mesh, the
  only direction in which a bevel pair can engage.
- **upper jaw:** a 45° overhang growing out of the tower's front wall.
- **seats:** the quarter rounds between the jaws carry the front halves of both bearings.
- **hood (CAP-01):** the wedge that fills the V from behind. Its cavities are level slots open
  to the front, so it slides in over the seated crank. It is the rear half of both bearings
  and the guard over the pinion.
- **cap pin:** vertical, through the hood into the ramp, snug in both parts.

**The hood gives.** It is held by the two jaws (0.15 mm to each face) and by one vertical pin
near its outer end. Its weight drops it onto the ramp; a vertical pin does not resist a
vertical move. The crank load pushes it down the 45° ramp until the pin binds (0.1 + 0.1 mm
horizontally). And because the pin is a single point, the hood can also turn about it: the
crank load on the spigot swings the hood's inner end back until the hood binds between the
jaws of its short outer section. With the gaps as drawn the hood turns up to about 0.8° and
the pinion can sit up to 0.79 mm low (1.03 mm with every clearance 0.05 mm larger).

The mesh does not mind the depth, because the bearer sets it: the ring follows the pinion.
What the give does cost is the room round the ring at the notch (hence the 1.40 mm rear flank)
and a larger tilt and yaw of the crank (next section), which the crowned teeth absorb. A hood
held at both ends (a second pin, or a drawbore) would remove most of it; it is not needed for
the checks, and it would make the hood harder to fit and remove.

## Tolerance extremes (what the analysis assumes)

`tolerance.crank_cases` solves each extreme of the crank train as a linear programme.

- **Bodies and their small motions:** the hex shaft (three translations, tilt, yaw; its turn is
  the drive); the pinion on it, shifting and rocking inside its hex bore's 0.05 mm play; the
  sleeve, shifting and rocking in its own hex play and sliding along the shaft between the
  pinion hub and the crank arm; the hood, free in all six motions as far as the tower's jaws,
  its ramp, the notch block and the cap pin let it.
- **Constraints:** every gap under 1.2 mm between these bodies and what holds them, read from
  the meshes with faces sampled every 1.5 mm, must stay open; the hex plays and the cap pin's
  play are bounds of their own.
- **What is extremised:** one motion of the pinion per case: its pitch point, a tilt, a yaw,
  the end float, a tilt and then the float, or the full float and then a tilt.

With the gaps as drawn:

| Case | Extreme | Limited by |
|---|---|---|
| up / down (towards / away from the ring) | +0.23 / −0.79 mm | both bearings and the hex plays; the hood settled and turned on its pin |
| sideways (along the pitch line) | +0.77 / −0.23 mm | as above (the hood's turn lets the spigot move one way) |
| tilt, spigot towards / away from the ring | +1.80° / −1.97° | bearing ends, toe face, sleeve flange, hex plays, hood |
| yaw | +1.88° / −2.04° | as above |
| end float | −0.15 / +0.30 mm | toe face on the cheek / hub, sleeve flange, tower |
| tilt, then float | +1.26° / −1.38° | as above |
| full float, then tilt | +0.76° / −0.86° at +0.30 mm | as above; at −0.15 mm the toe face holds the pinion square |
| pinion rocking on the shaft | ≤ 0.35° | its hex bore |

The exact mesh check (`analysis.mesh_tolerance_check`) re-solves every case with each
clearance 0.05 mm *larger* than drawn (the extremes grow to tilt +2.5 / −2.8°, yaw ±2.8°,
pitch point 1.03 mm low), rests the rotor on the bearer, centres the teeth in their backlash,
and measures on the exact tooth solids:

- interference, including a tip reaching the other gear's root land: none;
- free play on both flanks: at least 0.094° of crank (the yaw case);
- tip clearance: at least 0.17 mm (full toe-in tilt);
- overlap of the lip with the pinion: none;
- the rim's gap to the notch: at least 0.35 mm.

Results are in `VALIDATION_RESULTS.md`.

## Bevel pair

See `ARCHITECTURE.md` §4 for the full table: pitch cones 78.690° + 11.310° = 90°, common
apex, cone distance 61.188 mm, module 1.5, face 6 mm, backlash 0.25 mm. Tolerance features:

- the ring's teeth end short of the face at both ends (0.35 mm at the heel, 0.25 mm at the
  toe), so the pinion's teeth run on past them whichever way the crank floats or tilts;
- the pinion's teeth are **crowned**: 0.15 mm thinner at the toe, 0.10 mm at the heel, full
  thickness at the middle of the ring's face, so a tilted or yawed shaft keeps play;
- both gears' tips are lowered 0.15 mm at the toe, so a shaft tilted towards the toe keeps its
  tip clearance;
- a 45° relief cone lets the pinion's teeth end cleanly at the bearer.

Verified on the actual solids (`analysis.bevel_mesh_check`): interference at the nominal pose
is zero at every sampled phase. The pinion's free play with the rotor held is symmetric and
constant, which means a constant velocity ratio and correct phasing.

## Bearings, fits and retention

| Interface | Type | Clearance (assumed, per side) | Retention |
|---|---|---|---|
| V rim in two V rollers | rolling, flank line contact | 0 (contact); flanges 0.3 mm off the ring | weight; the bearer takes the fifth motion |
| roller on its pin | plain journal Ø2.5 | 0.20 mm radial, 0.15 mm side play | pin snug in the fork cheeks; in from the front, resting on a 0.8 mm floor in the rear cheek |
| ring lip on the pinion's bearer | pitch cones rolling | 0 (contact) | weight and tooth force |
| ring rim in notch / catcher | safety stops | notch 0.75 front, 1.40 rear; catcher 0.50 mm | — |
| pinion spigot in the cheek | plain journal | 0.20 mm radial | hood + cap pin |
| sleeve in the tower | plain journal Ø10 | 0.20 mm radial | hood + cap pin |
| crank end float | stops | −0.15 / +0.30 mm | toe face / hub, flange, tower |
| hood in the V-mouth | wedge on two 45° faces | 0.15 mm per face; settles and turns as described | vertical cap pin (snug in hood and stand) |
| pinion on the hex shaft | close hex + cross pin | 0.05 mm | press-fit cross pin, recessed |
| sleeve on the hex shaft | close hex, sliding | 0.05 mm | between pinion hub and crank arm |
| segment on the ring | V rib in a V groove, tenon in a slot 7 × 3 | V: none once clamped; slot 0.10 mm radial, 0.25 mm along the ring | tusk key clamps the rib into the groove |
| knob on its post | light press | 0.05 mm | friction |

The rotor cannot fall forward or back: the rim would have to leave two V grooves past the
notch and catcher. It can be lifted out in its own plane, which is how it is assembled. Do
not turn the sculpture upside down.

**Band segments.** Each segment's foot carries a radial V rib (0.9 mm high, 45° flanks) that
sits in a V groove in the ring's front face. The foot and its shoulder stand 0.15 mm off the
ring, so when the tusk key is driven it clamps the rib's flanks into the groove's. Clamped, a
segment can neither turn about its tenon nor slide along the ring: its place is set by the
groove, positively, not by friction. Before the key is driven the tenon alone would let it
turn ±1.64°; a rib printed 0.05 mm off at one end would leave ±0.25°. A segment touches its
neighbour only beyond 0.66° (worst case), so the 0.50 mm joints stay open. The slot has
0.25 mm of tangential clearance on purpose: the V-seat, not the slot, locates the segment
along the ring, and two fits doing the same job would fight.

## Assembly order (no part passes through another)

1. Rollers into their forks from the rotor side, pins in from the front.
2. Segments into the ring (slot numbers match), each rib in its groove, a tusk key through
   each tenon window.
3. Lower the rotor in its own plane onto the rollers, coming from the upper side away from
   the crank tower (30° off the in-plane vertical).
4. Sleeve and pinion on the hex shaft, cross pin pressed in. Bring the crank in level from
   behind and slide it **up the tower ramp, along the rotor axis** (forward and up at 45°,
   12 mm). The bearer meets the lip and lifts the rotor off the notch.
5. Slide the hood in level from behind, drop the cap pin through it, press on the knob.

Every step is walked on the meshes in `ouroboros validate`, with the rotor resting where it
really would at each step (on the notch, then on the bearer). Negative controls are in the
test suite. `ASSEMBLY.md` is the owner's version.

## Backlash and phase error

| Source | Rotor angle | Band orientation |
|---|---|---|
| bevel mesh backlash 0.25 mm (heel) | 0.24° | ±0.12° |
| flat-slat faceting | — | ≤ 1.5° at slat edges; measured 1.49° max, 0.74° rms over 156 sections |
| segment on its V-seat (rib 0.05 mm off at one end) | — | ±0.25° per segment about its tenon |

On reversal the crank turns about 1.2° before the rotor follows (backlash plus the crowning).

## Torque (estimate, assumed friction, not measured)

The rollers turn on pins, so the drag is the pin's bearing friction scaled by pin radius over
roller radius, plus a little slip across the V: much less than sliding shoes. The seating
model in `statics.py` gives the tooth force and handle force for an assumed μ; numbers are in
`VALIDATION_RESULTS.md`, "Hand torque estimate".

Pinion tooth bending at an assumed 20 MPa allows ≈ 0.53 N·m at the crank (on the ring's
5.4 mm working face). The pinion is the
deliberate first-to-fail, replaceable part. This is not a safety rating.

## Guarding

The only gear mesh sits behind the ring inside the tower. The hood covers the pinion from
above and behind with no opening at the back, the tower covers it from below, and the ring
covers the mesh side.

Residual risk: a fingertip can reach the ring teeth from behind, away from the mesh. That is
moving teeth, not a nip. Low-speed hand operation only; this is a display object, not a toy.
