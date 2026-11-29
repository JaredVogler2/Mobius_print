# Mechanism (v0.4.3)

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
| PIN-R1/R2 | roller pins Ø2.5 | 2 | base | roller axles: in from the front, resting on a blind floor in the rear cheek; D holes key their print flat along the ring |
| CAP-01 | crank hood | 1 | base | rear halves of both crank bearings, guard over the pinion |
| HKY-01 | hood key (wedge) | 1 | base | drives the hood into the tower's V and holds it there |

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
sits in **two V rollers** at ±40° from the bottom. Each roller (radius 16 mm) has a groove that
is the rim's V mapped through the roller, so rim and groove touch along the whole flank line on
both flanks. Each roller turns on a Ø2.5 pin. The pin goes in from the front through the front
cheek and rests on the floor of a blind hole in the rear cheek: the rotor axis leans back, so
the pin's own weight keeps it home. The holes are D-shaped: they hold the pin's print flat
facing along the ring, so the roller's load (radial) always bears on the pin's round part. The
roller has running clearance on the pin, 0.15 mm side play, and small thrust bosses on the
cheeks. Under the rotor's weight each roller sits back in those fits: 0.3 mm outwards (bore
and pin) and 0.15 mm to the rear. Every rest pose in the checks has the rollers there, and the
ring then sits about 0.4 mm lower than drawn.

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
the lower rollers put more of the weight on the bearer (0.54 N at μ 0.3). At zero
friction the lightest seat (a roller flank or the bearer) still carries 0.132 N in the worst
case.

Two stops never touch in service:

- the **tower notch**, a V groove round the rim at the mesh: 0.75 mm clear at its front flank
  and inner face, **1.40 mm at its rear flank**;
- the **catcher**, a V groove on the bottom post, 1.0 mm clear as drawn (about 0.59 mm
  with the rollers sitting back in their fits, at least 0.36 mm at every crank extreme with every
  clearance 0.05 mm larger).

They catch the ring if it is knocked, and hold it when the crank is out. The notch is
asymmetric because the rotor follows the pinion: when the pinion sits low in its bearings, the
ring tips back on its rollers to stay on the bearer, and its rim moves towards the notch's rear
flank. (Up to v0.4.1 the hood could give under the crank load and the pinion sat up to 1 mm low;
the hood key has removed that, and the rear flank keeps its 1.40 mm as margin.) At every crank
extreme, with every clearance 0.05 mm larger than drawn and the rollers back in their fits, the
rim clears the notch by at least 0.39 mm.

When the crank moves the ring does not pivot about a fixed axis: it rocks on the ends of
the flank lines. `tolerance.rotor_rest` solves its resting pose exactly on sampled surfaces
(both rollers, the bearer cone, notch and catcher).

**Seating.** The rotor stays seated in both crank directions up to μ = 0.54 with one friction
coefficient for everything: the rollers' pin and thrust friction, the tooth flanks (friction
along the tooth profile, either way), and the tooth force on either flank (on the coast flank
when gravity runs the rotor ahead of the crank). The bearer's static friction is not relied
on. Model: `statics.py`; numbers: `VALIDATION_RESULTS.md`, "Rotor seating".

## The crank train and its stops

Stations along the crank axis, mm from the bevel apex:

| Station | x | |
|---|---|---|
| spigot front end (cross pin at 47.97) | 46.17 | |
| cheek bearing (spigot Ø9.6 in Ø10.0) | 49.77–53.27 | front half stand, rear half hood (its seat pad) |
| pinion toe face | 53.42 | **0.15 mm off the cheek: the inward stop** |
| bearer cone (on the pitch cone) | 60.31–62.36 | |
| pinion hub end | 64.84 | 0.15 mm to the sleeve's flat flange |
| tower journal (sleeve Ø10.0 in Ø10.4) | 66.54–77.54 | front half stand, rear half hood; hood key at 70.04, the hood's outer seat pad 75.54–77.54 |
| sleeve cone flange | 77.69–80.79 | outside the tower |
| crank arm | 81.39 | 0.6 mm off the sleeve: **never a stop** |

- **Inwards**, the pinion's toe face meets the cheek after 0.15 mm.
- **Outwards**, the hub pushes the sleeve's flat flange onto the tower's inner face after
  0.15 + 0.15 = 0.30 mm. The sleeve slides along the hex between the hub and the arm.
