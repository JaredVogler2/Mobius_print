# OUROBOROS — architecture (stage 01, gate G1)

Status: **G1 passed digitally.** Selected architecture: **E — slatted Möbius "knot" band
built as one rigid rotor, turning on a hidden bevel ring gear** (owner decision, see
`DECISIONS.md` D7–D9). All numbers below come from `src/ouroboros/config.py`; evidence is in
`VALIDATION_RESULTS.md` (generated) and `study/vane_ring_prototype.json`.

## 1. Mathematical target

Centreline, in the rotor frame (z = rotation axis):

    C(θ) = R (cos θ, sin θ, 0),   e_r = (cos θ, sin θ, 0),  e_t = (−sin θ, cos θ, 0),  e_z = (0,0,1)

Band direction and normal, and the reference surface:

    u(θ) = cos α · e_r + sin α · e_z        n(θ) = −sin α · e_r + cos α · e_z
    S(θ, s) = C(θ) + s · u(θ),   s ∈ [−a, a]
    α(θ, φ) = θ/2 − φ/2 + α₀           (brief:  α = θ/2 − φ/2)

- **Closure.** α(θ + 2π) = α(θ) + π, so u reverses: the symmetric section, as an unoriented
  line, closes on itself with a half twist. As a solid, the material point (s, t) at θ + 2π
  is the point (−s, −t) at θ (`tests/test_kinematics.py::test_surface_closes_as_a_solid`).
- **Traveling twist.** α(θ, φ) = α(θ − φ, 0): the pattern at phase φ is the φ = 0 pattern
  moved round the loop by φ. Equivalently S(·, ·, φ) is S(·, ·, 0) rotated about the z axis
  by φ — *the target surface motion is a rigid rotation of the band about its own axis.*
- **Repeat.** One full turn of φ. A colour pattern returns only after the full turn; nothing
  repeats earlier, because a half-twisted band rotated by less than 2π has a different α at
  every fixed place.

![reference surface and orientation field](images/fig_reference_surface.png)

This is a segmented, Möbius-*inspired* display: 60 flat rigid slats approximate the surface.
It is not a continuously joined one-sided strip and makes no claim of impossible motion.

## 2. What the owner asked for

A **knot-shaped** band like the reference picture: very wide (a/R ≈ 0.65), constant
thickness, hairline slat seams, no outer hoop, on A-frame supports with visible gears and a
hand crank. Width matters: the "knot" look is exactly the reference surface with a wide
band, seen obliquely.

## 3. Architectures compared

Packaging numbers for A, B, C were computed with coarse CadQuery volumes and exact booleans at
one common ring size (`study/vane_ring_prototype.json`); C was then fully modelled and
verified before it was set aside.

| | Architecture | How the twist travels | Verdict |
|---|---|---|---|
| A | Rotating annular spur gear → 12 station pinions → miter bevels → tangent vane shafts | each vane pivots in place | **Rejected.** The vertical miter stands in every seam: only 8 % (module 1.5) to 35 % (module 1.0) of the loop can carry vane; 37 gears, 49 bearings, a 140 mm printed track bearing. |
| B | Rotating face cam + follower lever per vane | vanes oscillate ±60° | **Rejected.** Zero net twist: it is a wave, not a half-twisted band. Orientation error up to 90° (rms 33°) against the target. |
| C | Closed ring of crown-bevel pairs between tangent vane shafts, in a split hoop | each vane pivots in place | **Built and verified digitally, then rejected on appearance.** Conjugate mesh (0 mm³ interference, ±0.004° error), 360-pose sweep with 0 collisions. But every station needs a ≈ 12 mm seam (gear pair + frame fin), coverage 65 %, and pivoting blades collide at the inner radius once a/R exceeds ≈ 0.3 — it cannot make the knot. Renders: `images/study_vane_ring_*.png`. |
| D | "Bead chain": ≈ 70 thin slats pivoting individually on a circular spine | each slat pivots in place | **Rejected.** Couplings must hide in the hub (r ≈ 6 mm): 0.1 mm of clearance is ≈ 1° per joint, 36 joints in series (≈ 34° lost motion). A common drive member cannot reach the hubs without crossing the swept torus. Uniform slats also collide at the inner radius. |
| F | "Möbius gear" style: fixed twisted ring gear, planet gears, moving inner toothed band | band slides along itself | **Rejected for PLA+.** The moving band must flex continuously (it is rubber-like in the well-known original). Not possible as one rigid part; TPU or a jointed-link chain would break the PLA+-only rule and cannot be verified digitally. |
| **E** | **Rigid slatted knot band on a rear ring gear, turned by a bevel pinion** | **the whole band rotates about its axis** | **Selected.** Reproduces the target surface motion exactly (§1), 100 % coverage with 1.0 mm joints (as wide as the slat seams), 37 parts, one gear mesh, all rigid PLA+. |

