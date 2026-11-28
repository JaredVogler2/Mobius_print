# Mechanism (v0.4.0)

## Parts and drive graph

| ID | Part | Qty | Group | Role |
|---|---|---|---|---|
| CRK-01 | crankshaft (hex bar + arm + knob post) | 1 | crank | input |
| KNB-01 | knob | 1 | crank | grip |
| SLV-01 | journal sleeve | 1 | crank | round journal on the hex bar; slides along it between the pinion hub and the arm |
| PNN-01 | bevel pinion 16 T with spigot and bearer cone | 1 | crank | drives the ring; carries the ring's lip on its bearer; weak link |
| PIN-S1 | shaft cross pin Ø2.2 | 1 | crank | fixes the pinion to the shaft (press fit, recessed 0.2 mm each end) |
| RNG-01 | track ring (bevel ring gear 80 T + V rim + bearer lip) | 1 | rotor | driven gear, rolling race, segment carrier |
| BND-01…12 | band segments | 12 | rotor | the knot |
| KEY-01…12 | tusk keys | 12 | rotor | lock each tenon behind the ring |
| STD-01 | stand (plinth, two roller forks, bottom post with catcher, crank tower with notch) | 1 | base | frame; front halves of both crank bearings |
| ROL-01/02 | V rollers | 2 | base | carry the rotor |
| PIN-R1/R2 | roller pins Ø2.5 | 2 | base | roller axles (snug in the fork cheeks) |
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

The track ring has a V rim (5.0 × 2.2 mm, flat tip) on its outer edge. It sits in **two V
rollers** at ±45° from the bottom. Each roller's groove is the rim's V mapped through the
roller, so rim and groove touch along the whole flank line on both flanks. Each roller turns
on a Ø2.5 pin held snug in the two cheeks of its fork. The roller has running clearance on
the pin, 0.15 mm side play, and small thrust bosses on the cheeks.

Two rollers fix four of the ring's five free motions; its spin is the drive. The fifth, a
rocking about the rollers, is taken by the **bearer**:

- On the pinion, beyond the heels of its teeth, a smooth cone lies **on the pinion's pitch
  cone** (cone distance 61.5–63.6 mm).
- On the back of the ring, a lip lies **on the ring's pitch cone** (contact at cone distance
  62.1–63.2 mm). It starts 0.6 mm past the pinion's tooth heels and is relieved at 45° inside
  that. Its root on the ring is 0.8 mm wide.
- Pitch cones roll on each other without slipping, so the ring can rest its weight on the
  pinion. Gravity and the tooth forces press the lip onto the bearer.
- **The mesh depth is therefore set by the two gears themselves**, not by a stack of bearing
  clearances. When the pinion moves inside its bearings, the ring follows it.

Two stops never touch in service:

- the **tower notch**, a V groove round the rim at the mesh, 0.75 mm clear on both flanks;
- the **catcher**, a V groove on the bottom post, 0.5 mm clear.

They catch the ring if it is knocked, and hold it when the crank is out.

