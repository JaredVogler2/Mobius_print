# OUROBOROS v0.4.1: independent engineering review (stage 08, third pass)

- **Reviewed:** commit `0c43410` ("v0.4.1: evidence for the closed review margins"), branch
  `claude/serene-lamport-nd7nyd`, cloned to
  `/tmp/claude-0/-home-user-Mobius-print/43a4f97b-24ab-5e27-ad05-56280c1e8988/scratchpad/review4/clone`
  (detached HEAD, push URL disabled). The original repository was not modified. While this review
  ran, the branch moved to `5a7510c`, a one-line edit to `docs/MECHANISM.md` (segment touch yaw
  0.66°). It was not reviewed and does not affect any finding below.
- **Scripts and logs:** `/tmp/claude-0/-home-user-Mobius-print/43a4f97b-24ab-5e27-ad05-56280c1e8988/scratchpad/review4/`
  (scripts) and `.../review4/logs/` (outputs). Every Python run went through
  `.../review4/rr.py`. It removes `/home/user/Mobius_print/src` from `sys.path`, puts the clone's `src`
  first and asserts `ouroboros.__path__ == [<clone>/src/ouroboros]` (printed at the top of every log).
  Spawned workers inherit that `sys.path` through multiprocessing's preparation data.
- **Scope:** digital only. Nothing has been printed. *(analysis)* marks model-based conclusions and
  *(opinion)* marks judgement. Nothing here is a physical measurement. `docs/FINAL_REPORT.md`,
  `docs/STATUS.md` and the README status section were not used to form the verdict.

## Verdict in one paragraph

**Keep DIGITAL PROTOTYPE at `0c43410`. PRINT-READY PROVISIONAL is not yet justified, but it is now
close.**

What v0.4.1 gets right:
- The process finding of the second review (N1) is fully closed. The build is deterministic, the
  fast suite passes, and the committed v0.4.1 evidence is complete, regenerated and consistent with
  the code.
- My independent mesh check at the project's own 18 crank extremes reproduces its numbers within
  0.04° of free play and 0.005 mm of tip clearance.
- At the drawn clearances the drive has comfortable margins: total play ≥ 0.42°, tip clearance
  ≥ 0.18 mm, rim-to-notch ≥ 0.43 mm. These hold even after I add the freedoms the model omits.

What blocks the label is **three places where a gated claim rests on a freedom the model leaves
out** *(analysis)*:

1. **T1, MAJOR.** The cap pin can tilt in its 11.5 mm blind hole, and every printed pin carries a
   0.25 mm print flat. The 18 single-direction extremes also miss combined tilt and yaw. Under the
   project's own acceptance standard (every clearance 0.05 mm larger), either pin effect leaves
   only 0.03–0.11° of total play at the yaw extremes. That is at or below the 0.05° per side gate.
   With the flat, the notch gap at `crank_down` falls to 0.20 mm, under the 0.3 mm gate.
2. **T2, MAJOR.** The rotor rest model holds the rollers at their drawn position. In their own
   assumed fits the ring sits 0.39 mm lower. The "never touched" bottom catcher is then 0.108 mm
   away, below the project's 0.15 mm guard minimum. If a roller pin's print flat faces the load,
   the rim touches the catcher.
3. **T3, MAJOR.** The tusk key pulls 5.1 mm away from the new V rib, and the foot stands 0.15 mm off
   the ring. Clamping therefore tips every segment by about 1.3° about its rib until the foot edge
   lands. The yaw-only segment gate does not see this. A 0.05 mm seat error changes the tip by
   ±0.43°, and neighbouring joints touch at 0.39–0.68° of differential tilt. The promised even
   0.5 mm seams are unlikely. That matters for an owner who judges the piece by its likeness to the
   reference picture.

The seating gate passes on the project's model (critical μ 0.547). With tooth friction along the
tooth profile, the project's own LP gives 0.495 (T4, MINOR): the target is met with no margin.

---

## 1. Reproduction log

Machine: 4 cores, idle at the start (load 0.3), Python 3.12.3 from `/home/user/Mobius_print/.venv`.