![coverage](images/fig_architecture_coverage.png)

**Trade-off, stated plainly.** In E the slats do not pivot individually: the band turns as one
piece, so the seams travel with it. For the orientation *field* — which is what the brief
defines and what the eye reads as "the twist travelling round the loop" — this is the exact
motion. It is the only way to have the knot shape in rigid PLA+.

## 4. Selected design

| Quantity | Value |
|---|---|
| Centreline radius R | 52 mm |
| Band half width a (width) | 34 mm (68 mm), a/R = 0.65 |
| Band thickness (constant) | 7.0 mm, corner radius 2.2 mm |
| Slats | 60 flat slats, 3° twist step, 1.0 × 0.8 mm seam grooves |
| Printed band segments | 12 (5 slats each), constant 1.0 mm joints, each located by a clamped seat: two pads and a V rib, the key's pull between them |
| Track ring | bevel ring gear 80 T, module 1.5 (pitch r 60), V rim r 61.0–63.2, bearer lip, 12 tenon slots |
| Pinion / ratio | 16 T with spigot and bearer cone; 5 crank turns per rotor turn |
| Rotor tilt | plane leans back 45° |
| Supports | 2 V rollers (r 16) at ±40° from the bottom + the pitch-cone bearer at the mesh; notch and catcher as safety stops |
| Envelope incl. crank sweep | see `VALIDATION_RESULTS.md` (target 195, limit 203.2) |
| Parts | 37 printed parts, 24 unique designs, no purchased hardware (bumper pads recommended) |
| Mass (estimate) | ≈ 443 g (stand at 40 % infill) |

### Drive path (single degree of freedom)

    crank handle ─ hex shaft ─ bevel pinion 16T ══ bevel ring gear 80T (track ring)
                                                   └─ 12 tusk tenons ─ 12 band segments

Mobility: 15 rotating bodies (crank, pinion, ring, 12 segments) − 14 constraints (1 hex
joint, 1 gear mesh, 12 rigid tenon joints) = **1 DOF**, no closed loops, no redundant
constraint (`kinematics.mobility`). There are no independently "synchronised" joints: every
slat is rigidly part of the body the gear turns.

### Bevel stage

| | Ring gear | Pinion |
|---|---|---|
| Teeth | 80 | 16 |
| Pitch cone half angle γ | 78.690° | 11.310° (sum 90°: shaft angle) |
| Outer pitch radius | 60.0 mm | 12.0 mm |
| Cone distance (common apex) | 61.188 mm | 61.188 mm |
| Face width | 6 mm on the pitch radius = 0.10 × cone distance; the ring's teeth end 0.35 mm short at the heel and 0.25 mm at the toe (5.4 mm working) | runs on past the ring's teeth; crowned |
| Addendum / dedendum coefficient | 0.90 / 1.25 | 1.00 / 1.15 |
| Tip (face) / root cone | 79.954° / 76.935° | 12.714° / 9.695° |
| Base cone (20° pressure angle) | 67.138° | 10.620° |
| Virtual teeth z / cos γ | 408 | 16.3 |
| Top land at the outer end | 1.24 mm | 0.86 mm |

- Tooth flanks are **spherical involutes** (`gears.py`): conical ruled surfaces through the
  common apex, so the pair is conjugate with constant ratio.
- Undercut/interference: the ring addendum 0.90 m is below the limit 0.5·z_v·sin²α = 0.954 m
  for the 16-tooth pinion. Module at the inner end is 1.35 mm.