- The two bearings straddle the pinion, so the shaft cannot cantilever the gear.
- The mesh and bearer forces push the pinion outwards and away from the ring.

## Crank tower, hood and hood key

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
- **hood key (HKY-01):** a wedge 4.8 mm wide along the crank, 5.45 mm thick and
  69 mm long, driven down through a slot in the hood into a slot in the stand behind it.
  From the bottom: a 4.2 mm tail, which runs 8 mm into a narrow channel in the stand;
  a 1:12 taper on its front face (15.0 mm long), which bears on a 4 mm band of the hood
  just above the hood's bottom face; the body; and a T-head, 8 mm front to back, with a
  Ø1.8 mm hole for a paper clip just under it.

**The hood is clamped.** It touches the jaws only at two **seat pads**: the spigot cheek, and
the last 2 mm of the journal wall, beyond the key. Everywhere else it stands 0.5 mm off. The
pads themselves stand 0.3 mm off over the last 0.5 mm before the hood's rear face (its
first printed layers, which spread) and under the roof (where the stand's jaw ends in a knife
edge), so no pad bears on an edge that will not print true. The key sits between the pads,
1 mm of stand from the pinion tray, as close to the cheek as the crank's way in allows. Along
the crank the hood has 0.15 mm of play between its steps; the crank model lets it sit anywhere
in it.

**The stand carries the key.** The band pushes the key rearwards 8.6 mm above the line where
the key's back bears on the stand: the front edge of a level land 0.65 mm under the ramp's edge,
a square corner with stand behind it (the ramp alone would leave a 45° knife edge there).
11.7 mm below that line the tail bears forwards on the channel's front wall, 0.10 mm away at
first touch. These two contacts in the stand take the key's whole moment, so the key never
leans on the hood: it stands 1.5 mm off the hood's slot behind it, all the way up. The hood
feels only the band's push and its friction.

How hard it clamps (`hoodkey.py`; a model with an assumed push and assumed friction):

- The key is pushed home with about 3 kg (30 N, assumed). Friction on its three bearings
  (band, land, channel) takes most of the push: the band force is 21–39 N for friction 0.4–0.2
  (the same friction on the key and the pads).