| # | Command (in the clone, via `rr.py`) | Result | Wall time |
|---|---|---|---|
| 1 | `git clone /home/user/Mobius_print review4/clone && git checkout 0c43410` | detached HEAD `0c43410`; `git remote set-url --push origin DISABLED_NO_PUSH` | – |
| 2 | `rr.py -m ouroboros.cli build` | exit 0, "parts with problems: none" (`logs/build.log`) | 1 m 40 s |
| 3 | `hash_compare.py` (SHA-256 of rebuilt files vs the committed files and manifests) | **46 / 46 STL files byte-identical. 48 / 48 manifest STL hashes identical:** 24 release, 15 rig (2 rig-only + 13 production), 9 coupons. Per-part STEP files differ only in the `FILE_NAME` timestamp line, so the manifests differ only in `step_sha256`. `BOM.csv`, `plates.json` and `plates.png` are unchanged. The two assembly STEPs also differ in the *order* of their colour-style records (167 and 70 lines); no geometry line differs (`logs/hash_compare.log`) | – |
| 4 | `rr.py -m pytest -q` | **98 collected: 92 passed, 6 skipped (slow), 0 failed** (`logs/pytest_fast.log`) | 4 m 58 s |
| 5 | full `validate`, `render`, `pytest --runslow` | not run (excluded by the brief) | – |

**State of the committed evidence:**
- `output/reports/validation.json` reads `"version": "0.4.1"`, `"quick": false`, 4,203 s, and
  35 / 35 verdict checks true.
- `docs/VALIDATION_RESULTS.md` says "for version 0.4.1" and matches the JSON.
- The renders (both loops, contact sheet, stills) date from `0c43410`; the figures in `docs/images/`
  from `47b82e8`.
- The only source change after `47b82e8` is one results-text string in `cli.results_markdown`, which
  changes no number.
- Spot checks: `fig_drive_section.png` shows the v0.4.1 lip, bearer and V rim. `view_hero.png` shows
  the slatted blue-to-purple band on the dark plinth, in keeping with the owner's reference picture.
- The GIF and MP4 have 144 frames per repeat (2.5° of rotor, 0.42 slat pitch per frame).
- `pyproject.toml` is at 0.4.1.

---

## 2. Status of the prior findings

### 2a. The second review's six conditions (REVIEW_v0.4.0 §7)

| # | Condition | Status at `0c43410` | Reviewer's evidence |
|---|---|---|---|
| 1 | Full `validate`, `render` and figures regenerated and committed; numbers consistent with independent ones | **Met** | §1. `mesh_fcl.py` at the project's own extremes (§4.2) reproduces its play within 0.04° and its tip clearance within 0.005 mm. Nominal total play is 1.214–1.221° against the project's exact 1.200° |
| 2 | Seating LP passes μ 0.5 with tooth friction also μ and bearer friction not relied on (or the label is limited, with G5 as a hard gate) | **Met on the project's model only; no margin** (T4) | Project LP as committed: 0.547. The same LP with only the tooth-friction direction moved onto the tooth profile: **0.495**; the bearer is the seat that unloads (0.019 N at μ 0.485). Reviewer's own LP: 0.494 with the project's drag factor, 0.543 with my drag estimate, 0.528 with line contacts at the rollers |
| 3 | Notch ≥ 0.3 mm in the settled service pose, gated, ASSEMBLY §5 corrected | **Met within the model** (T1 caveat) | Asymmetric notch, gated, ASSEMBLY §5 rewritten. My FCL distance on the real stand: ≥ 0.409 mm at the 8 envelope extremes I ran, including the project's worst (`crank_up`: its sampler reports 0.353, so the sampler is conservative), ≥ 0.43 mm at drawn clearances even with pin tilt and flat. **0.20 mm** at the envelope with the cap pin's print flat |
| 4 | M5 closed: second locating feature against yaw, or the check gated | **Met for yaw; new tilt mode open** (T3) | The V-seat locates yaw (±0.25° for a 0.05 mm rib error), and the segment-play check is gated. The key clamp now tips each segment about 1.3° about the rib, which no gate checks |
| 5 | N4 closed: hex fits and float-then-tilt in `crank_cases`, mesh re-run, free play > 0.05° per side | **Met on the project's 18 cases; model still incomplete** (T1) | The five-body LP is reproduced exactly (`crank_extremes.py`). Combined tilt-and-yaw objectives in the same model lower the worst total play from the project's 0.34° to **0.173°**, still above 0.05° per side. The cap pin's tilt or its print flat lowers it to 0.034–0.11° under the project's envelope standard |
| 6 | MINOR: N5, N6, N8, N9, N10, m6, m8 | N5 met at drawn poses only (T5); N6, N9, N10, m6, m8 met; **N8 open** (T6) | below |