- Backlash 0.25 mm at the outer pitch circle (0.24° of rotor, 1.19° of crank). The pinion's
  teeth are crowned (0.15 mm thinner at the toe, 0.10 mm at the heel) and both gears' tips
  are lowered 0.15 mm at the toe, so the mesh keeps play and tip clearance when the crank
  tilts or yaws inside its clearances.
- Phasing: the ring has a tooth centred on rotor +x at ψ = 0; the pinion needs a space at
  azimuth 3π/2 − tilt in its own frame. `kinematics.crank_shaft_angle` implements this and
  the solids confirm it (0 mm³ interference, symmetric free play).

![drive section](images/fig_drive_section.png)

### Supports and bearings

- The rotor's V rim (4.2 × 2.2 mm, an 88° V) runs in **two V rollers** (radius 16) at ±40°
  from the bottom. Rim and groove touch along whole flank lines. The rollers turn on pins in
  forks on the A-frame legs; each pin enters from the front, rests on a blind floor, and is
  keyed by a D hole so that its print flat faces along the ring.
- A **pitch-cone bearer** takes the fifth motion. The pinion carries a smooth cone on its
  pitch cone beyond the tooth heels, and the ring a lip on its pitch cone. The ring rests on
  the pinion, and the mesh depth is set by the gears (`MECHANISM.md`).
- A V notch on the tower (0.75 mm clear at its front flank, 1.40 mm at its rear flank) and a
  V catcher on the bottom post (1.0 mm clear) are safety stops; neither touches in service,
  even with both rollers sitting back in their fits.
- The crank shaft is a flat-printed hex bar. The pinion's spigot runs in a cheek bearing and
  a round journal sleeve (Ø10) in the tower, so the two bearings straddle the pinion. The
  tower is split by a V-mouth that opens to the rear; a wedge-shaped hood closes both
  bearings from behind, and a wedge key driven down through it presses it into the V on two
  seat pads and holds it there.
- End float is −0.15 / +0.30 mm: the pinion's toe face on the cheek; the hub, the sleeve
  flange and the tower.
- Struts never obstruct anything: everything that rotates is one body. The stand is cut by
  the rotor's swept volume + 1.6 mm at build time (`stand.rotor_keepout`).

### Index table (assembly phase)

Segments are engraved 01–12 on their joint face; the ring is engraved 01–12 beside its slots.
θ is measured in the rotor frame; α₀ = 90°.

| Segment | θ range | α at its first slat (mod 180°) | Slats | Colour group |
|---|---|---|---|---|
| 01 | 0–30° | 90° | 1–5 | blue |
| 02 | 30–60° | 105° | 6–10 | blue |
| 03 | 60–90° | 120° | 11–15 | blue |
| 04 | 90–120° | 135° | 16–20 | blue |
| 05 | 120–150° | 150° | 21–25 | blue |
| 06 | 150–180° | 165° | 26–30 | blue |
| 07 | 180–210° | 0° | 31–35 | purple |
| 08 | 210–240° | 15° | 36–40 | purple |
| 09 | 240–270° | 30° | 41–45 | purple |
| 10 | 270–300° | 45° | 46–50 | purple |
| 11 | 300–330° | 60° | 51–55 | purple |
| 12 | 330–360° | 75° | 56–60 | purple |

Each tenon only fits its slot one way and each segment's web is shaped for its own twist, so
a segment in the wrong slot does not line up with its neighbours — indexing is positive.

## 5. Risk register

