> **Archived review of v0.3.0** (stage 08, first independent review, 2026-11-28). It is kept
> unchanged except that a section of notes for the working session was removed. Paths
> under `/tmp/...` refer to the reviewer's working copy and no longer exist. How each
> finding was answered: `docs/FINAL_REPORT.md`, "Independent review (stage 08)".

# OUROBOROS v0.3.0: independent engineering review (stage 08)

- **Reviewed:** commit `a66a66c` (branch `claude/serene-lamport-nd7nyd` = `origin/main`), cloned to
  `/tmp/claude-0/-home-user-Mobius-print/43a4f97b-24ab-5e27-ad05-56280c1e8988/scratchpad/review2`.
  The original repository was not modified.
- **Reviewer's scripts:** `/tmp/claude-0/-home-user-Mobius-print/43a4f97b-24ab-5e27-ad05-56280c1e8988/scratchpad/review2/review_scripts/`
  (each `*.py` prints its own results; the long runs also left `*.log`/`*.json` files). Run them from that folder with `../.venv/bin/python <script>.py`.
- **Logs:** `/tmp/claude-0/-home-user-Mobius-print/43a4f97b-24ab-5e27-ad05-56280c1e8988/scratchpad/r2logs/`
- **Scope:** digital only. Nothing was printed. Statements marked *(opinion)* or *(analysis)* are
  judgement or model-based predictions, not tests.

## Verdict in one paragraph

**Do not keep the PRINT-READY PROVISIONAL label. Downgrade v0.3.0 to DIGITAL PROTOTYPE until C1, M1
and M2 are fixed in CAD and re-validated.** The build reproduces exactly: all 33 STLs are byte-identical
to the manifest, and all tests pass. The gear pair is correctly conjugate at its nominal pose. But the
evidence only covers that nominal pose. Exact OpenCascade checks at tolerance extremes the project did
not model, or modelled and then left out of the verdict, show three problems:

- **C1.** The crank shaft can slide 1.2 mm towards the sculpture through its sleeve. A light push on
  the knob jams the bevel teeth. The documents say the pinion is held to ±0.15 mm.
- **M1.** Gravity seats the ring 0.38 mm deeper into mesh than modelled, which is more than the 0.25 mm
  the backlash allows. The project's own tolerance sweep recorded this tooth interference and its
  verdict ignored it.
- **M2.** *(analysis)* For PLA-on-PLA friction μ above about 0.17–0.24, the rotor cannot turn in its
  shoes in one crank direction. It climbs out on the drive side.

The "measured, support-free" printability claim and the clearance numbers in the evidence table are
also overstated (M3, M4).

---

## 1. Reproduction log

Environment: 4-core Linux, uv 0.11.32. `uv sync` picked **CPython 3.11.18**. Times are wall-clock; some
steps ran concurrently with other jobs.

| # | Command (in the clone) | Result | Time |
|---|---|---|---|
| 1 | `git clone /home/user/Mobius_print …/review2` | OK, HEAD a66a66c | 0.4 s |
| 2 | `UV_SYSTEM_CERTS=1 uv sync --extra dev` | OK, 52 packages from cache. `uv lock --check`: lock consistent with `pyproject.toml` | 5.2 s |
| 3 | `.venv/bin/python -m ouroboros.cli build` | exit 0, "parts with problems: none" | 1 m 45 s (63 s internal) |
| 4 | SHA-256 of every STL vs `manifest.json` (release, rig, calibration) | **33 / 33 identical** (22 production + 2 rig + 9 coupons). The 11 "production parts also needed" hashes in `output/rig/manifest.json` also match. `git status` shows no STL changed. | – |
| 5 | STEP files | differ only in the `FILE_NAME` timestamp. The two assembly STEPs also re-order colour entities (`STYLED_ITEM`/`COLOUR_RGB`); geometry is unchanged. Assembly STEP has 33 instances, rig STEP 15 | – |
| 6 | `BOM.csv`, `docs/BOM.csv`, `plates.json` | identical to commit | – |
| 7 | `.venv/bin/python -m pytest -q` | **78 passed, 2 skipped** | 1 m 39 s |
| 8 | `.venv/bin/python -m pytest -q --runslow` | **80 passed** | 3 m 30 s |
| 9 | `.venv/bin/python -m ouroboros.cli validate --quick` | DIGITAL CHECKS PASS (21/21) | 6 m 10 s (368 s internal) |
| 10 | `.venv/bin/python -m ouroboros.cli validate` (full) | DIGITAL CHECKS PASS (21/21). **`docs/VALIDATION_RESULTS.md` is identical to the committed file except the run-time line, and `output/reports/validation.json` has 0 numeric differences outside timing fields.** The committed evidence is what the code produces | 8 m 07 s (484 s internal) |
| 11 | `xvfb-run -a -s "-screen 0 1920x1200x24" .venv/bin/python -m ouroboros.cli render --no-video` | exit 0. **All 13 stills, the contact sheet and the phase strip are byte-identical to the committed PNGs** (the renderer is deterministic). MP4/GIF not re-rendered | 1 m 18 s |
| 12 | `.venv/bin/python scripts/make_figures.py` (`make figures`) | 6 of 7 figures identical. `docs/images/fig_tower_section.png` **differs**, identically on two runs, so the committed figure is stale (m6) | 37 s |
| 13 | `.venv/bin/python scripts/package.py` (`make package`) | wrote the 27.5 MB release zip | 1.8 s |