### 2b. N1–N10

| ID | Short statement (v0.4.0) | Status | Evidence |
|---|---|---|---|
| N1 | Evidence not regenerated | **Resolved** | §1 |
| N2 | Seating gate relied on inconsistent friction | **Resolved in form, marginal in substance** (T4) | one μ, bearer friction not relied on, coast flank included; 0.547 → 0.495 with profile friction |
| N3 | 0.17 mm notch margin in service | **Resolved within the model** | rear flank 1.40 mm; FCL ≥ 0.409 mm at the 8 envelope cases run, including the project's worst |
| N4 | Crank model omitted the hex fits, the hood's turn and float-then-tilt | **Largely resolved; residual gaps** (T1) | the five bodies and four float-then-tilt cases are in. Still omitted: cap-pin tilt, the 0.25 mm print flats, combined extremes. Roller clearances are still omitted from the rotor rest (T2) |
| N5 | "Fit" class covered whole parts | **Resolved at drawn extremes** (T5) | `analysis.housing_clearances`: 0.237 mm at drawn extremes. Re-run at the envelope extremes: **0.154 mm** (yaw_minus, tower) and 0.177 mm, below the 0.2 mm requirement (`housing_env.py`) |
| N6 | Roller pins held by friction only | **Resolved** | the pin axis rises 45° towards the open front hole (`geom_dump.py`), so the pin's weight seats it on the 0.8 mm blind floor. The roller's thrust goes to the bosses, not the pin. See T7 for removal |
| N7 | Segment play not gated; band↔band not swept | **Resolved for yaw** (T3) | gated (0.66° touch ≥ 0.50° required); joints measured in the yaw sweep cases |
| N8 | Bearer lip's contact face is about one layer tall in print | **Open** (T6) | the contact (cone distance 62.35–63.2) now spans only **0.167 mm** of print height (was 0.21) |
| N9 | Animation aliasing | **Resolved** | 144 frames per repeat in both GIF and MP4 |
| N10 | Version mismatch | **Resolved** | `pyproject.toml` 0.4.1 |

---

## 3. New findings