| # | Risk | Likelihood | Effect | Mitigation / evidence |
|---|---|---|---|---|
| R1 | Roller pins bind or the rollers drag | low | stiff crank | large rollers (r 16) on Ø2.5 pins with running clearance and thrust bosses; the seating model, with one μ for rollers and teeth (tooth friction along the profile), keeps the rotor seated beyond μ 0.5 (`VALIDATION_RESULTS.md`); the rig measures the handle force |
| R2 | Printed fits off (tenon slots, journals, hex, roller pins) | medium | loose or tight joints | coupons with ladders; all fits PROVISIONAL until G2 |
| R3 | Band seams uneven: a segment turns or tilts if its seat is off or its key loose | low | seams uneven or touching (cosmetic) | each foot sits on two pads and a V rib 9.5 mm apart with the key's pull between them: positive location; constant 1.0 mm joints, closing only beyond twice the yaw and twice the tilt of a 0.05 mm seat error; re-seat keys after a week |
| R4 | Pinion tooth failure under abuse | low | no drive | 16 T pinion is the designated replaceable weak link (estimate in `VALIDATION_RESULTS.md`, 20 MPa assumed); 2 spares |
| R5 | Rotor lifted or tipped out of the rollers | low | parts drop | the seating model holds both crank directions beyond μ 0.5 without relying on the bearer's friction; every seat keeps load at zero friction; notch and catcher stop it; do not invert or tip forward |
| R6 | Light sculpture tips or skids when pushed | medium | falls over | CoM well inside the rim (numbers in `VALIDATION_RESULTS.md`); bumper pads and higher plinth infill recommended |
| R7 | Mesh distances are sampled, not continuous | — | undetected near-miss | 900 poses at 2°, 22 tolerance cases; rigid rotation about a fixed axis makes clearances periodic |
| R8 | Pinch point at the bevel mesh | low | finger pinch | mesh behind the ring inside the tower under the hood; residual risk documented |
| R9 | The hood shifts under a hard push on the knob, or its key creeps loose | medium | the crank wanders; more backlash | the stand carries the key's moment (tail in a channel, back on a land); complete rigid-body statics: at rest from μ 0.02, 7.1–8.6 N on the knob in the weakest direction at μ 0.4–0.2 (18× the cranking force; the axial force's couple about the crank arm included); the clamp is proportional to the push; without preload the bearings move ≤ 0.32 mm (0.64 with the CAD offsets open), and the rotor rides the bearer; push the key home again after a week and a month; the rig checks the push, the head height, the pull and the hood under 0.5 kg rearwards and up |
| R10 | The rim leaves the rollers' flank lines unevenly (printed V profiles) | medium | ticking, uneven drag | matched V profiles, 0.35 mm tip relief in the groove; coupon of the rim and roller fit |
| R12 | Printed hex bores of the pinion and sleeve looser than 0.05 mm per flat | medium | the pinion rocks on the shaft; more tilt | the hex coupon picks the tightest hand fit; the model includes 0.05 + 0.05 mm |
| R11 | Knife edges on the stand and hood where two cut volumes meet | low | ragged edges | listed in `VALIDATION_RESULTS.md` (printability) and mapped against the bearing faces: none bears (the pads stand 0.3 mm off at the jaw's top and over their first layers; the key bears on a land, not on the ramp's edge) |

## 6. Acceptance criteria (measurable)

| Criterion | Target | Achieved (digital) |
|---|---|---|
| Half-twist closure, 1 DOF | exact | yes |
| Orientation error vs reference | ≤ 5° | 1.49° max over 156 sampled sections, rms 0.74° (flat-slat facet limit 1.5° at the slat edges) |
| Gear mesh interference at nominal | 0 | 0 mm³ |
| Mesh at every crank tolerance extreme (clearances 0.05 mm larger) | 0 interference (root lands included), play > 0.05° each side, tip clearance ≥ 0.1 mm, rim ≥ 0.3 mm from the notch | `VALIDATION_RESULTS.md` |
| Rotor seated both ways | up to μ 0.5, one μ for rollers and teeth; every seat ≥ 0.05 N at zero friction | `VALIDATION_RESULTS.md`, "Rotor seating" |
| Transmission error | < 0.2° crank | `VALIDATION_RESULTS.md` |
| Non-mating clearance over the cycle | ≥ 1.0 mm (≥ 0.5 mm at tolerance poses) | `VALIDATION_RESULTS.md` |
| Envelope incl. crank sweep | ≤ 195 mm | `VALIDATION_RESULTS.md` |
| Every part within a 195 mm bed | yes | yes (largest footprint 172 × 172 mm) |
| Printable without supports | reach ≤ 3 mm, no drooping cantilever > 3 mm² | measured on every STL |
| No sliver on a functional part | < 1 mm² under 0.6 mm | measured on every STL |
| Every assembly step possible | no collision | 9 paths walked on the meshes, all clear |
| Physical fit and motion | observed | **pending owner (G2, G5)** |