**Lock-file honesty.** `uv.lock` is consistent with `pyproject.toml` and resolves both Python 3.11 and
3.12. `requirements.lock.txt` lists only the 3.12 resolution (numpy 2.5.5, scipy 1.18.1, contourpy
1.4.0). A clean `uv sync` on this machine installed numpy 2.4.6, scipy 1.17.1 and contourpy 1.3.3,
because no `.python-version` pins 3.12. D1 says "on Python 3.12". The STLs were nevertheless identical
(m1).

Not run as one command: `make all`. Every step it contains was run individually above.

---

## 2. Findings table

| ID | Sev. | Statement | Evidence | Suggested fix |
|---|---|---|---|---|
| **C1** | CRITICAL | The crank shaft is not held axially towards the sculpture. The hex bar slides through the sleeve's hex bore until the arm meets the sleeve after **1.20 mm**. The bevel teeth jam from about **0.9–1.0 mm** of inward travel. MECHANISM.md:40-41 claims the pinion is held "by the sleeve flange against the tower (±0.15 mm)", which is false. | `config.py:159` `arm_gap 1.2`; `drive.py:34`. Exact OCC (`crank_float.py`, `crank_float2.py`), ring nominal, crank phase 5.9°: free play 0.93° → 0.12° at −0.8 mm. Interference 0.031 mm³ at −1.0, 0.163 at −1.2 (arm touches sleeve), 0.314 at −1.35 (pinion face 0.05 mm from the tray cheek). With the ring at −0.2 mm: 1.39 mm³ | Lock the sleeve to the shaft axially (cross pin through the sleeve as well, or a shoulder on the bar ≤0.15 mm from the sleeve end). Add crank axial float to the tolerance cases. |
| **M1** | MAJOR | The bevel mesh depth is not controlled within the backlash. The V shoes allow ±0.38 mm of ring travel along its axis, and gravity (0.707 W axial) pushes the ring towards the pinion. Backlash closes at about −0.25 mm. Teeth interfere at the gravity-seated pose. The project's tolerance sweep recorded these mesh hits and the verdict ignores them. | Exact OCC (`gear_check.py`, `mesh_stack.py`): play 0.93° (0) → 0.57° (−0.10) → 0.20° (−0.20). Interference 0.07–0.11 mm³ at −0.30 and **0.49–0.60 mm³ at −0.379 mm** (three phases). Ring −0.379 with the journal moved 0.2 mm towards the ring: **4.44 mm³**. `output/reports/validation.json` → `tolerance_cases.*.mating_hits` contains `['RNG-01','PNN-01','mesh']` for 5 of 7 cases. `cli.py:204-207` checks only `collisions`. FINAL_REPORT.md:94 says "0 collisions; minimum 1.24 mm" | Make the gravity-seated rotor the nominal mesh pose. Size the backlash for the full stack (ring axial, journal 0.2 mm, hood and pin play, crank float), or reduce the shoe axial play. Put mesh mating hits into the verdict. |
| **M2** | MAJOR *(analysis)* | In one crank direction the rotor cannot stay seated for friction μ above **0.17–0.24**. The project itself assumes μ 0.2–0.45. The drive force at 3 o'clock lifts the ring, and the three shoes, all in the lower half, can only push. R5 rates this risk "low". | `rotor_statics.py`, `rotor_statics_psi.py`: linear-programming (LP) feasibility check of six-axis equilibrium with unilateral V-flank contacts and Coulomb friction. Rotor 205.7 g, centre of mass (−1.9, 0.5, −13.4) mm. Critical μ is 0.172–0.236 for counter-clockwise (CCW) rotor drive (crank turned −φ) and about 0.89–0.91 for CW. `lift_contact.py`: after a 3° tilt about the left shoe the drive side has risen 5.9 mm with nothing in the stand or hood within 2.2 mm. Bare ring (commissioning stage 3): no seated CCW rotation at any μ (`rotor_statics_ring_only.py`) | Add a hold-down at the drive side (an upper shoe or lip), or move the mesh so the tooth force pushes the ring into the shoes. Prove it with this LP for μ up to 0.5. Make dry PTFE a requirement, not an option, if relied on. |
| **M3** | MAJOR | Clearances are not computed for whole part pairs (ring↔stand, pinion↔ring, sleeve↔stand/hood); only penetration is checked. Prompt 05 forbids excluding gear pairs indiscriminately. Real near-misses are missing from the reported minima. | `analysis.py:24-37`, `fastcheck.py:96-99`. Exact OCC (`collision_check.py`, `ring_stand_where2.py`): the V-rim tip passes the crank tower at **1.200 mm** at every pose (rotor polar 0°), against a reported global minimum of 1.400. In the project's own `rotor_side` case it is **0.850 mm**, against a reported 1.242 | Classify by contact surfaces (rim flanks vs grooves, tooth flanks) and measure everything else. Report the mesh state per tolerance case. |
| **M4** | MAJOR | The printability metric cannot see steep continuous overhangs, so "no supports anywhere, and no part needs them. This is measured" (PRINT_GUIDE.md:51) is not established. The pinion's tooth heels and the step bevels of band segments 01–03 and 09–12 are 55–79° overhangs reported as reach ≤ 0.87 mm. | `printability.py:32-34,67`: anything within layer + 0.08 mm counts as supported (54.5° at 0.2 mm layers), reach ≤ 1 mm is "OK" (~79°) and ≤ 3 mm passes (~86°); regions < 0.5 mm² are ignored. Facet audit (`printability_audit.py`, `band_overhang_where.py`): pinion radius jumps 9.76 → 13.44 mm within 4 layers (z 3.1–4.2), **157 mm²** of down-facing surface steeper than 64°. Bands 01/02/03/09/10/11/12 have 199/197/137/83/142/206/202 mm² at 55–75° | Add a facet-angle check (flag > 55–60°). Put a 45° skirt under the pinion teeth at the heel. Define the band bevels relative to the bed. Slice before release. |
| **M5** | MAJOR | The band's hairline joints are tighter than the play of the parts that locate them. The radial-plane joints give only **0.11 mm** at the inner edge; 0.3 mm holds only at the centreline. The 7×3 tenon in a 7.2×3.2 slot allows ±1.43°/±1.65°. **±0.36–0.41°** (a quarter of that play) already makes a segment overlap its neighbour. Segment position rests on the friction of one printed PLA wedge. | Exact OCC (`segment_play.py`): gaps between 05 and 04/06 are 0.127/0.109 mm (12↔01: 0.276). Overlap 15.0/7.9 mm³ at ±0.36° radial and 0.64/0.61 mm³ at ±0.41° about the slot axis. At full play the far points move 1.4 mm; band-to-hood/stand clearance is 1.6 mm, or 1.22 mm with the rotor gravity-seated | Use a constant linear joint gap of at least 0.3 mm, add a second locating feature per segment, and check segment-to-segment and segment-to-stand clearance under full fit play. |
| m1 | MINOR | The environment is not pinned to the documented interpreter (3.11 vs D1's 3.12). | §1 above | Add `.python-version` (3.12) or document both. |
| m2 | MINOR | ASSEMBLY §1.1–1.2 (ring teeth-down on the table) does not work as written. The tenon reaches 5.40 mm behind the land but the teeth only 4.37 mm, so the shoulder stays **1.03 mm** proud and the key window stays inside the slot. | `assembly_check.py` | Rest the ring on a spacer of 6 mm or more. |
| m3 | MINOR | Service step "Replace a segment: lift the rotor out" (ASSEMBLY.md:79) leaves out removing the cap pin, hood and crank first. | `assembly_check.py`: ring overlaps the pinion by 15.9 mm³ after 1 mm of the documented lift path with the crank in place | Add the steps. |
| m4 | MINOR | "Push its key out from the thick end" is backwards. The key is driven thin end first; its thin end protrudes 2.2 mm on the −θ side and is what you push. | `assembly.key_local`, `band.tusk_key` | Reword. |
| m5 | MINOR | `Fits.elephant_foot` (0.40 mm, "bed-side chamfer on precision faces") is applied only to the coupon plates. No production precision face has it: the tenon's first layer (7.0 in a 7.2 slot), the 3 mm segment shoulder, the crankshaft's hex flat (0.10 mm fit), the pinion and sleeve hex bores at the bed, and the ring slots and labels on the ring's bed face. | `config.py:30`, `coupons.py:27` (only use) | Chamfer the bed edges of these faces, and add deburring of the crankshaft and bores to ASSEMBLY §0. |
| m6 | MINOR | `docs/images/fig_tower_section.png` is stale. Regenerating it shows the hood's blunted lower tip, which the committed figure lacks. | §1 step 12; diff image at `…/scratchpad/r2img/fig_tower_diff.png` | Regenerate. |
| m7 | MINOR | Stale or wrong statements: "rear plug" plate (PRINT_GUIDE.md:62 lists 12 plates for 11); "60° flanks" (the rim is 5.0 × 2.2 mm, a 97° included angle with flanks 41° from the axis; ARCHITECTURE.md:119, MECHANISM.md:48); "ring by the V shoes (±0.25 mm)" (axially ±0.38); "two carry the weight, the bottom one guides" (statically the bottom shoe takes about two thirds, *analysis, force balance only*); RIG.md:32 "key 3 high" (modelled 2.8); VALIDATION.md "plug in slot"; FINAL_REPORT.md:4 "independently reviewed" written before any review existed | grep / code | Correct the text. Change the header after this review. |
| m8 | MINOR | The animation sampling hides how the band really moves. 120 frames per rotor turn gives 3°/frame (half the 6° slat pitch). The GIF at 12 fps gives 6°/frame, exactly one slat pitch, so the seams look frozen and the band reads as vanes pivoting in place, which D8 rules out. The frames themselves are honest CAD transforms; colour boundaries do travel. | ffprobe: 120 frames at 24 fps; GIF 60 frames at 80–90 ms | Use a frame count that does not divide evenly into 60 slats (e.g. 125 or 144). |
| m9 | MINOR | Thin features missing from the analytic list: a **0.07–0.32 mm** sliver on the crank tower at world (63.6, 29.4, 61.0), where the rim keep-out face meets the pinion cavity, next to the 1.2 mm ring gap. The pinion's cross-pin hole is only 0.4 mm above the bed. | `thickness_audit.py`, `thin_where.py` (ray-cast wall thickness on the STLs) | Fillet or offset the cut; move the hole. |

---

## 3. Details: CRITICAL and MAJOR

### C1: crank end-float drives the pinion into the ring
**Geometry** (`drive.stations`): pinion collar end x = 63.814, sleeve flange 63.964–65.364, tower inner
face 65.514, sleeve outer end 79.764, arm 80.964 (mm along the crank axis from the bevel apex).

- **Outward travel** (pinion away from the apex) stops after 0.15 + 0.15 mm: collar against sleeve
  flange, flange against tower.
- **Inward travel** is stopped only by the arm meeting the sleeve end, 1.20 mm away. Then the sleeve's
  conical flange meets the tower's outer face. The pinion's front face reaches the tray cheek
  (1.40 mm gap) at about the same point.
- Nothing fixes the sleeve to the shaft: both use the 0.10 mm "snug" hex fit.
- This is a real relative motion hidden inside one "rigid" group: `assembly.py` puts crankshaft,
  pinion, sleeve, knob and cross pin in the `crank` group, and `classify` never checks pairs within a
  group.

**Reproduce:** `review_scripts/crank_float.py` and `crank_float2.py`. They shift crank, pinion and
cross pin along world X with the sleeve fixed, at crank phase 5.9°, ring nominal.

| inward shift (mm) | free play (deg, + / −) | gear interference (mm³) | other contact |
|---|---|---|---|
| 0 | 0.443 / 0.486 | 0 | pinion–cheek 1.40 mm |
| −0.6 | – | 0 | pinion–cheek 0.80 mm |
| −0.8 | 0.080 / 0.037 | 0 | – |
| −1.0 | – | 0.031 (2 tooth contacts) | – |
| −1.2 | – | 0.163 (3 contacts, at rotor r 56.0, z −48.0 = tooth zone) | arm touches sleeve |
| −1.35 | – | 0.314 | pinion–cheek 0.05 mm |

**Why it matters.** Pushing the small knob towards the sculpture while cranking is natural. The only
force holding the pinion out is its own axial tooth thrust, about 0.07 × tangential tooth force, i.e.
0.1–0.2 N. The project never moves the crank axially in any check (`assembly.build` uses one fixed
crank pose).

The troubleshooting row "Clicks at the gear … check the sleeve flange sits against the tower" rests on
the same false premise.

### M1: bevel mesh depth vs. the running-clearance stack
**V-rim and shoe clearance.** The rim is 5.0 × 2.2 mm (flank normal 0.751 radial / 0.661 axial) in a
groove offset by 0.25 mm. Axial freedom is therefore 0.25 / 0.661 = **0.378 mm** each way. If all
three rear flanks touch, the rotor has moved purely along −z (towards the apex).

**Gravity.** The weight is (0, −0.707, −0.707) W in the rotor frame. Equilibrium on the three rear
flanks gives reactions of about 0.18 / 0.71 / 0.18 W (left / bottom / right) *(analysis, hand
calculation, force balance only)*. Gravity therefore biases the ring towards the pinion.

**Exact OCC** (`review_scripts/gear_check.py`, `gear_check.json`; reviewer's phases):

| ring shift along its axis (mm) | interference at crank 1.3° / 10.1° / 17.3° (mm³) | free play at 5.9° (deg) |
|---|---|---|
| +0.379 | 0 / 0 / 0 | – |
| +0.20 | 0 / 0 / 0 | 0.79 + 0.82 |
| 0 | 0 / 0 / 0 | 0.44 + 0.49 |
| −0.10 | 0 / 0 / 0 | 0.26 + 0.31 |
| −0.20 | 0 / 0 / 0 | 0.07 + 0.12 |
| −0.25 | 0.0002 / 0.0001 / 0.0015 (contact) | – |
| −0.30 | 0.073 / 0.107 / 0.067 | – |
| **−0.379** | **0.534 / 0.602 / 0.489** | – |

**Journal clearance can rescue or worsen it** (`mesh_stack.py`). With the ring at −0.379 mm:

- journal moved 0.20 mm down the ramp (resting on the hood): 0 mm³
- journal moved 0.41 mm down the ramp (hood pushed back against its pin): 0 mm³
- journal moved 0.20 mm towards the ring: **4.44 mm³**

So the mesh runs only while the journal sits at the rear of its 0.2 mm clearance. The handle force
rotates with the crank, so for part of every turn it can push the journal towards the ring.

**How the project missed it.**

- `cli.verdict` (lines 204-207) checks only `collisions` and `global_min` for tolerance cases.
- `tests/test_checks.py:56` likewise asserts only `collisions == []`.
- The `mating_hits` stored in `validation.json` show pinion↔ring penetration in `lag_plus_backlash`,
  `lag_minus_backlash`, `rotor_axial_minus`, `rotor_radial_down` and `rotor_radial_up`. They also show
  ring↔stand penetration in four cases. The quick validation in the clone reproduces this.
- None of it appears in VALIDATION_RESULTS.md.
- MECHANISM.md:41-42 presents the −0.35 mm axial case as checked.

*(The radial up/down and lag hits are partly artefacts, because the rotor angle is held fixed while it
is translated. The axial case is not: depth cannot be absorbed by rotation.)*

### M2: rotor climbs out of its shoes in one crank direction *(analysis)*
**Model** (`review_scripts/rotor_statics.py`):

- Each shoe is modelled as 2 flanks × 3 points (arc ends ±7° and centre), at r 62.1 mm, z = rim_z ∓ 1.25.
- Normals are inward-forward (rear flank) and inward-rearward (front flank). Normal force ≥ 0, friction
  μN opposing rim sliding.
- Gear force ≥ 0 acts at the mean pitch point (57, 0, −48.8) of the rotor frame, along the
  straight-bevel tooth normal: 0.940 e_t − 0.067 e_r + 0.336 e_z.
- Gravity acts at the project's own rotor centre of mass.
- The LP asks whether any non-negative contact forces satisfy the six equilibrium equations.

**Result:**

| μ | CCW rotor (crank −φ, i.e. clockwise seen from the knob end) | CW rotor |
|---|---|---|
| 0.10 | seated, gear 0.25 N | seated, 0.47 N |
| 0.20 | seated, gear 0.45 N | seated, 1.05 N |
| 0.25 | **impossible** | seated, 1.40 N |
| 0.30 | **impossible** | seated, 1.80 N |
| 0.45 | **impossible** | seated, 3.36 N |

The critical μ over a rotor turn is **0.172–0.236** CCW and 0.89–0.91 CW (`rotor_statics_psi.py`).

**Bare ring (commissioning stage 3, "drive alone … crank drives it both ways").** Results from
`rotor_statics_ring_only.py` and `rotor_static_seat.py`:

- The ring is 52.1 g, centre of mass on its axis 1 mm behind the rim plane. Seen from above, that is
  29–44 mm behind all three shoes.
- Seated CCW driving is infeasible at **every** μ.
- Even at rest, the bare ring needs friction above 0.2 (feasible at 0.4) or the pinion's tooth contact
  to keep from tipping backwards. It will lean on the pinion.

So stage 3 will fail in the CCW direction whatever the friction. That makes it a cheap and decisive
detector, but the plan's pass criterion cannot be met. The full rotor is statically seated for
μ ≥ 0.2 thanks to the forward mass of the band.

**After lifting** (`lift_contact.py`): tilting about the left shoe by 0.5 / 1 / 2 / 3° raises the mesh
point 0.98 / 1.95 / 3.91 / 5.86 mm. The nearest stand or hood surface is still 1.50 / 1.60 / 1.78 /
2.23 mm away. Meanwhile the rim rises out of the right and bottom grooves (2.2 mm deep) at about 2–3°.

Expect climbing, chatter, or a rotor that tips out of its seat, in that direction. This is a
quasi-static rigid-body prediction, not a test; static friction and printed surfaces will move the
threshold.

**Effect on the staged plan.** The sector rig cannot reveal this: its free end is hand-held (RIG.md).
Commissioning stage 3 (drive only) can.

### M3: whole-pair exclusions hide real minima
`analysis.classify` puts every ring↔stand pair in "bearing" and every pinion↔ring pair in "mesh". In
`fastcheck.check` any classified pair is tested for penetration only (`fastcheck.py:96-99`). Exact
`BRepExtrema` distances at the reviewer's poses (crank 37°, 444.4°, 1111.1°, 1789.9°, plus the
project's worst poses 1558° and 1608°), with the three shoe regions cut out of the stand
(`collision_check.py`):

| case | ring ↔ stand (no shoes) | band ↔ stand/hood | ring ↔ hood |
|---|---|---|---|
| nominal (all 6 poses) | **1.200** at world (63.2, 29.5, 66.4): V-rim tip vs crank tower | 1.600 | 1.600 |
| rotor −0.379 mm axial (gravity seat) | 1.200 | **1.221** (BND-11, -12, -04) | 1.600 |
| rotor +0.35 mm towards the tower (project's `rotor_side`) | **0.850** | 1.600 | 1.252 |
| rotor −0.35 mm (not a project case) | 1.548 | 1.600 | 1.944 |
| rotor lifted 0.33 mm in-plane | 1.164 | 1.600 | 1.540 |

The project reports 1.400 nominal (crankshaft/pinion to stand) and 1.242 worst. The true worst found
here is 0.85 mm. That is still above the 0.5 mm tolerance-case criterion, and the nominal 1.2 mm meets
the 1.0 mm criterion. The issue is that the published minima are wrong, and that the method cannot see
ring↔stand or pinion↔ring near-misses at all.

### M4: the support-free claim
Method limits in `printability.py`:

1. New material within `layer + 0.08` mm of the layer below is treated as supported, so overhangs up to
   54.5° from vertical are invisible at 0.2 mm layers.
2. A continuous overhang at angle θ has per-layer reach of layer × tan θ. It is rated "OK" (≤ 1 mm) up
   to about 79° and passes (≤ 3 mm) up to about 86°.
3. Unsupported regions smaller than 0.5 mm² per layer are dropped.
4. Thin walls are not checked.

The method catches islands, bridges and flat ledges, which is what it was built for. It does not catch
the overhangs a slicer preview would flag.

**Concrete misses** (reviewer's facet audit on the exported STLs, print pose; `printability_audit.log`):

- **pinion** (printed collar down). Slices give radius 9.76 mm up to z 3.12, then 10.34 / 10.87 /
  11.72 / 12.52 / 13.26 / 13.44 mm in the next layers. All 16 tooth heels hang about 3.1 mm off the
  collar at about 79° (157 mm² of down-facing surface steeper than 64°). The project reports reach
  0.87 mm. This is the precision weak-link part.
- **band segments.** The "45°" step bevels (`band._step_support`) are 45° to each slat's own tangent, but
  the print Z axis is the tangent of the first face. Slats 2–5 are therefore tilted by up to 24°.
  - Area at 55–75° per segment: 01 199, 02 197, 03 137, 04–08 13–16, 09 83, 10 142, 11 206, 12 202 mm².
  - In band_01 it sits in three blocks of about 66 mm² at print z 8–20 mm.
  - The project reports reach 0.00–0.65 mm for these parts.
  - The D24 aim ("the band … should not carry drooped ledges") is probably not met on six of twelve
    segments.

The small near-horizontal areas in the stand (130.6 mm², z = 0.4: bumper locator rings), the ring
(engraved labels) and the hood (cap-pin hole arch) are harmless short bridges.

### M5: joints and segment location
**Where the gap closes.** Each segment is bounded by radial half-planes shortened by
0.15 mm / 52 mm of angle, so the linear gap scales with radius: 0.11 mm at r ≈ 18–20 (the inner edge
where the band lies radially), 0.3 mm at r 52, 0.5 mm at r 86.

**What locates a segment.** The tenon (3 mm thick, through an 8 mm ring, 0.10 mm per side) and a
15 × 3 mm shoulder clamped by the tusk key. In the nominal model the key is at zero preload ("just
fills").

**Play allowed by the fit:** 1.43° rocking about the radial axis (0.2 mm over 8 mm) and 1.65° about the
slot axis (7 × 3 rectangle in 7.2 × 3.2).

| rotation of segment 05 | max point displacement | gap to 04 / 06 | overlap with 04 / 06 |
|---|---|---|---|
| ±0.36° radial axis | 0.35 mm | 0 | 15.0 / 7.9 mm³ |
| ±0.41° slot axis | 0.35 mm | 0 | 0.64 / 0.61 mm³ |
| ±1.43° / ±1.65° (full play) | 1.4 mm | 0 | 23–266 mm³ |

The rotor is one "rigid" group, so none of this is checked; the tolerance cases move the whole rotor.

*(opinion)* Expect uneven joints and segments bearing on each other at the inner edge, a fiddly twelfth
segment, and key preload relaxing over weeks (PLA creep). The owner judges the piece mainly by its
appearance.

---

## 4. Checked and found sound

- **Reproduction.** Build, tests and quick validation pass from a clean clone. STLs are deterministic
  and match the manifests. Renders are deterministic and match the committed stills.
- **Parts and BOM.** The manifest, `assembly.build()` and BOM agree: 33 parts, 22 unique.
- **Exports.** Every STL is watertight, one body and manifold. Maximum volume error 0.12 %, bbox error
  0.19 mm. Colours in the renders equal the print plan (a test enforces this).
- **Drive path in the solids.** Crank → hex → pinion (hex plus cross pin) → ring teeth → track ring →
  12 tenons through real slots, locked by real tusk keys → 12 segments. No joint is driven only by
  assumption. The mobility count (1 DOF) is correct.
- **Half twist closes.** α(θ + 2π) = α + π; segment 12 → 01 has a 0.276 mm gap and no overlap
  (`misc_checks.py`).
- **Bevel geometry** (my own check, `gear_check.py`, phases 1.3°, 5.9°, 10.1°, 13.7°, 17.3°, 21.1°,
  1000.7°, −333.3°):
  - Interference is 0 at every nominal phase; free play is 0.443 + 0.486° (design 0.955°).
  - The zero result is not vacuous: rotor lag ±0.06/±0.08° gives 0, but ±0.11° gives 0.040–0.055 mm³,
    ±0.13° gives 0.15–0.21 mm³ and ±0.20° gives 0.81–1.24 mm³.
  - Ratio and sense match `kinematics.py`: after a 7° crank step the modelled ψ = −φ/5 gives 0 mm³; the
    wrong sense gives 49.8 mm³; wrong ratios 1:4 and 1:6 give 3.97 and 1.49 mm³.
  - Pitch cones 78.690°/11.310°, common apex at 61.188 mm, base cones sin γ_b = sin γ cos α, and the
    spherical-involute formulas in `gears.py` are correct.
  - Pinion axial ±0.15 mm alone is harmless (play 0.79° / 1.05°).
- **Assembly paths** re-walked with exact booleans (`paths_exact.py`):
  - crank 12 mm up the ramp, then 80 mm straight back: clear
  - hood 40 mm straight back: clear
  - cap pin 58 mm straight up: clear
  - negative control (hood pulled back 2 mm with the pin in): blocked, 173.7 mm³
  - The rotor-lowering path without the crank is accepted on the project's own mesh walk; I did not
    redo it with exact booleans.
- **Desk plane.** Lowest moving points over the cycle are 18.4 mm (rotor, ring teeth) and 29.4 mm
  (crank). Envelope 191.2 × 172.0 × 166.8 mm. Every part fits a 195 mm bed.
- **Stability numbers.** Centre-of-mass margin 77.8 mm, 1.57 N tip force at the top and 11.6 N down on
  the knob are arithmetically correct for the stated mass model.
- **Layer direction vs load** is sensible: pinion axis vertical, hex bar and pins flat, tenon and keys
  in plane, ring flat.
- **Bed stability during printing.** First layers are 707–1248 mm² for segments. The centre of mass
  stays inside the first-layer hull, by 1.7 mm for band_12; keep its brim.
- **Status labelling.** No physical result is claimed anywhere. STATUS, COMMISSIONING and
  PHYSICAL_TEST_LOG are honest about that.
- **Scope.** No app or web scope creep. All deliverables of prompts 00–08 exist (3MF and print time are
  deliberately absent and justified).

## 5. Not checked or not checkable

- No slicer, so actual toolpaths, bridging, sag and print time were not seen.
- No physical material data: friction, creep, PLA+ strength. The M2 threshold and all torques depend
  on μ.
- Dynamic behaviour after lift-off in M2: chatter, tipping, wear.
- Continuous (between-sample) collision; I sampled 6 nominal poses plus 4 offset cases exactly.
- The full rotor-lowering path with my own booleans (I used the project's walk for that one; my service
  variant with the crank installed is blocked, m3).
- Hood fit between printed 45° faces (0.15 mm against roughly 0.1–0.15 mm layer-step roughness): a
  physical question.
- Stage 08 asks for re-runs after edits. As a read-only reviewer I made no edits, so there is nothing
  to re-run.

## 6. Physical-risk judgement *(opinion)*

The first print is most likely to fail in this order:

1. **The gear mesh.** The crank is pushed in (C1) or the ring sits gravity-deep (M1), so the mesh is
   tight or notchy. Both show up on the sector rig in the first minutes; the fixes are cheap in CAD.
2. **The rotor climbing in one direction** (M2). The rig does not show it. Stage 3 (drive only) does,
   and as written that stage cannot pass in the CCW direction.
3. **Hood and journal rattle.** The hood can back out about 0.3 mm on its pin clearances, which also
   changes mesh depth.
4. **Uneven band joints** and segments touching at the inner edge (M5).
5. **Drooped pinion heels and band step undersides** (M4). Cosmetic on the band, a tooth-edge defect on
   the pinion.

Lower on the list:

- **The cap pin.** 2 mm proud of a slip fit: hard to pull, and it falls out if the piece is tilted.
- **Tipping.** 1.57 N at the top tips it, and at 343 g a horizontal handle force of 1–2 N exceeds desk
  friction (about 0.3 × 3.4 N), so the piece will skid. The silicone pads should be standard, not
  optional.
- **The cross pin** (slip fit, flush) can walk out into the 15 mm tray.
- **Creep** of the key preload and segment sag over weeks.
- **Pinion strength** (about 32 N at the knob by their estimate) is not the first worry.

The staged plan (coupons → sector rig → drive only → full) is the right shape and would catch C1 and M1
on the rig and M2 at stage 3. However:

- M2 and M5 are design faults, not fit tuning; `Fits` cannot fix them.
- The rig's hand-held free end masks M2.

Fix C1, M1 and M2 in CAD first, then print coupons and the rig.

## 7. Verdict on the release label

**PRINT-READY PROVISIONAL is not justified. Downgrade to DIGITAL PROTOTYPE, or block the full-set
print.** Coupons and the sector rig may still be printed as learning pieces. Reasons:

- C1 is a false claim with a jamming consequence.
- M1 means the mesh as documented does not survive the project's own tolerance case.
- M2 predicts failure in one crank direction under the project's own friction assumptions.
- M3 and M4 mean two headline evidence rows (clearances, support-free) overstate what was measured.
- FINAL_REPORT.md:4 says "independently reviewed" when no review existed.

**What would change the verdict back to PRINT-READY PROVISIONAL:**

1. Crank axially fixed relative to the sleeve, and an exact mesh check over the full crank float.
2. Mesh centred for the gravity-seated rotor, or shoe axial play reduced, with positive backlash over
   the whole clearance stack. Tolerance verdict includes mesh and bearing penetrations.
3. A seating analysis (or a drive-only test) showing the rotor stays seated in both directions up to
   μ 0.5. A hold-down shoe would do it.
4. Clearances computed per contact surface rather than per pair.
5. A facet-angle check and a fixed pinion heel.
6. Joint gaps of at least 0.3 mm everywhere, plus a segment-play check.
7. Minor documentation fixes m1–m9.