| ID | Sev. | Statement | Evidence | Script | Suggested fix |
|---|---|---|---|---|---|
| **T1** | **MAJOR** *(analysis)* | **The crank-extreme model is not complete, and under the project's own envelope standard the omissions use up the mesh and notch margins.** (a) The 18 cases extremise one motion at a time; combined tilt+yaw poses in the same polytope are worse. (b) The cap pin (Ø3 in Ø3.2) is engaged only 11.5 mm in a blind hole, while the hood stands 39.1 mm above the ramp. The pin can tilt about 1°, so the hood's roof can move about 0.9 mm horizontally; the model allows 0.2 mm (+0.05) there. (c) Every printed pin (`drive.pin`) has a 0.25 mm print flat that no fit includes, which is more than the cap pin's whole 0.1 mm clearance. At drawn clearances all of this is harmless | Project LP reproduced exactly. **Combined objectives, same model:** total play **0.173°** (tilt +0.61°, yaw −2.49°); the project's worst total is 0.34° (my FCL 0.275°). **With pin tilt (envelope):** yaw ±3.0°, sideways 1.64 mm (was 1.00); total play **0.034°** (yaw −2.87°), 0.094°, 0.111°. **With the pin flat (envelope):** total play 0.103°; `crank_down` pitch point 1.39 mm low; **rim to notch 0.201 mm** by FCL (the project's sampler gives 0.094). **Drawn clearances + tilt + flat:** play ≥ 0.418°, tip ≥ 0.179 mm, notch ≥ 0.430 mm. **Admissibility:** on the real meshes these extremes reach first contact at 93–99 % of the LP motion, the same as the project's own drawn extremes (93–96 %), so they are as reachable as its own | `crank_extremes.py`, `crank_extremes2.py`, `mesh_fcl.py` (logs `mesh_fcl_A`–`E`), `pose_admissible.py` | Hold the hood at both ends (second pin or drawbore) or give the cap pin a longer, tighter engagement. Drop the print flat from the cap and roller pins, or model it. Model the cap pin as a body (shift and tilt in both holes). Search combined directions (or the polytope's vertices) as well as the 18 single objectives. Re-run every clearance gate at the same envelope poses |
| **T2** | **MAJOR** *(analysis)* | **The bottom catcher, "a safety stop that never touches", has no margin once the rollers sit in their own fits.** `tolerance.rotor_rest` keeps the rollers at nominal (open since review 2, N4). Each roller moves away from the ring under load by 0.20 mm (bore) + 0.10 mm (pin in cheek), plus up to 0.25 mm if the pin's print flat faces the load. Both rollers sit ±40° from the bottom, so the ring drops 1/cos 40° times that | FCL, rim versus the stand's catcher. Drawn: 0.499 mm. **Rollers in drawn fits: ring drop 0.392 mm, catcher gap 0.108 mm** (guard minimum 0.15 mm). With the roller side play: 0.100 mm. **With the 0.25 mm pin flat facing the load: 0.000 (contact).** The notch stays 0.64–0.69 mm | `catcher_margin.py` (`logs/catcher_margin.log`) | Open the catcher (≥ 1.0 mm normal; it is only a stop). Put the roller fits and side play into the rest model and the sweep. Remove the flat from the roller pins |
| **T3** | **MAJOR** *(analysis)* | **The tusk-key clamp tips every band segment about its V rib, and the segment gate does not check that motion.** The key bears on the tenon window across the plate (e_t 0.25–3.25 mm from the joint). The rib sits at e_t 6.65–7.05 mm. The foot and shoulder stand `FOOT_LIFT` 0.15 mm off the ring from e_t 0.25 to 9.25. A seated V rib cannot carry a moment about its own axis much above (clamp) × ~0.5 mm, while the clamp acts 5.1 mm away. The segment therefore rocks until the foot's joint-side edge lands: about 1.3°. The band then moves 0.88 mm at its centreline and 1.65 mm at its front edge, mostly along the ring. The tilt follows the 0.15 mm foot gap, so 0.05 mm of rib, groove or foot error gives ±0.43°. Both the rib and the groove print with 45° stair-stepped flanks. The tenon's rear end also shifts 0.17 mm of its 0.25 mm slot clearance, so with a small offset the slot wall joins in (over-constraint) | Measured on the segment solid: clamp-to-rib arm 5.10 mm, foot edge 6.60 mm from the rib. FCL, segment tilted about its rib line with neighbours fixed: joints **touch at 0.39–0.68°** (clamp sense) and 0.46–0.79° (other). All segments at 1.30°: joints 0.27–0.36 mm (from 0.50). Alternate segments at 1.30° and 0°, or 1.30 ± 0.43°: **every other joint closes (0.000 mm)**. The project's gate looks only at yaw about the tenon (0.66° touch) | `segment_tilt.py` (`logs/segment_tilt.log`) | Put the clamp's line of action over the rib (ribs either side of the tenon on the tenon's tangential line), or seat the foot flat on the ring and let the rib only locate. Add tilt about the radial axis to `segment_play`, with the tilt spread a 0.05 mm seat error gives |
| T4 | MINOR *(analysis)* | **The seating margin is at the target, not above it.** `statics.gear_dir` adds tooth friction purely along the separating direction. On a straight bevel tooth the sliding is along the profile, so friction also has a tangential part (−μ sin α along the drive direction for the + sign). That raises the tooth load needed for the same drive | Project's own LP with only that direction changed: worst critical μ **0.495** (was 0.547); CoM +2.5 mm, clockwise, friction sign +. The bearer goes slack: 0.091 N at μ 0.445, 0.019 N at μ 0.485. Reviewer's independent LP (profile friction, rotor angle every 30°, CoM ±2.5 mm axial and ±1 mm in plane): 0.494 (project drag 0.246 μ), 0.543 (own drag 0.220 μ), 0.528 (two points per flank line). A forced bearer slip drag of either sign does not change it, because the drag vanishes with the bearer load. Lightest seat at zero friction: 0.132 N (project 0.135 N) | `seating_diag.py`, `seating_lp.py` | Use profile friction in `statics`. Restore margin with a smaller thrust radius or ball thrust, which dominates the drag (0.105 μ of 0.22), or a little more bearer preload. Otherwise state "seated to μ ≈ 0.49 (model)" and keep the whole-rotor seating check (COMMISSIONING step 6) as the gate |
| T5 | MINOR *(analysis, process)* | **Two clearance gates use different poses from the mesh and notch gates.** `cli.validate` runs `surface_clearances` and `housing_clearances` at `crank_cases(CFG)` (drawn, margin 0). The mesh and notch gates use the envelope extremes (−0.05). `VALIDATION_RESULTS.md` labels both tables with the same case names. D38's "every non-contact zone keeps ≥ 0.30 mm at every crank extreme" is true only at the drawn extremes | Project's own functions at the envelope poses. **Lip vs pinion: 0.145 mm** at `tilt_spigot_up`, from the inner edge of the lip's contact face (cone distance 62.33) to the start of the bearer cone (61.45); the bearer contact runs to within 0.15 mm of the bearer's end. **Housing: 0.154 mm** (yaw_minus), 0.177 mm (yaw_plus), against a 0.2 mm requirement | `lip_closest.py`, `housing_env.py` | Evaluate all clearance gates at one set of poses (the envelope), or state which set each table uses |
| T6 | MINOR *(analysis / opinion)* | **N8 is still open.** The lip's contact face (cone distance 62.35–63.2) lies on the 11.3° pitch cone, so in the face-down ring print it spans only 0.167 mm of height (one 0.16 mm layer) over 0.83 mm of radius. The bearer will rest on a terrace edge. The mesh depth is quantised by about ±0.08 mm (about ±0.28° of crank backlash), and the edge carries the whole bearer load | `geom_dump.py` (lip contact r 61.14–61.97, z −47.93 to −47.77) | Check the depth on the rig ring, or reshape the lip so its contact is steep in print |
| T7 | MINOR | **The roller-pin service step cannot be done as written.** ASSEMBLY says "draw the roller pin out to the front with small pliers", but the smooth Ø2.5 pin ends 0.2 mm *inside* the front cheek face (`stand.roller_pin_len`). The pins come out only by tipping the stand forward past 45°, which also means they fall out if the stand is tipped that way | `geom_dump.py`, `stand.py` | Say "tip the stand forward until the pin slides out", or give the pin a grip |
| T8 | MINOR | **Stale numbers in the documents.** PRINT_GUIDE's tolerance table lists the hex under snug 0.10 mm; it is 0.05 mm since D44. MECHANISM.md §tolerance, ARCHITECTURE R9 and D45 say "free play ≥ 0.094°, tip clearance ≥ 0.17 mm"; the generated values are 0.119° and 0.158 mm. MECHANISM and D41 say lightest seat 0.137 N and μ 0.549; generated 0.135 N and 0.547. PRINT_GUIDE gives top lands 1.26 / 0.89 mm; generated 1.24 / 0.86 | grep (§6) | Regenerate or remove hand-typed numbers |
| T9 | MINOR *(opinion)* | **Tipping stability.** The project's own report: 1.63 N pushed horizontally at the top, or 11.8 N pushed down on the knob (overhanging the plinth by 23 mm), tips the 356 g sculpture. For a hand-cranked desk piece that is light | `validation.json` "stability" | Recommend 40–100 % plinth infill or added weight, and bumpers (already suggested) |
| T10 | MINOR | The assembly STEP files' colour-style records come out in a different order on each build; the geometry is identical. It is cosmetic, but it makes the release STEP hash unstable | §1 row 3 | Sort the styled items before export |

---

## 4. Details

### 4.1 Seating (T4) *(analysis)*
- **Mass properties** from the CAD solids: 207.5 g with the project's per-part solidity, centre of
  mass (−1.89, 0.48, −13.44) mm in the rotor frame (uniform density: 280.5 g, CoM z −12.62).
- **Roller drag from the roller's own geometry:**
  - contact band on ring radius 61.30–63.00 mm;
  - roller radius 13.15 mm at mid-contact;
  - pin friction on the radial part of each flank force: 0.076 μ;
  - thrust on a 1.45–2.3 mm boss: 0.105 μ;
  - mean differential slip: 0.039 μ.
  - Total 0.220 μ per unit flank normal, against the project's 0.246 μ (more conservative: the full
    bore radius on every flank).
- **My LP:**
  - two roller flanks per roller and two bearer points;
  - the tooth force on the drive or the coast flank, with tooth friction ±μ or 0 along the profile;
  - drag opposing the motion;
  - bearer forced-slip drag of 0 or ±μ N_b.
- **Result:** the worst case is always CoM +2.5 mm, clockwise, friction sign +, and the bearer is
  the seat that unloads.
- **Discarded variant:** the "signed thrust" variant (thrust from the rear minus front flank, sign
  assumed) is infeasible by construction for some rollers and was discarded (0.000 in the log).

### 4.2 Mesh at the crank extremes (T1) *(analysis)*
**Method** (`mesh_fcl.py`):
- Full part solids (pinion and the cropped track ring), not tooth-only solids, so a tip meeting a
  root or a tooth end meeting the other body is included. Tessellation 0.0015 mm. Meshes at
  0.004 mm biased play by +0.05°; this setting gives +0.015° against the project's exact nominal.
- The bearer cone and the lip are split off (their contact is by design) and measured separately:
  0.000–0.003 mm, consistent with the 0.002 mm lift.
- The rotor sits where the project's `tolerance.ring_follow` puts it.
- At three phases over one tooth pitch, the pinion turns ±1.5° about its own axis. The total free
  play is the length of the collision-free interval; an empty interval would be a jam.
- Tip clearance is the analytic distance of every tooth vertex to the other gear's root cone.

| Model (envelope = every clearance +0.05 mm) | Worst total play | Pose (tilt / yaw / float) | Min tip | Min rim–notch (FCL) |
|---|---|---|---|---|
| nominal | 1.214° | – | 0.358 mm | 0.740 mm |
| project's 18 cases, envelope (subset of 8 run) | 0.275° (`yaw_minus`) | −0.33° / −2.83° / +0.25 | 0.154 mm | 0.409 mm |
| same model, combined objectives (9 run) | **0.173°** (`comb_300`) | +0.61° / −2.49° / +0.21 | 0.164 mm | 0.673 mm |
| + cap-pin tilt in its hole, envelope | **0.034°** | −0.00° / −2.87° / +0.26 | 0.138 mm | 0.505 mm |
| + cap-pin print flat (no tilt), envelope | **0.103°** | +2.51° / +1.51° / +0.20 | 0.133 mm | **0.201 mm** (`crank_down`) |
| drawn + pin tilt | 0.458° | −0.04° / −2.06° / +0.18 | 0.199 mm | 0.682 mm |
| drawn + pin tilt + flat | 0.418° | −0.13° / −2.09° / +0.18 | 0.179 mm | 0.430 mm |

**Agreement with the project at its own cases:**

| Case | Project (mean total play) | My FCL (total play per phase) | Tip clearance (project / FCL) |
|---|---|---|---|
| `tilt_spigot_up` | 0.435° | 0.533 / 0.368 / 0.367° | 0.158 / 0.154 mm |
| `yaw_plus` | 0.619° | 0.551 / 0.602 / 0.598° | – |
| `yaw_minus` | 0.340° | 0.275 / 0.333 / 0.280° | 0.387 / 0.382 mm |
| `crank_up` | 1.410° | 1.380 / 1.432 / 1.416° | – |

No interference was found anywhere, including tip-to-root.

**The project's own envelope-free extremes** (drawn, `crank_extremes.log`) match MECHANISM.md's
table exactly: +0.23 / −0.79 mm, tilt +1.80 / −1.97°, yaw +1.88 / −2.04°.

**Reading the result** *(opinion)*:
- The pinion's mesh is robust at the drawn fits. The margins it claims at the envelope are not.
- Reaching the yaw extremes needs sideways load on the knob, which a hand cranking a 18 mm crank
  supplies in every turn.
- A tight cap pin (or a second pin) and no print flats would restore the claimed margins.

### 4.3 Catcher (T2) *(analysis)*
- The ring's in-plane position is set by the two rollers' radial constraints only; the bearer normal
  has no component along the pitch line.
- When both rollers sit back in their fits the ring drops straight down. The rim moves towards the
  catcher at the bottom and only tangentially at the notch.
- If the rim lands on the catcher, the rotor is carried partly on a sliding V groove. That adds drag
  at the bottom that the seating LP does not include, and noise.

### 4.4 Segment seat (T3) *(analysis)*
Measured on the segment 1 solid (`segment_tilt.log`):
- foot underside 0.150 mm above the ring face, from e_t 0.25 to 9.25 mm and r 40.7–55.7;
- rib from e_t 6.65 to 7.05 mm at its tip, r 43.6–55.0, 0.75 mm below the face;
- tenon from e_t 0.25 to 3.25 mm;
- key window rear face 11.0 mm behind the ring face.

**Equilibrium:**
- The clamp's line of action (centre e_t 1.75 mm) is 5.1 mm from the rib.
- A V rib with both flanks seated (each flank strip about 0.78 mm wide after the mouth relief) can
  resist a moment of order (clamp) × 0.5 mm about its own axis. Flank friction adds a similar order.
- Therefore no clamp force holds the segment level. It rocks until the foot edge lands
  (0.15 / 6.6 → 1.30°), or until the tenon meets its slot wall (0.17 of 0.25 mm used).
- At that point the segment's attitude is set by the 0.15 mm foot gap and the printed V flanks,
  which are stair-stepped at 45° to the layers in both parts.

**The assembly sequence** (tenon into slot, rib into groove, key) **is possible.** The tenon guides,
the V self-centres, and the keys are reachable from the side with the ring on blocks. It is not
robustly over-constraint-free once clamped.

### 4.5 Roller pins (N6) *(analysis)*
- Pin axis in world coordinates: (0, −0.707, 0.707). The blind floor is at the low end (z 21.2 mm)
  and the open end at z 30.5 mm.
- Gravity therefore holds the pin home.
- Nothing pushes it out: the roller's thrust goes to the cheek bosses.
- Insertion from the front is checked by the project's path walk (0.10 mm clearance).
- Removal needs the stand tipped forward (T7).

---

## 5. Checked and found sound

- **Reproduction:**
  - deterministic STL build (46 / 46 files, 48 / 48 manifest entries);
  - STEP differences are timestamps and assembly colour order only;
  - fast suite 92 passed, 6 skipped, 0 failed.
- **Evidence completeness and consistency:**
  - `validation.json` and `VALIDATION_RESULTS.md` are v0.4.1, a full run (not `--quick`), 35 / 35;
  - renders and figures are regenerated;
  - the numbers I could reproduce agree:
    - the 18 extremes (exactly);
    - play and tip clearance at the project's own poses (within 0.04° and 0.005 mm);
    - the seating LP as committed (0.547) and its lightest seat (0.132 against 0.135 N);
    - steep-facet areas: track ring 167.4 mm², stand 130.6 mm², pinion about 41.8 mm², bands
      6.8–13.6 mm², by my own facet screen (`facet_screen.py`);
    - the notch gaps: my FCL is ≥ the project's sampler at its tightest extremes, so the sampler is
      conservative there.
- **The bearer principle:**
  - the cones lie on the pitch cones;
  - bearer-to-lip distance 0.000–0.003 mm at every pose;
  - the ring follows the pinion;
  - total play is insensitive to the hood's settle (my `crank_down` 1.205–1.228°) and to end float
    (the project's `crank_in`/`out` 1.150 / 1.167°).
- **The five-body LP itself:** its extremes are geometrically admissible on the real meshes; first
  contact comes at 93–96 % of the LP motion, which the 0.05 mm envelope covers.
- **New tooth features** (crowning, toe tip relief, 0.25 mm backlash, trimmed ring teeth): no
  interference or tip-to-root contact at any pose I checked, including the tilt, flat and combined
  ones. Tip clearance ≥ 0.133 mm everywhere (gate 0.1).
- **Asymmetric notch:** ≥ 0.409 mm (FCL) over the project extremes and combinations I ran at the
  envelope without the pin flat.
- **Rollers at ±40°, r 14, 88° V:** every seat stays loaded at zero friction (0.132 N). The groove's
  46° flank prints without support (facet screen: no area above 60°).
- **Roller pins** from the front, held by gravity (N6).
- **Printability of the changed parts by facet angle** (ring, segments, stand, roller): steep
  regions are short bridges (groove-mouth relief, label pockets, bumper rings).
- **Owner documents** match the CAD on the main dimensions:
  - notch 0.75 / 1.40;
  - rollers ±40°, r 14;
  - rim 4.2 × 2.2;
  - joints 0.5;
  - backlash 1.2° at the crank;
  - crank float −0.15 / +0.30;
  - key 2.8 high;
  - tenon slot 7.2 × 3.5;
  - pins from the front;
  - blocks ≥ 6 mm (teeth 4.3–4.4 mm, tenons 5.4 mm behind the land);
  - hex coupon ladder 0.05–0.20 covers the new 0.05 mm hex fit.

  Exceptions are T7 and T8.
- **Visual intent** *(opinion)*: unchanged slatted blue-to-purple band on a dark round plinth, in
  keeping with the owner's reference picture. The animation no longer aliases.

## 6. Not checked or not checkable

- **Full `validate`, `render`, `pytest --runslow`:** excluded by the brief.
- **Exact OCC booleans for the mesh:** I used FCL at 0.0015 mm (bias about +0.015° against the
  project's exact nominal).
- **The rest solver:** I used the project's `ring_follow` for the rotor pose. I checked its bearer
  and notch distances independently, but did not re-derive it.
- **Assembly path walks:** not re-walked.
- **Independent wall-thickness ray casting:** not done (no rtree or embree in the venv). Only the
  facet screen and analytic checks of the new small features:
  - V rib tip 0.4 mm (one line width, 2 layers);
  - lip root 0.8 mm;
  - lip contact one layer tall (T6).

  The hood's and stand's exempt "knife edges" (10.4 and 50.4 mm² under 0.6 mm) were not inspected
  for proximity to bearing faces.
- **Toolpaths and slicing:** no slicer available.
- **Dynamics:** bearer lift-off under impact, stick-slip, chatter. All statics are quasi-static
  LPs.
- **Continuous collision between samples.**
- **Tooth strength under crowning:** the crowning concentrates load at mid-face, so the 0.53 N·m
  estimate is optimistic. The operating torque is about 100× lower.
- **Creep of the key preload; real friction, fits and print accuracy:** these are assumptions
  throughout.
- **Physical data:** none exists.

## 7. Verdict on the release label

**At `0c43410` keep DIGITAL PROTOTYPE.** The coupons and the sector rig may be printed now as
learning pieces.
- The rig carries the real lip and bearer (T6) and one real fork, roller and pin.
- It does not carry the catcher geometry under a full ring, nor a complete band, so it cannot show
  T2 or T3.

**Why:** the label's definition requires the digital evidence to be complete. Three gated claims
rest on freedoms the model omits; with them included, gates fail by the project's own criteria:
- **T1:** play ≤ 0.05° per side and notch < 0.3 mm at the envelope;
- **T2:** catcher 0.108 mm < 0.15 mm at the *drawn* fits, and contact with the pin flat;
- **T3:** joint touch tilt 0.39° < twice the 0.43° seat-error tilt.

None of these is CRITICAL: the drive works at the drawn fits. All three are cheap to fix.

**What would change it to PRINT-READY PROVISIONAL:**

1. **T2:** the catcher opened to about 1.0 mm (or the roller fits and side play added to the rest
   model and the guard kept ≥ 0.15 mm), and the print flat removed from the roller pins.
2. **T1:**
   - the cap pin modelled as a body (tilt and shift in both holes) and the pin flats removed or
     modelled; preferably the hood held at both ends or the pin engaged deeper and tighter;
   - combined tilt+yaw objectives (or a vertex search of the polytope) added;
   - mesh, notch, zone and housing gates all evaluated at the same envelope poses, showing free play
     > 0.05° per side, notch ≥ 0.3 mm, non-contact zones and housing ≥ 0.2 mm.
3. **T3:** the segment seat changed so that the key's pull acts over the locating rib (or the foot
   seats flat), with segment tilt about the radial axis added to the segment-location gate.
4. **T4:** tooth friction along the profile in `statics`, with the margin restored (lower thrust
   friction radius or more bearer preload), or the claim stated as "seated to μ ≈ 0.49 (model)".
5. **MINOR, as convenient:** T5 (one pose set), T6 (lip terrace: at least check the depth on the rig
   ring), T7, T8, T9, T10.

If items 1–3 are done and the regenerated evidence shows the stated margins, I would expect the
label to be justified *(opinion)*.