When the crank moves the ring does not pivot about a fixed axis: it rocks on the ends of
the flank lines. `tolerance.rotor_rest` solves its resting pose exactly on sampled surfaces
(both rollers, the bearer cone, notch and catcher). The rotor stays seated in both crank
directions in the friction model (`statics.py`; results in `VALIDATION_RESULTS.md`, "Rotor
seating").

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

**The hood settles.** Its weight drops it onto the ramp, closing the 0.15 mm gap; a vertical
pin does not resist a vertical move. Then its weight and the crank load, both pushing down
the 45° ramp, slide it along the ramp until the pin binds (0.1 + 0.1 mm horizontally). That
is 0.43 mm along the load direction in all (`tolerance.hood_settle`).

So in service the pinion sits up to 0.63 mm lower than drawn: 0.2 mm running clearance plus
the settle. The ring follows it down on the bearer (about 0.8° of tip on the rollers), which
is why the notch is 0.75 mm clear. A hood with zero give (a drawbore or tapered cap pin) is a
possible refinement; it is not needed for the mesh, because the bearer sets the depth.

## Tolerance extremes (what the analysis assumes)

`tolerance.crank_cases` solves each extreme of the crank train as a linear programme.

- **Variables:** five small motions of the shaft (three translations, two tilts); the sleeve
  sliding on its hex; the hood anywhere between drawn and settled.
- **Constraints:** every gap under 1.2 mm between the crank train and the stand or hood, read
  from the meshes, must stay open.
- **What is extremised:** one motion per case, at the mesh pitch point, or a tilt, or the end
  float.

With the gaps as drawn:

| Case | Extreme | Limited by |
|---|---|---|
| up / down (towards / away from the ring) | +0.20 / −0.63 mm | both bearings; the hood settled |
| sideways (along the pitch line) | ±0.20 mm | both bearings |
| tilt, spigot towards / away from the ring | +1.29° / −1.27° | bearing ends, toe face, sleeve flange |
| yaw | ±0.83° | both bearings |
| end float | −0.15 / +0.30 mm | toe face on the cheek / hub, sleeve flange, tower |
| tilt with end float | ±0.9° with −0.0 to +0.18 mm | as above |

The exact mesh check (`analysis.mesh_tolerance_check`) re-solves every case with each
clearance 0.05 mm *larger* than drawn, rests the rotor on the bearer, centres the teeth in
their backlash, and measures:

- interference;
- free play on both flanks;
- overlap of the lip with the pinion.

Results are in `VALIDATION_RESULTS.md`.

## Bevel pair

See `ARCHITECTURE.md` §4 for the full table: pitch cones 78.690° + 11.310° = 90°, common
apex, cone distance 61.188 mm, module 1.5, face 6 mm, backlash 0.20 mm. The pinion's teeth
are thinned 0.15 mm towards the toe, so a tilted shaft keeps play. A 45° heel relief cone
lets the teeth end cleanly at the bearer.

Verified on the actual solids (`analysis.bevel_mesh_check`): interference at the nominal pose
is zero at every sampled phase. The pinion's free play with the rotor held is symmetric and
constant, which means a constant velocity ratio and correct phasing.

## Bearings, fits and retention

| Interface | Type | Clearance (assumed, per side) | Retention |
|---|---|---|---|
| V rim in two V rollers | rolling, flank line contact | 0 (contact); flanges 0.3 mm off the ring | weight; the bearer takes the fifth motion |
| roller on its pin | plain journal Ø2.5 | 0.20 mm radial, 0.15 mm side play | pin snug in the fork cheeks, blind in the front cheek (0.8 mm floor) |
| ring lip on the pinion's bearer | pitch cones rolling | 0 (contact) | weight and tooth force |
| ring rim in notch / catcher | safety stops | 0.75 / 0.50 mm | — |
| pinion spigot in the cheek | plain journal | 0.20 mm radial | hood + cap pin |
| sleeve in the tower | plain journal Ø10 | 0.20 mm radial | hood + cap pin |
| crank end float | stops | −0.15 / +0.30 mm | toe face / hub, flange, tower |
| hood in the V-mouth | wedge on two 45° faces | 0.15 mm per face, settles as described | vertical cap pin (snug in hood and stand) |
| pinion on the hex shaft | snug hex + cross pin | 0.10 mm | press-fit cross pin, recessed |
| segment tenon in the ring slot | snug slot 7 × 3 | 0.10 mm | tusk key clamps the 9 × 15 mm foot |
| knob on its post | light press | 0.05 mm | friction |

The rotor cannot fall forward or back: the rim would have to leave two V grooves past the
notch and catcher. It can be lifted out in its own plane, which is how it is assembled. Do
not turn the sculpture upside down.

**Band segments.** With its key tight, a segment can still turn a little about its tenon,
parallel to the rotor axis. It touches a neighbour after 0.53–1.8°, while the tenon's fit
alone would allow 1.64°. The even seams therefore rely on the key's clamp: re-seat the keys
after the first week. With every segment at the full fit yaw, the band still clears the
stand (tolerance cases `segments_yaw_*`).

## Assembly order (no part passes through another)

1. Rollers into their forks from the rotor side, pins in from behind.
2. Segments into the ring (slot numbers match), a tusk key through each tenon window.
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
| bevel mesh backlash 0.20 mm (heel) | 0.19° | ±0.10° |
| flat-slat faceting | — | ≤ 1.5° at slat edges; measured 1.49° max, 0.74° rms over 156 sections |
| tenon position in slot (±0.1 mm at r 48) | — | ±0.12° per segment about the axis |

On reversal the crank turns about 1° before the rotor follows (heel backlash plus the toe
relief).

## Torque (estimate, assumed friction, not measured)

The rollers turn on pins, so the drag is the pin's bearing friction scaled by pin radius over
roller radius, plus a little slip across the V: much less than sliding shoes. The seating
model in `statics.py` gives the tooth force and handle force for an assumed μ; numbers are in
`VALIDATION_RESULTS.md`, "Hand torque estimate".

Pinion tooth bending at an assumed 20 MPa allows ≈ 0.59 N·m at the crank. The pinion is the
deliberate first-to-fail, replaceable part. This is not a safety rating.

## Guarding

The only gear mesh sits behind the ring inside the tower. The hood covers the pinion from
above and behind with no opening at the back, the tower covers it from below, and the ring
covers the mesh side.

Residual risk: a fingertip can reach the ring teeth from behind, away from the mesh. That is
moving teeth, not a nip. Low-speed hand operation only; this is a display object, not a toy.
