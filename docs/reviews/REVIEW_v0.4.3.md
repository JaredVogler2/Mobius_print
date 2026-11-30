# OUROBOROS v0.4.3: independent engineering review (stage 08, fifth pass)

- **Reviewed:** commit `0e5e1eb7bfb27c8b4a8e175e1f80e3644c260166` ("v0.4.3: full validation passes
  (37 of 37); documents regenerated from it"), branch `claude/serene-lamport-nd7nyd`, cloned to
  `/tmp/claude-0/-home-user-Mobius-print/43a4f97b-24ab-5e27-ad05-56280c1e8988/scratchpad/review6/clone`
  (detached HEAD, push URL set to `no-push`). The original repository was not touched.
- **Scripts and logs:** `.../scratchpad/review6/` (scripts) and `.../review6/logs/` (outputs). Every
  Python run went through `.../review6/rr.py` (the fourth reviewer's runner, copied): it strips
  `/home/user/Mobius_print/src` from `sys.path`, puts the clone's `src` first and asserts
  `ouroboros.__path__ == [<clone>/src/ouroboros]` (printed at the top of every log); spawned workers
  inherit the path (`spawn_test.py`: both workers report the clone's `ouroboros` and no original path).
- **Scope:** digital only; nothing has been printed. *(analysis)* marks model-based conclusions,
  *(opinion)* marks judgement. Nothing here is a physical measurement. `docs/FINAL_REPORT.md`,
  `docs/STATUS.md` and the README status section were not used to form the verdict. The author's
  `pytest --runslow` ran on the same machine throughout (load 12–19 on 4 cores); I did not run
  `pytest --runslow` or the full `validate`.

## Verdict in one paragraph

**PRINT-READY PROVISIONAL is justified at `0e5e1eb`.** v0.4.3 closes both MAJOR findings of the
fourth review on evidence I reproduced independently *(analysis)*. The stand now carries the hood
key's moment (its back on a level land, its tail in a channel, 1.5 mm clear of the hood behind it,
all confirmed on the CAD), so the hood stands at rest with no pad friction at all (the only friction
needed, μ 0.021, is the wedge's own self-locking). A complete rigid-body model of hood and key — mine,
built from contact faces measured on the meshes, and the project's, which I searched densely — holds
6.8–9.3 N on the knob in the weakest direction at μ 0.2–0.4 against the 4.03 N required; beyond that
the hood can move only a few tenths of a millimetre before the self-locked key stops it. The band is
drawn on the key's taper, and the key's head and pull hole stay above the roof in every case of the
stroke estimate. The build is byte-reproducible, the fast suite passes, and the 37/37 validation was
produced by exactly the committed code and settings (checkpoint fingerprint; carried-over stages
recomputed without it are identical). U3–U9 are closed or nearly so. What remains is minor: the
stroke estimate omits the gaps the key must close before it bears on its tail and uses one friction
value, so its stroke-budget criterion fails when they are included (as coded, the hood-key check would
then read FAIL, although the head and pull hole still end above the roof and the taper on the band) and
the rig's head-height pass band is narrower than the model's own spread (V1); the documented correction for a head out of range
(`crank.key_t` ±0.1) moves it 0.1 mm, not 1.2 (V2); axial knob forces are applied without their couple
about the crank arm, which lowers the limits by 7–9 % (to 6.8–8.4 N) and the frictionless-pad bound to 3.84 N (V3);
the margin is proportional to a hand push and a relaxing PLA preload (V4); the free-play bound is
sensitive to 0.02 mm gaps (V5); one v0.4.2 report is still committed (V6); and the direction refinement finds the free family's minimum but not the full-float family's (0.269°, still far above the gate's 0.194°) (V7). V1 and V2 should be
corrected before the sector rig's key test is used as a pass/fail gate. None of them affects
printability, function or safety.

---

## 1. Reproduction log

Machine: 4 cores, shared, Python 3.12.3 from the original venv (cadquery 2.8.0, OCP 7.9.3.1.1,
numpy 2.5.5, scipy 1.18.1, trimesh 5.2.2, python-fcl 0.7.0.11, vtk 9.6.2).

| # | Command (in the clone, through `rr.py`) | Result | Wall time |
|---|---|---|---|
| 1 | `git clone …; git checkout 0e5e1eb…; git remote set-url --push origin no-push` | detached HEAD at `0e5e1eb` | – |
| 2 | `rr.py -m ouroboros.cli build` | exit 0, "parts with problems: none", no "removed files" line (nothing stale to prune) (`logs/build.log`) | 2 m 15 s |
| 3 | `hash_compare.py` + file list before/after + `git status` | **83 / 83 manifest SHA-256 identical, STL and STEP** (release, rig-only, rig production list, coupons); **100 / 100 tracked files under `output/` and `calibration/` byte-identical to HEAD** (37 STEP, 35 STL, manifests, BOM, plates, reports, renders); the same 100 files before and after; `git status` clean (`logs/hash_compare.log`, `logs/files_*_build.txt`) | – |
| 4 | `rr.py -m pytest -q -p no:cacheprovider -rs` | **exit 0: 101 passed, 6 skipped (slow), 0 failed** (`logs/pytest_fast.log`) | 5 m 39 s |
| 5 | `fp_check.py`: `checkpoint.fingerprint(CFG, "quick=False")` of the clone | **`9c3ee4ffaa115576`, identical to the fingerprint recorded in `validation.json`**: both validation runs used exactly this source, configuration and library set | – |
| 6 | `ck_recompute.py` (no checkpoint open): the stages the committed report carried over between its two runs, and others | **all three carried-over stages (`solids`, `bearer`, `mesh`), and `hood_seat`, the worst mesh case `dir_305` and the tolerance sweep `segments_tilt_plus`: 0 differences** from `validation.json` (every number to 1e-9 relative); the assembly paths (computed fresh in the second run, re-run here): every path clear as reported, one clearance 0.0004 mm different (1.3576 vs 1.3572 mm: mesh-distance noise between a fresh and a shared checker) (`logs/ck_recompute_*.{log,json}`) | – |
| 7 | `ck_unit.py` (on a temporary copy of the package) | fingerprint changes with any `.py` edit or new `.py` file, any configuration change and the `quick` flag; not with non-`.py` files; a save after a mid-run source edit raises; another configuration opens another directory; a pickle filed under another key is ignored (`logs/ck_unit.log`) | – |
| 8 | full `validate`, `render`, `pytest --runslow` | not run (excluded by the brief) | – |

**State of the committed evidence:**
- `output/reports/validation.json`: `"version": "0.4.3"`, `"quick": false`, **37 / 37** verdict checks
  true, assembled from two runs (9,849 s in all; the second 2,900 s), with `solids`, `bearer`, `mesh`
  and 43 mesh/tolerance cases carried over. The fingerprint match (row 5) proves both runs ran the
  committed code; the last source change (`30d99f5`, 15:27) precedes the evidence commit (18:27).
- `docs/VALIDATION_RESULTS.md` is generated with the JSON and agrees with it (spot-checked: hood-seat
  table, sweep, mesh tables).
- `output/reports/hood_free_play.json` and `knob_directions.json` are v0.4.3 (the latter cites the
  validation's own statics; I reproduced its result, §4.1).
- **`output/reports/crank_directions.json` is stale**: last written at `b5a2ed1` (v0.4.2), with the
  v0.4.2 case names (`mix_015` …) and the v0.4.2 tower; the v0.4.3 script now writes `dir_` names and
  the file was not regenerated (V6).
- Renders and figures were regenerated at `944685a`, after the last geometry change (`4d0ef2a`); the
  later commits touch only validation plumbing (`analysis.py`, `cli.py`, `checkpoint.py`) and a script.
  `fig_tower_section.png` shows the v0.4.3 key (tail in its channel, land, T-head and hole, 1.5 mm
  behind it to the hood) and the hood's trimmed floor; `view_hero.png` shows the slatted blue/purple band on
  the dark round plinth with the key's head on the tower *(opinion: unchanged likeness to the owner's
  picture)*.
- `pyproject.toml` and `config.version` are 0.4.3; `release_label` is still DIGITAL PROTOTYPE.

---

## 2. Status of the prior findings

### 2a. REVIEW_v0.4.2 §7 (what would change the label)

| # | Condition | Status at `0e5e1eb` | Reviewer's evidence |
|---|---|---|---|
| 1 | **U1:** a key force path the stand carries without relying on pad friction for the moment (or a complete hood model with M_x and axial knob loads holding a realistic hand force at μ 0.2–0.4); regenerated evidence; the residual hood freedom without preload stated or bounded | **Met, with minor gaps (V3–V5)** *(analysis)* | The stand carries the key's moment: the key's back bears on the land (z 26.89) and its tail on the channel (z 15.54, gap 0.100 mm), 1.5 mm off the hood behind (measured on the CAD, §4.1). Independent geometry and LP: the hood needs no pad friction at rest (rest μ 0.021 = the wedge's own self-locking; frictionless-pad limit > 0); knob limits 8.2–9.3 N in the weakest direction (project 7.2–9.2 N) against 4.03 N required. The frictionless-pad bound I reproduce exactly (4.18 N at μ_key 0.4). The model omits the couple of an axial knob force about the 18 mm crank arm (V3): with it the limits drop 7–9 % in the project's own model (still ≥ 6.77 N) and the frictionless-pad bound to 3.84 N, under the 4.03 N that a test asserts. The free play without preload is bounded and stated; my all-faces mesh model gives the same bound when the CAD's 0.02 mm contact offsets are closed (0.31 mm at the bearings, 0.025 mm into the mesh), 0.48 / 0.046 mm with them open (§4.2). The held force is below the 10–20 N "realistic hand force" of the fourth review, but beyond it the hood moves only within that bound, and the sculpture itself slides or tips at a few newtons (§4.1) *(opinion: acceptable)* |
| 2 | **U2:** the band drawn on the key's taper; a stroke that leaves the head and its pull feature above the roof after the specified push (with a compliance estimate); RIG/COMMISSIONING criteria for "key proud ≥ x" and "key pulls out" | **Met in substance; the stroke figures are incomplete and the documented correction does not work** *(analysis)* | Band on the 1:12 taper: full 4.0 mm × key-width contact at the 0.02 mm CAD offset (FCL survey); the taper covers the band for 8.70 mm of travel. The head starts 10.5 mm above the roof. The compliance estimate omits drawn gaps that must close first (the tail's 0.10 mm channel clearance, tipped back to the band, and the back wall's offset): +1.2 mm of travel, deepest 7.2–8.5 mm against the 7.5 mm budget; and the documented head height uses the μ 0.2 band force only. Over μ 0.2–0.4 the head ends 3.2–6.4 mm above the roof (2.0–7.6 with scatter), against the documented 4.6–5.6 (3.4–6.8) (V1). Head and pull hole stay above the roof in every case. RIG and COMMISSIONING now have pass criteria (head 3.4–6.8 mm, pull out with a paper clip, hood does not move at ~3 N), but the remedy they give for a head out of range, "print a key with `crank.key_t` ±0.1 (each 0.1 mm raises it about 1.2 mm)", raises it 0.1 mm (V2) |
| 3 | **MINOR, as convenient:** U3–U8, the remaining T8 text, T6 on the rig | U3, U4, U5, U8 closed; U6 closed; U7 mostly; U9 closed; T6 still a rig check | §2b |

### 2b. U1–U9

| ID | v0.4.2 statement | Status | Evidence |
|---|---|---|---|
| U1 | hood-seat gate passed only for lack of the hood's M_x; complete, the hood stood by pad friction | **Closed** *(analysis)* | §2a row 1, §4.1–4.2; minor gaps V3 (axial couple), V4 (preload dependence), V5 (free-play sensitivity) |
| U2 | key cannot reach its clamp with its head and pull hole above the roof; band 1:15.5 | **Closed in substance** | §2a row 2, §4.3; V1, V2 |
| U3 | hood's axial position not located | **Closed** | `tolerance._crank_lp` adds the hood's axial shift `h` (±0.15 mm drawn, ±0.20 at the envelope) to every case, with every hood gap moving with it (`Ab[hood, h] = −N_x`, sign checked); the envelope cases use it (e.g. `dir_275` +0.022 mm, `tilt_spigot_up_in` −0.200 mm). End-float limits stay set by the stand's quadrants, as they should |
| U4 | knife edges on bearing faces; band on a bridge underside | **Closed for the bearing faces** *(analysis)* | My mapping of every printability "worst" point back through the print matrices (§4.6): hood slivers are the 45° corner at the rear end of each pad's bed relief (the bearing face ends there) and slivers round the notch-block cut; stand slivers are the notch/jaw edges at the roof and a leg foot on the plinth. None on the land, the band's lower edge or the slot's mouth (the band starts 0.9 mm above the hood's bottom face with a 45° lead under it). My own march into the parts behind every bearing face finds ≥ 0.7 mm of material everywhere except the last ~0.5 mm of each pad's bottom face, a 45° wedge left by the bed relief (harmless). The band is still a bridge underside; PRINT_GUIDE now asks for bridge settings and inspection, and the stroke estimate counts it as a yielding line |
| U5 | stale cap-pin files in the release | **Closed** | 24 stale files deleted in the commits (`pin_cap.*` ×4, ten v0.3.0 production copies ×2 in `output/rig`); `cli._prune` deletes any `stl/`/`step/` file the build did not write; my rebuild found nothing to prune and the file list is unchanged. The prune does not cover `output/reports/` (V6) |
| U6 | stale or contradicted owner text | **Closed** | PRINT_GUIDE header v0.4.3; no v0.4.1 left in COMMISSIONING; ARCHITECTURE top lands and R9/R11 regenerated; MECHANISM, COMMISSIONING and `measurements.yaml` carry the v0.4.3 model figures (but those inherit V1/V2) |
| U7 | band seat's print tolerance optimistic (0.13 mm pads) | **Mostly closed** | `FOOT_LIFT` 0.30, pads 0.28 mm proud; rib 1.05 deep × 1.25 half-width so its shape below the ring face is unchanged (half-width 0.95 at the face, tip 0.75 below it, as in v0.4.2); groove unchanged; joints 0.29–0.30 mm open in the tilt sweeps, tilt touch 0.79° against 0.60° required, yaw 1.34° against 0.55° (`validation.json`). The pads are still 0.7 mm along the ring (inner pad 0.7 × 0.7 mm), not the ≥ 1.5 mm suggested |
| U8 | STEP bytes depend on the export order | **Closed** | `step_check6.py`: four parts exported alone in a fresh session (OCC counters 1–4) are byte-identical to the committed files; the PRODUCT is named after the part; entity content preserved; idempotent; all 35 part STEP files re-import as one valid solid with the CAD's volume, bounding box and centroid; assemblies 37 / 37 and 17 / 17 components, placements to < 1e-5 mm, 5 colours |
| U9 | 30° direction sampling understated the least play | **Closed** *(analysis)* | 20 refined cases in the gate; least play 0.194° (`dir_305`; nine phases 0.194°). My LP survey of the crank extremes every 5° (both families, §4.4) shows the free family's polygon vertices in the critical sector all sampled, so the gate's minimum stands. In the full-float family the refinement missed that family's own minimum: 0.269° at 310–315° (my exact cases), not the 0.2875° its gated cases show (V7; no effect on the 0.194° minimum) |

---

## 3. New findings

| ID | Sev. | Statement | Evidence | Script | Suggested fix |
|---|---|---|---|---|---|
| **V1** | MINOR *(analysis; estimate)* | **The key-stroke estimate omits drawn gaps and uses only the largest band force: the stroke-budget part of the hood-key gate fails once the gaps are included, and the rig's head-height pass band is narrower than the model's own spread.** `hoodkey.key_stroke` closes only the band and pad CAD offsets (0.04 mm) before the elastic terms. Before the key bears on its tail it must tip back about the land through the tail's 0.10 mm channel clearance (0.10 × 8.65 / 11.65 = 0.074 mm at the band) and close the back wall's 0.02 mm offset, and the pads' 0.02 mm normal offsets on 45° faces are 0.028 mm of hood travel: 0.10 mm more closure at the band, 1.2 mm more travel. The documented head height (4.6–5.6 mm, pass 3.4–6.8) comes from the μ 0.2 band force only; at μ 0.4 the same formula gives 7.1–7.6 mm | At μ 0.2 (deepest case): travel 6.03–7.33 mm (project 4.95–5.87), deepest with scatter 7.2–8.5 mm against the 7.5 mm budget (`stroke.ok` false at E 2.5 GPa). Over μ 0.2–0.4 and E 2.5–3.5 GPa the head's underside ends 3.2–6.4 mm above the roof (2.0–7.6 with ±0.1 mm scatter); the project's formula gives 4.6–7.6 (3.4–8.8). Functional claims survive: head ≥ 2.0 mm proud, pull-hole top ≥ 1.6 mm above the roof, taper over the band to 8.70 mm; beyond the 7.5 mm budget the taper's start enters the narrow channel, with 0.03 mm left at 8.5 mm | `key_stroke6.py` (`logs/key_stroke6*.log`) | add the tail tip-back and the back-wall offset to `key_stroke` (evaluated at the final depth); derive the documented head range and the rig's pass band from the whole μ/E/scatter spread |
| **V2** | MINOR *(analysis)* | **The documented correction for a key that ends too low or too high does nothing.** COMMISSIONING ("print a key 0.1 mm thicker (`crank.key_t`; each 0.1 mm raises it about 1.2 mm); if higher than 6.8 mm, one 0.1 mm thinner"), its fault table and ASSEMBLY's troubleshooting ("if its head reaches the roof, print a key with `crank.key_t` +0.1") rely on `crank.key_t`. That parameter is the key's body thickness above the taper; the key's local profile up the taper (4.2 mm tail, taper starting 16 mm from the tip, 1:12) does not depend on it, and a rebuild moves the whole slot geometry with it. A key reprinted with `key_t` +0.1 for the existing hood and stand is identical at the band and 0.1 mm longer | Thickness of both keys at the band's local heights (18.30 / 22.30 mm from the tip): 4.3925 / 4.7258 mm, identical; length 69.08 → 69.18 mm: the head rises 0.1 mm, not 1.2. With V1, readings outside 3.4–6.8 mm are to be expected from a correctly assembled key (low with little friction, high with much), and the owner would then print keys that change nothing. The same applies to a tail that binds in its channel (a fixed 0.10 mm, `KEY_TAIL_CLEAR`, not tied to `Fits`) | `key_t_remedy.py` | give the key its own thickness offset applied to the tail and taper (with the channel widened to match), or document the correct parameter; tie the channel clearance to `Fits` |
| **V3** | MINOR *(analysis)* | **The hood-seat model applies an axial knob force only at the end stop, without its couple about the crank arm.** An axial force F_x on the knob, 18 mm off the axis, is a moment 18·F_x that the shaft returns to its bearings as ±0.88·F_x radial loads along the arm (bearings 20.5 mm apart), unless the end-stop face carries part of it. `hoodkey._load_vec` omits it, so the "every direction" claim and the "even with frictionless pads" assertion of `test_hood_seat_complete_statics` hold only without it | Project's own model with the couple added (both arm senses): limits **6.77 / 7.23 / 8.37 N** at μ 0.4 / 0.3 / 0.2 (from 7.24 / 7.94 / 9.19); frictionless pads **3.84 N** at μ 0.4 (from 4.17; required 4.03), 4.49 / 5.75 N at μ 0.3 / 0.2. My independent model (arm along the force's radial part only): 7.90 N (from 8.15) and 3.85 N. Purely axial knob forces with the couple: ≥ 13.5 N. The gate itself still passes with margin | `knob_dense6.py`, `hood_lp6.py` | add the arm couple (split with the end-stop face if desired) to `_load_vec`; restate the frictionless-pad bound |
| **V4** | MINOR *(opinion)* | **The hood-seat margin is proportional to an assumed, relaxing preload.** The knob limit scales with the band force: at μ 0.3, 8.4 N at the 30 N push's preload, 6.3 N at 75 %, 4.1 N at 50 % (the requirement), 2.0 N at 25 %. A push of about 15 N instead of 30 N, or 50 % stress relaxation of PLA under 13–24 MPa of key bending and a 37–70 N line load on the land's corner, uses the whole margin. The commissioning check presses the knob with ~3 N, below the 4 N requirement | `hood_lp6.py` (preload sensitivity) | keep the re-push after a week; add a second re-push or a periodic check; make the rig's knob check 4–5 N in the rearward-and-up direction |
| **V5** | MINOR *(analysis)* | **The no-preload free-play bound has little margin to the argument it supports.** With all mesh contacts (notch block, floor, both step strips, slots) the bound agrees with `hood_free_play.py` only when the CAD's 0.02 mm contact offsets are closed; with them open the hood moves 0.48 mm at the bearings and 0.046 mm into the mesh, against the "less than the 0.05 mm envelope" argument. The bound is also rigid-body; elastic compliance of the key (~0.01 mm/N at the band) adds motion of the same order under a 10–20 N push | `hood_kin6.py` (`--zero-offsets` and default) | state the bound with its sensitivity; the mesh is protected anyway by the bearer (crank_up keeps 0.70° of play), which is the stronger argument |
| **V6** | MINOR | **Stale evidence file.** `output/reports/crank_directions.json` is v0.4.2's (`b5a2ed1`; `mix_` names, old tower), committed beside the v0.4.3 reports and cited by FINAL_REPORT's history | `git log`; file content | delete or regenerate it; extend the build's pruning to `output/reports` or date-stamp the reports |
| **V7** | MINOR *(analysis)* | **The direction refinement does not find each family's minimum, only the free family's.** The full-float family's least play is 0.269° at 310–315°, outside the window the refinement chose (335–25°, round an edge midpoint at 0°); its gated cases show 0.2875°. VALIDATION.md and MECHANISM.md describe the refinement as taken "round the direction with the least play in each family" | `dir_310_out` 0.269°, `dir_315_out` 0.269° (exact, three phases); LP poses every 5° in both families (`crank_lp6.json`). Global minimum unaffected (0.194°, free family) | `crank_lp6.py`, `crank_more6.py` | choose the refined poses from the LP's distinct vertices in each family (the LP is cheap), or refine round every sampled case within ~15 % of the family's least play |

---

## 4. Details

### 4.1 Hood and key statics (U1) *(analysis)*

**Contact geometry, measured on the CAD** (`hood_contacts6.py`: every face sampled, FCL distance on
0.005 mm tessellations; `hood_lp6.py`: a sample counts as a contact only when the nearest point of the
other part lies straight across the face):
- hood ↔ stand: only the two pads' V faces touch (0.02 mm CAD offset): cheek pad x 49.77–53.14
  (the stand's cheek face is set back to 52.97 only between r 9.6 and 14.9 mm), bottom face
  y 41.74–65.91, front face y 41.74–52.87; outer pad x 75.38–77.54 (2.16 mm: the pad section runs
  0.16 mm into the relieved one), bottom face to y 65.95, front face to y 52.67. Bed and roof reliefs
  stand 0.32 mm off. Everything else ≥ 0.15 mm: the axial steps (the ramp-side and jaw-side strips of
  the tray section's end faces, 0.150 mm), the faces round the notch-block cut (0.15 mm), the hood's
  floor (0.30 mm above the plinth), the relieved V faces (0.50 mm);
- key ↔ hood: the band only, the full 4.0 mm (z 33.54–37.54) at 0.02 mm; 0.6 mm to the slot's front
  above and below; **1.50 mm to the slot's back wall all the way up**; 0.10 mm at the sides (the
  survey's smaller figures on the side faces are their front edges against the band face, which
  overhangs the key by 0.1 mm: `key_side_gap.py`);
- key ↔ stand: the back face at 0.02 mm from z 15.54 to the land at 26.89 (the key tips back about the
  land's edge under load); the tail's front 0.100 mm from the channel's front wall.
So the key's moment can only go into the stand (land + channel), and the hood feels only the band —
as D60 says.

**Independent LP** (`hood_lp6.py`): hood and key, 12 equations; every measured contact face as the
vertices of its contact region; 16-sided inscribed friction pyramids; the key on the land's edge and
the tail (the tipped-back configuration); the steps one side at a time; band normal force fixed at the
preload; my own key-push statics gives 38.9 / 27.3 / 21.1 N at μ 0.2 / 0.3 / 0.4 (project 39.3 / 27.6
/ 21.4, within 1.2 %); weights; knob force over a 400-point sphere plus 1°/0.25° grids round the three
best minima.

| μ (key and pads) | 0.2 | 0.3 | 0.4 |
|---|---|---|---|
| rest μ, project / mine | 0.0214 / 0.0211 | 0.0213 / 0.0210 | 0.0213 / 0.0210 |
| knob limit, project (sampled; refined) | 9.24; 9.19 N | 8.01; 7.94 N | 7.31; **7.24 N** |
| mine, project's load model | 9.29 N (37°, +5°) | 8.40 N (25°, +7°) | 8.15 N (16°, +4°) |
| frictionless pads, project refined / mine | 6.24 / 6.24 N | 4.88 / 4.88 N | 4.18 / 4.18 N |
| project's model with the axial knob force's arm couple (both arm senses, 1,200-point search) | 8.37 N | 7.23 N | 6.77 N |
| … frictionless pads | 5.75 N | 4.49 N | **3.84 N** |
| mine with the arm couple (arm along the force's radial part) | 8.86 N | 8.08 N | 7.90 N |
| … frictionless pads | 5.75 N | 4.50 N | 3.85 N |
| mine, journal reaction at the journal's outer end (shaft tilted in its clearance) | 11.3 N | 10.3 N | 9.8 N |

Directions: degrees above straight rearward about the crank, then axial tilt (+ outwards). Required
4.03 N. The frictionless-pad case, which depends only on the geometry of the pads and the band, agrees
to three digits; with friction my figures are 1–13 % higher because my step regions are the measured
strips (the project uses two points per step, inside the tray cavity's radius, which is conservative)
and my pyramids have 16 sides. **The weakest direction is found:** a 1,200-point sphere plus local
grids on the project's own model gives 7.242 N at (15.4°, +6.1°), the same as `knob_directions.json`
(7.242 N at (15.25°, +6.0°)) (`knob_dense6.py`).

**Is the 30 N push and μ 0.2–0.4 fair?** *(opinion)* The range of μ is reasonable for printed PLA on
PLA; the higher μ is the critical one because it leaves less band force for the same push. The push is
a human action (kitchen-scale instruction) and PLA relaxes; the limit is linear in the preload (V4).
So the 1.8× margin at μ 0.4 is real but not large. Against the fourth review's 10–20 N: the sculpture
weighs 4.35 N, tips at 2.0 N pushed at its top and at 14.5 N pressed down on the knob
(`validation.json` stability), and would slide on a desk under roughly 2–4 N of horizontal force
(desk friction 0.5–1 assumed) unless held. A
rearward-and-up knob force above 7 N needs the base held; then the hood can only move within its free
play (§4.2), which loosens but does not jam the mesh. I accept the 4 N requirement plus the bound as
adequate for a desk sculpture, provided V4's re-push is kept.

**Failure mode at the limit.** In v0.4.2 the hood and key rocked about an axis behind the tower with
no stop within 5°. Now any rigid motion that lifts the bearings rearwards and up either presses the
pads' long ramp faces (they run to y 65.95, 4.9 mm behind the key's back) or compresses the key's band (`hood_kin6.py`:
the motion is bounded at 0.3–0.5 mm with the band and pads active); with an elastic key the band force
then rises (wedge jamming) instead of the hood rocking free. The fixed-preload limit is therefore a
conservative threshold for slip, not for collapse.

### 4.2 Free play without preload (`scripts/hood_free_play.py`) *(analysis)*

The project's script uses hand-picked corner points (pads and relieved faces, band, the key's back at
the land and the tip, tail 0.10, front slack, roof 1.5, sides, two points per step) with the CAD offsets
as zero gaps, the key's translation bounded to z ≤ 0 at a reference point on the crank axis.

My check (`hood_kin6.py`, adapted from the fourth review's `hood_kin.py`): 161,449 probes from the
meshes of hood, key and stand within 1 mm of one another (93,679 distinct linear constraints, both
sides of every gap), so every face that can touch is in (including the notch block, the floor, the jaw
strips of the steps and the key's slots); the key may not rise at any of its band corners
(self-locking); rotations bounded to ±0.05 rad (never active).

| bearing motion, mm | project | mine, 0.02 offsets closed | mine, offsets open |
|---|---|---|---|
| spigot rear / up / rear-up | 0.209 / 0.255 / 0.328 | 0.233 / 0.208 / 0.312 | 0.435 / 0.264 / 0.477 |
| journal rear / up / rear-up | 0.209 / 0.257 / 0.329 | 0.206 / 0.238 / 0.313 | 0.330 / 0.347 / 0.479 |
| into the mesh (spigot / journal) | 0.033 / 0.035 | 0.024 / 0.025 | 0.045 / 0.046 |
| front | 0 | 0 | 0.028 |
| along the crank, out / in | 0.161 / 0.155 | 0.150 / 0.163 | 0.150 / 0.172 |

The motion is the key tipping back through its tail clearance (0.6°) with the hood following it and
turning slightly; no constraint the project left out binds, so its contact list is complete for this
purpose, and its numbers agree with mine where the models agree (offsets closed). The self-locking
assumption holds under overload in a rigid model: all of the key's normal forces scale with the band
force, and it needs only μ ≥ 0.021. The argument ("a push beyond the limit can move the hood only
within the same bounds") is sound for rigid parts; elastic deflection and the CAD-offset sensitivity
(V5) add tenths of a millimetre, which the bearer makes harmless to the mesh *(opinion)*.

### 4.3 Stroke, head, pull, assembly and removal (U2) *(analysis; estimate)*

- **Band on the taper:** the hood's band face is drawn on the key's 1:12 taper (`_key_slot_hood`:
  `yw(z) = y_r − t(z) − 0.02`); the survey finds the whole 4 mm band face at 0.02 mm from the key,
  not a line. The band's lower edge is 0.9 mm above the hood's bottom face, with a 45° lead under it.
- **Coverage:** the taper (z 31.24–46.24 drawn) covers the band (33.54–37.54) for a travel up to 8.70 mm.
- **Compliance estimate** (`key_stroke`): beam on the land and the tail with the band 8.65 mm above
  the land and the tail 11.65 mm below, E 2.5–3.5 GPa, three line compliances of 1e-3 mm/N (assumed),
  0.1 mm print scatter = 1.2 mm of travel, at the μ 0.2 band force (39.3 N, the deepest case). My
  re-derivation reproduces its 4.95–5.87 mm exactly; the drawn gaps in V1 add 1.1–1.4 mm:
  **6.03–7.33 mm** (lever evaluated at the final depth).
- **Head and hole** (head's underside 10.50 mm, hole centre 9.20 mm above the roof at first touch):

  | μ (band force) | E 2.5 GPa: project → with the gaps | E 3.5 GPa: project → with the gaps |
  |---|---|---|
  | 0.2 (39.3 N) | 4.63 → 3.40 mm (3.17 at depth) | 5.55 → 4.32 mm |
  | 0.3 (27.6 N) | 6.24 → 5.01 mm | 6.89 → 5.66 mm |
  | 0.4 (21.4 N) | 7.09 → 5.86 mm | 7.59 → 6.36 mm |

  ±1.2 mm for 0.1 mm of print scatter on each. So 2.0–7.6 mm is the expected spread of a correctly
  assembled key; the pass band 3.4–6.8 rejects both tails (V1), and the remedy offered for them does not
  work (V2). In every case the hole's top stays ≥ 1.6 mm above the roof (a wire still passes) and a
  screwdriver fits under the head.
- **Pull-out:** `key_push.pull_N` 24.6–28.5 N (released normal forces, reversed friction) — plausible
  for a hooked paper clip (≈ 350 MPa bending in a 0.9 mm wire at 25 N) or a lever under the head.
- **Assembly and removal on the meshes:** the project's path test walks the hood in level from the
  rear (0.15 mm minimum, lowest point 12.3 mm above the desk) and the key down 74.1 mm (0.02 mm at the
  band at the end). Both paths are straight and reversible, so removal is the same path; I re-ran the
  project's path test from scratch and every path is clear with the reported clearances.
- **RIG/COMMISSIONING:** pass criteria exist (head 3.4–6.8 mm and record it; pull out with a paper
  clip, refit; hood does not move pushed rearwards at each end and the knob ~0.3 kg in four
  directions); `measurements.yaml` has the fields. The pass band does not cover the model's own spread
  (V1) and the remedy is ineffective (V2).

### 4.4 Crank model (U3, U9) *(analysis)*

- **U3:** the hood's axial shift is variable 14 of the crank LP, bounded ±(0.15 − margin); every gap
  to the hood moves with it. It is used where it matters (`tilt_spigot_up_in` −0.20 mm; the 275–300°
  mixes +0.01–0.02 mm) and is ~0 at the least-play case.
- **U9, polygon survey** (`crank_lp6.py`, LP only, every 5°, both families, envelope): free family
  radius 1.75–1.82°; the pose jumps (edges) between objectives 300→305 (pose 291.4°→304.8°), 310→315,
  315→320 and 325→330. Every vertex in 275–330° is one of the gated cases (`comb_300`, `dir_305`,
  `dir_310`, `dir_315`, `dir_320`, `dir_325`, `comb_330`), with plays 0.231 / 0.194 / 0.200 / 0.219 /
  0.219 / 0.225 / 0.256°, a single minimum at the 304.8° vertex. Outside that sector the plays rise
  (≥ 0.25°). Full float: a regular 12-gon (radius 1.41–1.64°), all its sampled cases ≥ 0.2875°;
  the refinement went round its 0° edge midpoint, so its vertices at 306–315° were not taken by the
  gate. My exact cases there (the project's `_mesh_case`, three phases, envelope; `crank_more6.py`):
  `dir_310_out` 0.269° (tilt +0.90°, yaw −1.16°) and `dir_315_out` 0.269° (+1.04°, −1.03°), no
  interference, tip clearance ≥ 0.268 mm, notch ≥ 0.787 mm, catcher 0.474 mm. So this family's least
  play is 0.269°, 6 % below the 0.2875° its gated cases show: the 30° samples hit its 12-gon at an edge
  midpoint (0°) and at alternate vertices, and the ±25° window was centred on the midpoint — the U9
  mechanism again, in the family that does not set the minimum (V7).
- **Phases:** the worst case at nine phases gives 0.1938° (same as three).
- **Least play 0.194° per side, four times the 0.05° gate;** tip clearance ≥ 0.217 mm; notch
  ≥ 0.393 mm; catcher ≥ 0.358 mm; zones 0.235 mm; housing 0.248 mm (all from `validation.json`,
  consistent with the fourth review's own figures for the same poses).

### 4.5 Band seat (U7) *(analysis)*

`band.py`: `FOOT_LIFT` 0.30, `PAD_LIFT` 0.02 → pads 0.28 mm proud; `VSEAT_H` 1.05 and `VSEAT_W` 1.25
with 45° flanks → the rib's half-width at the ring face 0.95 mm and tip 0.75 mm below it, exactly as in
v0.4.2 (groove unchanged, so its fit and the rib share are unchanged). No new interference: the static
joint check (0 mm³), the sweeps and the four segment tolerance sweeps pass; joints 0.29 / 0.30 mm in
the tilt cases, 0.61–0.62 mm in the yaw cases; tilt touch 0.794° vs 0.603° required (2 × 0.30°), yaw
1.34° vs 0.55°. Residual *(opinion)*: the pads are 0.7 mm along the ring (3–4 layers on a vertical
wall) and the inner pad 0.7 mm radially; a 0.28 mm bump that short may print rounded. The rig's
feeler-gauge check of the joints remains the test.

### 4.6 Knife edges and thin walls (U4) *(analysis)*

`validation.json` printability, worst points mapped to world coordinates (manifest orientation matrices):

| part | thickness | world point | what it is |
|---|---|---|---|
| hood | 0.012 / 0.013 / 0.023 mm | (52.90, 65.94, 22.96), (76.06, 65.94, 22.68), (75.73, 65.95, 22.70) | the corner where each pad's bottom face meets its bed relief (a 45° wedge; the bearing face ends there) |
| hood | 0.016 / 0.021 mm | (64.1–64.35, 37.20, 68.3) | slivers round the notch-block cut (0.15 mm from the notch; not bearing) |
| stand | 0.006–0.010 mm | (63.66, 24.63, 61.86), (62.5–63.3, 32.4–33.6, 71.32) | notch and tray-jaw edges at the tower front and roof (guard surfaces) |
| stand | 0.008 mm | (40.52, −19.38, 12.01) | a leg's foot on the plinth top |

Nothing on the land (0.65 mm of stand behind its corner by design), the band's lower edge or the
slot's mouth; thin area hood 9.5 mm² (was 16.9), stand 51.9 mm² (48.5).

My own check of the material behind every bearing face (`bearing_walls6.py`: points over each face,
marched into the part along the inward normal with the OCC solid classifier, capped at 1.6 mm):

| bearing face | least material behind it |
|---|---|
| hood pads, front faces (on the jaws) | ≥ 1.6 mm |
| hood pads, bottom faces (on the ramp) | ≥ 1.6 mm, except their last ~0.5 mm, which end in a 45° wedge at the bed relief's step (0.10 mm behind a point 0.07 mm from the corner): the printability's 0.012 mm point |
| stand jaws under the pads' front faces | 0.70 mm just under the roof relief (z 70.84), more below |
| stand ramp under the pads' bottom faces | ≥ 1.6 mm |
| hood band | 0.86 mm at its lower edge, more above |
| stand back wall just under the land (the key's bearing corner) | 0.70 mm at the corner's level, 1.6 mm by 1 mm below |
| stand land, downwards | ≥ 1.6 mm |
| stand channel front wall (the tail's bearing) | ≥ 1.6 mm |

So every bearing face has at least 0.7 mm of material behind it, apart from the pads' last half
millimetre, where the relief that keeps the bearing off the first layers leaves a 45° wedge; in print
that is a 0.42 mm ledge at the third layer, and a crushed tip there only shortens a 34 mm face
*(opinion: harmless)*.

### 4.7 U5, U8: pruning and STEP

- `cli._prune` lists `stl/` and `step/` under each output folder and deletes anything not in this
  build's manifest (keeping the assembly STEP). My rebuild deleted nothing; the commit already removed
  the 24 stale files. Reports under `output/reports/` are not covered (V6).
- STEP: §2b U8 row (`logs/step_check6.log`). Colours read back as the reader's linear values of the
  CAD's sRGB triples, five distinct, as before.

### 4.8 The checkpoint mechanism *(analysis)*

`checkpoint.py` keys every stage and case under `root/<fingerprint[:16]>`, where the fingerprint is the
SHA-256 of every `*.py` in the package, the configuration (`as_dict`), the versions of seven geometry and
numerics libraries, the Python version and `quick`. Mesh cases are keyed by their full job tuple
(name, phases, play, envelope, phase offset), tolerance cases by name (their pose follows from code and
configuration). Each save re-computes the fingerprint and refuses if it changed, so workers spawned
from edited files cannot file results under the old key. What it does not cover: non-`.py` inputs —
the only one `validate` reads is the exported STLs (printability), which are checked against the
manifests by SHA-256 and are themselves deterministic from the code. Verified: rows 5–7 of §1;
recomputation without a checkpoint: the three carried-over stages and three other stages and cases are identical to 1e-9, the assembly paths identical but for one clearance 0.0004 mm off (row 6). I found no way for
it to mix results of different code or settings, and none of its outputs differ from a fresh
computation.

### 4.9 Other v0.4.3 changes and new risks

- **Tower 3.9 mm deeper** (`TOWER_REAR` 9.0): envelope 191.6 × 172.0 × 166.8 mm (inside 195); the
  tower's rear corner overhangs the plinth more and the corbel follows (stand reach ≤ 0.48 mm,
  cantilevers ≤ 1.37 mm²); stand 197 g, centre of mass inside the footprint (76.6 mm margin).
- **Longer key (69.1 mm) and deeper slot:** the channel floor is 6.74 mm above the desk with solid
  corbel/plinth below; the key prints on its side (4.8 mm tall, 69 × 8 mm), no reach or thin wall.
  The tail's 0.10 mm channel clearance is a fixed constant, a narrow vertical slot 16.5 mm deep that
  FDM tends to print undersize *(opinion)*: if it binds, the push goes into the tail instead of the band
  (V2's fix should tie it to `Fits`).
- **Land:** a 0.65 mm wide level strip with a square front edge carrying 35–70 N on a 4.8 mm line: it
  will crush a little (counted in the stroke's compliance) and creep (V4).
- **Pad reliefs:** keep the bearing off the first layers and the jaw's knife edge; the bearing faces
  shrink by 0.5 mm at the rear and 0.45 mm at the top, negligible for the statics (included in both
  models).
- **Hood's trimmed rear corner** (`HOOD_FLOOR_CLEAR`): only the tray section's bottom, which carries
  nothing; the hood slides in 0.3 mm over the plinth; its bed face loses a strip; nothing else affected
  (survey: the floor face is 0.30 mm above the plinth, 0.15 mm from the steps).
- **Checkpoint:** §4.8.
- **Stability:** 2.0 N at the top or 14.5 N down on the knob tips the sculpture (unchanged); bumpers
  remain advisable *(opinion)*.

### 4.10 Owner documents against the CAD and models

Match: key 4.8 × 5.45 × 69 mm, 4.2 mm tail 8 mm into the channel, 1:12 taper over 15.0 mm on a 4 mm
band, T-head 8 mm with Ø1.8 hole (RIG, MECHANISM, ASSEMBLY); pads (cheek, outer 2 mm), 0.5 mm relief,
0.3 mm pad reliefs; band forces 21–39 N, knob limits 7.3–9.2 N, rest μ 0.021, pull 2.5–2.9 kg, re-push
after a week; hood 0.3 mm above the plinth; notch 0.75 / 1.40, catcher ~0.6 with rollers back; 37
parts = BOM = manifest; PRINT_GUIDE's hood note (bridge settings for the band) and key orientation.
Exceptions: the head-height figures and pass band (V1), the `crank.key_t` remedy (V2), the
frictionless-pad "4.2 N" (V3).

---

## 5. Checked and found sound

- **Reproduction:** deterministic build including STEP (83 / 83 manifest hashes, 100 / 100 tracked
  files, clean tree); fast suite 101 passed, 6 skipped; evidence v0.4.3, full run, 37 / 37, produced by
  the committed code (fingerprint match).
- **U1's force path:** the key never touches the hood behind it; the land and channel carry its
  moment; the hood stands at rest without pad friction; the gate's weakest direction is the true one;
  frictionless-pad bound reproduced exactly; failure beyond the limit bounded.
- **Free-play bound:** reproduced with an all-faces mesh model (with the V5 caveat).
- **Band on the taper, head and hole above the roof** in every case of my estimate, taper coverage,
  pull-out estimate, assembly/removal paths (the project's walk, re-run), RIG/COMMISSIONING criteria present.
- **Crank model:** hood axial play included; direction refinement adequate for the global minimum;
  least play 0.194° at nine phases.
- **Band seat:** taller pads without changing the groove fit; joints and margins as stated.
- **U4/U5/U6/U8** as listed; **checkpoint** cannot mix code or settings and changes no result.
- **Visual intent** *(opinion)*: unchanged slatted blue-to-purple band on a dark round plinth.

## 6. Not checked or not checkable

- Full `validate`, `render`, `pytest --runslow` (excluded); renders were not regenerated (only
  their provenance and two images were inspected).
- The full-cycle and tolerance sweeps (except one tolerance case), the rig sweep, the surface and housing
  gates and the segment-play bisection were not re-run (their results read). Recomputed: the carried-over
  stages (solids, bearer, nominal mesh), hood_seat, one mesh case, one tolerance sweep and the assembly
  paths.
- Elastic and creep behaviour of the key, land and band: my statics are rigid-body with friction; the
  stroke uses the author's assumed compliances and E; bridge sag of the band is not modelled.
- Friction states: like the project's, my LP picks the best friction distribution, so its limits are
  upper bounds for a given preload; the frictionless-pad case bounds them from below as far as the
  pads are concerned (it still uses the key's friction, which the wedge needs anyway).
- Slicing, toolpaths, bridge quality, the 0.28 mm pads' printed shape: no slicer.
- Dynamics (impacts, stick-slip, wedge loosening under vibration), tooth strength, real friction,
  fits and print accuracy. Physical data: none exists.

## 7. Verdict on the release label

**At `0e5e1eb` the label PRINT-READY PROVISIONAL is justified** ("printable files, BOM, guides and
digital evidence complete; every fit an assumed value; never printed"):

- *printable files and BOM:* every part rebuilds byte-for-byte, re-imports as a valid solid, prints
  without support by the project's measures, and parts = BOM = manifest (37);
- *digital evidence:* complete, current and reproducible; the gate that the fourth review found
  unsupported (hood seat) now rests on a complete model, which I reproduced independently, and holds
  with margin; the crank model covers the hood's axial play and the refined directions;
- *guides:* complete; they carry the v0.4.3 figures, with the exceptions V1–V3, which concern the
  key's expected head height, its correction and one bound, not how to print or assemble.

None of V1–V7 is CRITICAL or MAJOR in my judgement: each leaves the mechanism's function, the
printability and the gated requirements standing *(opinion, on the analysis above)*. The
fourth review's two §7 conditions are met.

**Do before the sector rig's key test is used as a pass/fail gate** (small changes):
1. V1: add the tail tip-back and the back-wall offset to `key_stroke`, evaluate it over the whole
   friction range, and set the rig's head-height pass band from that spread (about 2–7.6 mm with
   scatter) or make the reading a record rather than a pass criterion;
2. V2: give the key a thickness offset that acts on its tail and taper (and widen the channel with it,
   tied to `Fits`), and correct COMMISSIONING, its fault table and ASSEMBLY's troubleshooting.

**As convenient:** V3 (the arm couple in `_load_vec`; restate the frictionless-pad bound and the
test's assertion), V4 (a second re-push, and a rig check at 4–5 N rearwards and up), V5 (state the
free-play bound's sensitivity), V6 (delete or regenerate `crank_directions.json`; prune reports), V7
(refine from the LP's vertices in both families), U7's pad length.

**What would take the label back to DIGITAL PROTOTYPE:** a corrected model in which the hood holds less
than 4 N with friction at μ 0.2–0.4, or in which the head, the pull hole or the end of the taper
reaches the roof or the band within the expected stroke; a stale or irreproducible evidence set after
further changes; or rig results that contradict the models (the hood moving under ~4 N, the key
bottoming out or binding in its channel, a segment that will not seat).

**What PHYSICALLY VERIFIED needs:** the coupons measured and `config.Fits` updated; the sector rig
passing its checks (drive both ways, rotor on the bearer, key head height recorded and the key pulled
and refitted, hood still under a push in the weak direction, segment seat and joints); then the full
build commissioned per `COMMISSIONING.md`. Nothing in this repository is a physical result yet.

## Appendix: scripts and logs

All in `/tmp/claude-0/-home-user-Mobius-print/43a4f97b-24ab-5e27-ad05-56280c1e8988/scratchpad/review6/`,
run as `/home/user/Mobius_print/.venv/bin/python rr.py <script> [args]`; logs in `logs/`.

| Script | What it does | Log / output |
|---|---|---|
| `rr.py`, `spawn_test.py` | clone-only import runner; spawned workers check | header of every log |
| `hash_compare.py` | SHA-256 of the rebuilt files vs manifests and HEAD | `hash_compare.log` |
| `fp_check.py`, `ck_unit.py`, `ck_recompute.py` | checkpoint fingerprint vs the report; unit checks; fresh recomputation of carried-over stages and cases | `fp_check.log`, `ck_unit.log`, `ck_recompute_{a,b,c,d}.log`, `ck_recompute_*.json` |
| `geom6.py` | tower, key, hood numbers; `key_push`, `key_stroke` | `geom6.log` |
| `hood_contacts6.py` | which hood/key faces touch, gaps elsewhere (FCL) | `hood_contacts6.{log,json}` |
| `hood_lp6.py` | independent hood/key statics from measured contacts; load variants; preload sensitivity (the logged run predates the second arm sense now in the script: its couple rows are for the arm along the force's radial part) | `hood_lp6_quick.{log,json}` |
| `knob_dense6.py` | project's model: dense direction search; with the arm couple | `knob_dense6.{log,json}` |
| `hood_kin6.py` | free play without preload from all mesh probes (`--zero-offsets`) | `hood_kin6*.{log,json}` |
| `key_stroke6.py`, `key_t_remedy.py` | stroke with the drawn gaps, over μ and E; effect of `crank.key_t` +0.1 | `key_stroke6.log`, `key_t_remedy.log` |
| `bearing_walls6.py`, `key_side_gap.py` | material behind every bearing face; the key-side 'gap' artefact | `bearing_walls6.log`, `key_side_gap.log` |
| `crank_lp6.py`, `crank_more6.py` | crank extremes every 5° (LP); extra exact mesh cases | `crank_lp6.{log,json}`, `crank_more6_*.{log,json}` |
| `step_check6.py` | STEP re-import, assembly names/colours/placements, canonicaliser, export order | `step_check6.{log,json}` |
| `dbg_near.py` | FCL nearest-point convention check | console |