- Hood and key are two rigid bodies with all six equilibrium equations each. Every contact
  face enters as its corner points, each with an eight-sided friction pyramid: both V faces of
  each pad, the band, the land, the channel and the hood's axial steps (one at a time: two
  faces with clearance between them cannot bear at once).
  The band force is fixed at the preload; the weights, the bearing loads that reach the hood
  (outside the stand's 90° arc) and a force on the knob in 62 directions, along the crank
  too, are applied.
- At rest they stand with friction of 0.021 or more (required: no more than 0.10).
- They hold 7.3 / 8.0 / 9.2 N on the knob in its weakest direction (rearwards and up) at
  friction 0.4 / 0.3 / 0.2: 18–23 times the largest cranking force (0.40 N; required ten
  times, 4.0 N). With frictionless pads, 4.2 N. Refined round the weakest direction (to a
  quarter of a degree, `scripts/knob_directions.py`) these limits are at most 1.3 % lower:
  7.24 N at friction 0.4, 4.18 N with frictionless pads.
- The key self-locks with at least 8.5 times the friction it needs; its bending stress is at
  most 24 MPa (at friction 0.2), about half of PLA+'s strength along its layers. Pulling
  it out takes about 25–28 N (2.5–3 kg) on a paper clip through the hole, or a lever under
  the head.
- **Stroke** (an estimate: the key bends between the land and the channel, each bearing yields a
  little, the band on the slot's bridge counted as a yielding line, and slots and key may print
  0.1 mm off, which is 1.2 mm of key travel): from first touch the key goes down
  4.9–5.9 mm (±1.2 mm), within its 7.5 mm budget. Its head's underside then stands
  4.6–5.6 mm above the roof (3.4–6.8 mm with the print scatter), the pull hole's centre
  2.1–5.5 mm. The taper covers the band over the whole budget. (The fifth review finds 1.2 mm
  more travel once the drawn gaps the key closes before it bears on its tail are counted, and a
  head 2.0–7.6 mm above the roof over friction 0.2–0.4 with scatter; V1, fixed in v0.4.4.)
- PLA creeps, so the key is pushed home again after a week.
- **Without preload** (the key resting at first touch; it self-locks, so it does not rise;
  `scripts/hood_free_play.py`, rigid parts): the hood can move each crank bearing at most
  0.33 mm (rearwards and up), 0.035 mm into the mesh and 0.16 mm along the crank before the key,
  the relieved faces and the steps stop it. That is less into the mesh than the 0.05 mm
  envelope the mesh checks allow, so an unclamped hood loosens the mesh but cannot jam it. A
  push on the knob beyond the limits above can move the hood only within the same bounds. The
  3 kg push takes this play out.

In v0.4.2 the key's tail was free and its band 6.8 mm above the stand's edge, so the key leaned
back on the hood at the roof. The fourth review showed that the hood then stood only by pad
friction (μ ≥ 0.11 at rest, 1.6–4.1 N on the knob), and that the band, drawn 1:15.5 against
the key's 1:12, left the key's head at the roof (D60). Up to v0.4.1 the hood was held by one
vertical pin with clearance and could turn about 1° on it; with the 0.05 mm envelope that left
the mesh only 0.03–0.11° of play.

## Tolerance extremes (what the analysis assumes)

`tolerance.crank_cases` solves each extreme of the crank train as a linear programme.

- **Bodies and their small motions:** the hex shaft (three translations, tilt, yaw; its turn is
  the drive); the pinion on it, shifting and rocking inside its hex bore's 0.05 mm play; the
  sleeve, shifting and rocking in its own hex play and sliding along the shaft between the
  pinion hub and the crank arm. The hood is clamped (above) but may sit anywhere within its
  steps' play along the crank (±0.15 mm): a variable of every case, so every gap to the hood
  moves with it.
- **Constraints:** every gap under 1.2 mm between these bodies and what holds them, read from
  the meshes with faces sampled every 1.5 mm, must stay open; the hex plays are bounds of their
  own.
- **What is extremised:** one motion of the pinion per case: its pitch point, a tilt, a yaw, a
  mix of tilt and yaw every 30°, the end float, a tilt and then the float, or the full float
  and then a tilt or a mix: 34 cases. Round the direction with the least play (free float, and
  full outward float) the mixes are then taken every 5° over ±25° (20 more), and the case
  with the least play of all is measured at nine mesh phases instead of three.

With the gaps as drawn:

| Case | Extreme | Limited by |
|---|---|---|
| up / down (towards / away from the ring) | ±0.23 mm | both bearings and the hex plays |
| sideways (along the pitch line) | ±0.23 mm | as above |
| tilt, spigot towards / away from the ring | ±1.21° | bearing ends, toe face, sleeve flange, hex plays |
| yaw | ±1.21° | as above |
| tilt and yaw mixed | up to 1.25° in any direction | as above |
| end float | −0.15 / +0.30 mm | toe face on the cheek / hub, sleeve flange, tower |
| tilt, then float | up to ±0.85° | as above |
| full float, then tilt | up to ±0.86° at +0.30 mm | as above (the hood's axial play adds to it); at −0.15 mm the toe face holds the pinion square |
| pinion rocking on the shaft | ≤ 0.35° | its hex bore |

The exact mesh check (`analysis.mesh_tolerance_check`) re-solves every case with each
clearance 0.05 mm *larger* than drawn (the extremes grow to ±1.76° of tilt or yaw and ±0.32 mm
up or down), rests the rotor on the bearer with both rollers back in their fits, centres the
teeth in their backlash, and measures on the exact tooth solids (54 cases with the refinement):

- interference, including a tip reaching the other gear's root land: none;
- free play on both flanks: at least 0.194° of crank (dir_305; nine phases at the
  worst case: 0.194°);
- tip clearance: at least 0.22 mm;
- overlap of the lip with the pinion: none;
- the rim's gap to the notch: at least 0.39 mm.

The surface zones of the contact pairs and the pinion's housing are checked at the 34
envelope poses. Results are in `VALIDATION_RESULTS.md`.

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
| roller on its pin | plain journal Ø2.5 | 0.20 mm radial, 0.15 mm side play | pin snug in D holes in the fork cheeks (print flat along the ring); in from the front, resting on a 0.8 mm floor in the rear cheek |
| ring lip on the pinion's bearer | pitch cones rolling | 0 (contact) | weight and tooth force |
| ring rim in notch / catcher | safety stops | notch 0.75 front, 1.40 rear; catcher 1.0 mm | — |
| pinion spigot in the cheek | plain journal | 0.20 mm radial | hood + its key |
| sleeve in the tower | plain journal Ø10 | 0.20 mm radial | hood + its key |
| crank end float | stops | −0.15 / +0.30 mm | toe face / hub, flange, tower |
| hood in the V-mouth | wedge on two 45° faces | none at its two seat pads (driven home), 0.5 mm elsewhere; 0.15 mm at its steps along the axis | hood key (1:12 wedge, self-locking) |
| pinion on the hex shaft | close hex + cross pin | 0.05 mm | press-fit cross pin, recessed |
| sleeve on the hex shaft | close hex, sliding | 0.05 mm | between pinion hub and crank arm |
| segment on the ring | two pads on the ring face and a V rib in a V groove; tenon in a slot 7 × 3 | none once clamped; slot 0.10 mm radial, 0.25 mm along the ring | tusk key clamps pads and rib |
| knob on its post | light press | 0.05 mm | friction |

The rotor cannot fall forward or back: the rim would have to leave two V grooves past the
notch and catcher. It can be lifted out in its own plane, which is how it is assembled. Do
not turn the sculpture upside down.

**Band segments.** Each segment stands on the ring face on a 12 mm foot. Two small pads at
the foot's joint end, inside and outside the tenon slot, rest on the face; a radial V rib
(45° flanks, reaching 0.75 mm into the groove) at its far end sits in a V groove in the ring.
The rest of the foot stands 0.30 mm off, so the pads stand 0.28 mm proud of it: bumps on a
face that is vertical in print, tall enough not to print flush. The tusk key pulls the tenon
down 0.7 mm beyond the pads, between pads and rib, so all three stay loaded (the rib takes about a tenth of the pull). The rib fixes the
segment along the ring and against turning about its tenon; pads and rib, 9.5 mm apart, fix its
tilt. Its place is set positively, not by friction.

- Before the key is driven the tenon alone would let it turn ±1.64°.
- A rib printed 0.05 mm off at one end leaves ±0.28° of yaw; its seat printed 0.05 mm deeper or
  shallower tilts the segment ±0.30° about the pads.
- A segment touches its neighbour only beyond 1.34° of yaw and 0.79° of tilt (worst cases), so the
  1.0 mm joints stay open at twice either tolerance, and at a seat error of up to
  0.13 mm (the rig checks the joints with feeler gauges).

The slot has 0.25 mm of tangential clearance on purpose: the seat, not the slot, locates the
segment along the ring, and two fits doing the same job would fight. In v0.4.1 the key pulled
5 mm from a single rib while the foot stood off the ring, so it tipped every segment 1.3° about
the rib; the pads at the joint end now take that pull.

## Assembly order (no part passes through another)

1. Rollers into their forks from the rotor side, pins in from the front.
2. Segments into the ring (slot numbers match), each rib in its groove and its pads on the ring
   face, a tusk key through each tenon window.
3. Lower the rotor in its own plane onto the rollers, coming from the upper side away from
   the crank tower (30° off the in-plane vertical).
4. Sleeve and pinion on the hex shaft, cross pin pressed in. Bring the crank in level from
   behind and slide it **up the tower ramp, along the rotor axis** (forward and up at 45°,
   12 mm). The bearer meets the lip and lifts the rotor off the notch.
5. Slide the hood in level from behind, push the hood key down through it with about 3 kg (its
   head then stands 4.6–5.6 mm above the roof), press on the knob.

Every step is walked on the meshes in `ouroboros validate`, with the rotor resting where it
really would at each step (on the notch, then on the bearer). Negative controls are in the
test suite. `ASSEMBLY.md` is the owner's version.

## Backlash and phase error

| Source | Rotor angle | Band orientation |
|---|---|---|
| bevel mesh backlash 0.25 mm (heel) | 0.24° | ±0.12° |
| flat-slat faceting | — | ≤ 1.5° at slat edges; measured 1.49° max, 0.74° rms over 156 sections |
| segment on its seat (rib 0.05 mm off) | — | ±0.28° about its tenon, ±0.30° about its pads |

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
