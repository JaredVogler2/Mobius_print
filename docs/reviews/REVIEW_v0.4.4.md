# OUROBOROS v0.4.4: focused independent re-review (stage 08, sixth pass)

- **Reviewed:** commit `e6bbac483d8465592f6e7c336090fa3b27adb997` ("v0.4.4: documents regenerated from the
  validation; knob directions with the crank arm"), branch `claude/serene-lamport-nd7nyd`, cloned to
  `/tmp/claude-0/-home-user-Mobius-print/43a4f97b-24ab-5e27-ad05-56280c1e8988/scratchpad/review7/clone`
  (detached HEAD, push URL set to `no-push`). The original repository was not touched; nothing was pushed.
- **Scripts and logs:** `.../scratchpad/review7/` (scripts) and `.../review7/logs/` (outputs). Every Python run
  went through `.../review7/rr.py` (the fifth reviewer's runner, copied unchanged: it strips
  `/home/user/Mobius_print/src` from `sys.path`, puts the clone's `src` first, asserts
  `ouroboros.__path__ == [<clone>/src/ouroboros]` and prints it at the top of every log; scripts call
  `rr.rr_check()` again after import).
- **Scope:** a focused review of the v0.4.4 changes (D62) and their consequences, digital only; nothing has
  been printed. *(analysis)* marks model-based conclusions, *(opinion)* judgement; nothing here is a physical
  measurement. `docs/FINAL_REPORT.md`, `docs/STATUS.md` and the README status section were read as the
  author's claims, not used as evidence. The author's `pytest --runslow` ran on the same machine throughout
  (load 15–23 on 4 cores); I did not run `pytest --runslow` or the full `validate`.

## Verdict in one paragraph

**PRINT-READY PROVISIONAL carries over to v0.4.4.** The release rebuilds byte for byte, the fast suite
passes, and the committed evidence (37/37) was produced by exactly the committed code (checkpoint
fingerprint; `hood_seat` and a refined mesh case recomputed without the checkpoint are identical). V2, V3,
V4, V5, V6 and V7 are closed on evidence I reproduced: `crank.key_fit` thickens the printed key from its
taper up and nowhere else and moves its final position 1.2 mm per 0.1 mm; the axial knob force's couple has
the right sign and size and is filtered correctly; the knob refinement finds the weakest (direction, arm)
combination to within 0.2 %; the free-play bound is stated with the offsets open and is conservative against
my all-faces model; one stale report is gone and every report is versioned; the full-float family's
least play (0.269°) is now in the gate, and the one vertex region it still skips gives the same 0.269°
(`dir_305_out`, exact). V1 is improved but not finished, and one older premise turns out to be false
under load: **the preloaded key bends far enough to lean back on the hood's slot at the roof** in the
low-friction half of the model's own range (W1), so "the key never leans on the hood" holds only for the
drawn, unloaded geometry; and the stroke estimate takes the band force at first touch although it takes the
lever at the final depth (W2). I put both back into the project's own models and into my independent one: the hood still holds about
6.8 N or more in its weakest direction at every friction (requirement 4.03 N) and still stands at rest without pad
friction (μ ≤ 0.03), and in every variant the head and the pull hole end above the roof with the taper on
the band, so none of the fifth review's §7 conditions is met *(analysis)*. But the head-height
prediction behind the rig's pass band (4–10 mm) depends on which of those states is real: 5.4–9.5 mm if
the key leans on the hood, 2.8–9.5 mm if it bends freely. W1 and W2 (and a reversed sentence in the owner
documents, W3) should be settled before the rig's key test is used as a pass/fail gate. No finding is
CRITICAL or MAJOR in my judgement.

---

## 1. Reproduction log

Machine: 4 cores, shared, Python 3.12.3 from the original venv (cadquery 2.8.0, OCP 7.9.3.1.1, numpy 2.5.5,
scipy 1.18.1, trimesh 5.2.2, python-fcl 0.7.0.11, vtk 9.6.2).

| # | Command (in the clone, through `rr.py`) | Result | Wall time |
|---|---|---|---|
| 1 | `git clone …; git checkout e6bbac4…; git remote set-url --push origin no-push` | detached HEAD at `e6bbac4` | – |
| 2 | `rr.py -m ouroboros.cli build` | exit 0, "parts with problems: none", nothing pruned (`logs/build.log`) | 2 m 32 s |
| 3 | `hash_compare.py` + file list before/after + `git status` | **83 / 83 manifest SHA-256 identical, STL and STEP** (release, rig-only, rig production list, coupons); **99 / 99 tracked files under `output/` and `calibration/` byte-identical to HEAD** (37 STEP, 35 STL, manifests, BOM, plates, 3 reports, renders); same file list before and after; `git status` clean (`logs/hash_compare.log`, `logs/files_*_build.txt`) | – |
| 4 | `rr.py -m pytest -q -p no:cacheprovider -rs` | **exit 0: 105 passed, 6 skipped (slow), 0 failed** (the four new v0.4.4 tests included) (`logs/pytest_fast.log`) | 6 m 24 s |
| 5 | `fp_check.py`: `checkpoint.fingerprint(CFG, "quick=False")` of the clone | **`440308a2601f5ef5`, identical to `validation.json`**; `checkpoint.py` unchanged since the fifth review's unit checks (`logs/fp_check.log`) | – |
| 6 | `ck_recompute7.py hood_seat` (no checkpoint open) | **0 differences** from `validation.json` (every number to 1e-9 relative) (`logs/ck_recompute7_a.log`) | 3 m 31 s |
| 7 | `MESH_CASES=dir_315_out ck_recompute7.py mesh_case` (a refinement case new in v0.4.4) | **0 differences** from `validation.json` (every number to 1e-9 relative) (`logs/ck_recompute7_b.log`) | 10 m 17 s |
| 8 | `scripts/hood_free_play.py` re-run | `output/reports/hood_free_play.json` rewritten byte-identical (`git diff` empty) (`logs/hood_free_play_rerun.log`) | – |
| 9 | `step_check7.py`: re-import of the changed STEP files | crank_cap, key_hood, stand: one valid solid each, volume equal to the CAD's, bounding box within 5e-13 mm, centroid within 5e-8 mm, PRODUCT named after the part (`logs/step_check7.log`) | – |
| 10 | full `validate`, `render`, `pytest --runslow` | not run (excluded by the brief) | – |

**What changed in the release files since `0e5e1eb`, and why** (manifest comparison): only `crank_cap`
(the band 0.15 mm lower and its face on the new taper position), `key_hood` (69.08 → 71.43 mm, 1,683.7 →
1,733.1 mm³), `stand` (the channel 2.35 mm deeper and the slot's channel top 0.2 mm lower: −53.8 mm³) and
`rig_stand` (the same tower), plus the two assembly STEPs, both manifests, BOM (key 2.15 g), `plates.json/png`
(two 71.43 mm keys), 16 render files and `fig_tower_section.png`, and the reports. Every other part's hashes are unchanged. All of
it follows from D62's geometry change and the version/label.

**State of the committed evidence:**
- `output/reports/validation.json`: `"version": "0.4.4"`, `"quick": false`, **37 / 37** verdict checks
  true, assembled from two runs (10,471 s in all, the second 3,496 s) with `bearer`, `mesh`, `solids` and 40
  cases carried over. The fingerprint match (row 5) proves both runs ran the committed code and settings; the
  last source change (`5e9cfc1`, 20:18) precedes the evidence commit (`aada9d5`, 23:08). Recomputed without
  the checkpoint: rows 6–7.
- `docs/VALIDATION_RESULTS.md` agrees with the JSON (spot-checked: hood-seat table with the crank-arm column,
  stroke line, refinement line, worst mesh case).
- `output/reports/hood_free_play.json` (v0.4.4, both offset states; reproduced, row 8) and
  `knob_directions.json` (v0.4.4; its result reproduced by a denser search, §4.4). `crank_directions.json`
  (v0.4.2) is deleted.
- Renders and `fig_tower_section.png` were regenerated at `02d18dd`, after the last geometry change
  (`5e9cfc1`); later commits do not touch `src`. The figure shows the 71 mm key, its tail in the channel down
  to z ≈ 4.4, the head well above the roof and the hood's slot 1.5 mm behind the key. `view_hero.png` is
  unchanged in character *(opinion: same likeness to the owner's reference picture; the key's head stands
  2 mm higher than in v0.4.3)*.
- `config.version` 0.4.4; `release_label` "PRINT-READY PROVISIONAL" (set by the author on the fifth review).

---

## 2. Status of the fifth review's findings (V1–V7)

| ID | v0.4.3 finding | Status at `e6bbac4` | Reviewer's evidence |
|---|---|---|---|
| V1 | stroke estimate omitted the drawn gaps and used one band force; budget overrun; rig pass band narrower than the model's spread | **Partly closed** *(analysis)* | `key_stroke` now closes the band and back-wall offsets (0.02 + 0.02), the pads' (0.02·√2) and the tip-back through `Fits.snug` (seen at the band, lever at the final depth), over μ 0.2–0.4 and E 2.5–3.5 GPa; budget 9.5 mm, taper starting 0.5 mm below the band (covers it to 10.5 mm), channel reached at 10.0 mm, key 71.43 mm. I reproduce its numbers exactly (travel 3.90–7.26 mm, deepest 8.46, head 4.04–9.80 with scatter, hole centre 2.74–8.50; `logs/stroke7.log` (a)). Not complete: (i) after the key moves back 0.02 onto the back wall the tail has `Fits.snug` + 0.02 to close, not `Fits.snug` (+0.12 mm of travel); (ii) the band force still comes from `key_push` at first touch (tail lever 12.0 mm) although the key ends 4–8.5 mm deeper; at the final depth the same 30 N push gives 10–17 % more band force (W2); (iii) the free-bending key it assumes would lean on the hood at the roof (W1). Corrected, the deepest free-key stroke is 9.5–9.7 mm (budget 9.5), 7.1 mm if the roof contact is included; the head and the pull hole stay above the roof and the taper on the band in every variant (§4.2). The pass bands (RIG, COMMISSIONING, `measurements.yaml`: 4–10 mm) are the author's spread rounded outwards by 0.04 / 0.2 mm, with no allowance for these corrections |
| V2 | `crank.key_t` did not change the key where it bears; tail clearance not tied to `Fits` | **Closed** *(analysis)* | CAD sections of keys built with `key_fit` 0, ±0.1 (`keyfit7.py`): the tail identical to local height 16.0, a 2 mm run-in to ±0.1 at 18.0 (the taper's start), exactly ±0.1 over the taper and the body; length unchanged (71.43); every stand/hood input of `key_geom` identical. Slid down the default band face, the +0.1 key's taper bears where the default key's would 1.2 mm lower, so its final (taper-borne) position is 1.2 mm higher; −0.1: 1.2 mm lower. (The +0.1 key's run-in, 1:20 against the band's 1:12, touches the band's lower edge first, 0.3 mm earlier; after ~1 mm of travel the band is wholly on the taper, so the final state is unaffected.) The channel clearance is `kg["tail_clear"] = Fits.snug`. COMMISSIONING (text and fault table), ASSEMBLY troubleshooting and RIG use `crank.key_fit` ±0.1. Residuals: W5 |
| V3 | axial knob force applied without its couple about the crank arm | **Closed** *(analysis)* | `_load_vec`: couple r·F_x/(x_jn − x_sp) along the arm, +at the spigot, −at the journal; I derived the same from the shaft's moment balance (sign and magnitude, §4.4). The stand-arc filter acts on the summed load at each bearing (correct: the shaft presses on one half or the other with the resultant). Limits reproduced: 8.64 / 7.48 / 7.14 N at μ 0.2 / 0.3 / 0.4, frictionless pads 6.13 / 4.80 / 4.11 N (`hood_roof7.py` R = 0). Weakest combination: my 3-D search (500 directions × arm every 15°, local grids) gives 6.8653 N at (21.6°, 16.6°, arm 202°) against `knob_directions.json`'s 6.8661 N, and 3.8708 N (frictionless pads) against 3.8773 N (`logs/knob_dense7.log`): found to 0.2 %. Independent model (the fifth review's LP on contacts measured on the v0.4.4 meshes, own key push): 8.66 N at μ 0.2 and 7.84 N at μ 0.4 with the couple (higher than the project's with friction, as before: measured step strips, 16-sided pyramids), frictionless pads 5.77 / 3.874 N against the project's 5.78 / 3.871 N (this geometry-only bound agrees to 0.2 %) (`logs/hood_lp7.log`). The documents now say the frictionless-pad bound (3.88 N) is just under the requirement, and the test asserts > 0.75 × required |
| V4 | margin proportional to a relaxing preload; rig check at ~3 N | **Closed** | RIG and COMMISSIONING press the knob with about 0.5 kg (4.9 N, 1.2 × the requirement) rearwards and up; the key is re-pushed after a week and after a month; COMMISSIONING and MECHANISM say the clamp is proportional to the push. (Wording: W6) |
| V5 | free-play bound sensitive to the CAD offsets | **Closed** *(analysis)* | `hood_free_play.py` reports both states (closed 0.32 / 0.034 mm into the mesh; open 0.64 / 0.089), reproduced. My all-faces mesh model on v0.4.4 (`hood_kin7.py`): closed 0.21 / 0.007 (0.29 / 0.025 at the fifth review's 0.8 mm probe spacing), open 0.35 / 0.027 (0.42 / 0.045). The author's figure is the larger because its corner-point contact set is a subset of the real faces (it is not the key's no-rise constraint: with my band-corner constraint the simple model gives 0.67, `free_play_variants7.py`), so it is the conservative bound; the mesh model is closer to the rigid truth. The bearer argument holds *(opinion)*: the into-mesh components (≤ 0.09 mm) are well inside the mesh check's `crank_up` extreme (0.31 mm towards the ring, 0.70° play kept) |
| V6 | stale `crank_directions.json`; reports not versioned | **Closed** | deleted; `version` in all three reports; `test_reports_carry_the_version_of_the_evidence` |
| V7 | refinement missed the full-float family's minimum | **Closed in effect** *(analysis)* | ±15° round the two least-play sampled directions per family (free 300°, 330°; full float 0°, 330°): 22 cases; `dir_315/320/325_out` give 0.269°. My LP survey at 1° (`crank_lp7.py`) shows one full-float vertex region the gate still skips (directions 301–313_out, poses 303.8–309.9°); my exact case there, `dir_305_out` (3 phases, envelope), gives **0.269°**, no interference, tip 0.282 mm, notch 0.788, catcher 0.474 (`logs/crank_more7_305out.log`), the same as the fifth review's `dir_310_out`. So the family's least play is 0.269° and the gate has it; six more phases at `dir_305` (between the gate's nine) also give 0.1938° at least. The free family's vertices in 285–345° are gated cases; the stretch 270–285° runs from `yaw_minus` (0.3125°) to `dir_285` (0.244°), where v0.4.3's identical `dir_275` / `dir_280` gave 0.2625° / 0.25° (every case common to both validations has the same play). The global least play stays 0.194° (`dir_305`, nine phases) |

---

## 3. New findings

| ID | Sev. | Statement | Evidence | Script | Suggested fix |
|---|---|---|---|---|---|
| **W1** | MINOR *(analysis)* | **The preloaded key leans back on the hood's slot at the roof in the low-friction half of the model's range: D60's "the key never leans on the hood" holds only for the drawn, unloaded key.** The key bends between the land and the channel under the band force (this bending is most of the project's own stroke); above the band it is unloaded and straight, so its back carries the slope at the band 35.9 mm up to the roof, where the hood's slot back wall stands 1.5 mm behind it (1.47 mm after the hood's 0.028 mm seat travel; measured on the CAD: hood material behind the slot at every height from z 27 to the roof, 3.85 mm deep). The model has no such contact | Lower bound from the project's own stroke model: wherever its travel exceeds ~5.3 mm (μ 0.2 at both E, μ 0.3 at E 2.5) the key's back must reach the hood at the roof (§4.1). FE beam on the CAD profile: the free key moves 1.6–2.5 mm rearwards at the roof at μ 0.2 depending on the supports (2.2–2.9 mm with the band force at the final depth, project's supports), so the hood takes **up to 2.4 N (3.0 N)** at the top edge of its slot, about 30 % of the key's moment about the land; up to 0.9 N (1.3 N) at μ 0.3; ≤ 0.1 N (0.4 N) at μ 0.4. Added to the project's own LP: μ 0.2 knob limit 8.64 → 7.16 N (refined direction 8.44 → 7.02), frictionless pads 6.13 → 4.83 N, rest μ 0.022 → 0.025 (R 2.5 N); the weakest case (μ 0.4) barely changes; even 2.5 N at μ 0.4 leaves 5.17 N. With each case's own band and contact force the weakest limit is 6.79 N (frictionless pads ≥ 4.06 N); my independent LP gives the same picture (μ 0.2: 8.66 → 7.21 N with 2.5 N). The gate holds. The contact also shortens the stroke (μ 0.2, E 2.5: 7.1 → 5.6 mm). Present in v0.4.3 as well (missed by the fifth review) | `key_beam7.py`, `key_beam7c.py`, `hood_roof7.py`, `channel7.py`, `hood_lp7.py` | Decide which state is intended. Either let the key bend freely (KEY_ROOF_GAP about 3 mm, or relieve the hood's slot back wall above the band) and then re-check the stroke budget (W2 bites), or stiffen the key's tail section, or keep the contact and put it in `hoodkey` (statics and stroke). Correct MECHANISM/D60/ASSEMBLY wording either way |
| **W2** | MINOR *(analysis; estimate)* | **V1's stroke estimate takes the lever at the final depth for the key's bending but the band force at first touch.** `key_push` uses the tail 12.0 mm below the land; at the end of the stroke it is 16–20.5 mm below, the tail and land reactions per newton of band force are smaller, and the same 30 N push gives 10–17 % more band force. Also missing: the back wall's 0.02 mm seen through the tip-back (V1 (i)) | Band force at the final depth: 45.5–47.1 / 31.3–32.0 / 23.9–24.4 N at μ 0.2 / 0.3 / 0.4 (against 40.1 / 28.1 / 21.8). Project formula, consistent: travel 4.27–8.53 mm, **deepest 9.73 mm against the 9.5 mm budget** (`stroke.ok` would be false: the gate as coded would read FAIL), 0.27 mm short of the taper's start reaching the channel; head 2.77–9.43 mm with scatter (below the 4 mm pass limit at low friction), the pull hole's lower edge 0.57 mm above the roof at the deepest. FE beam: deepest 9.47 mm. With W1's roof contact (which the same deflection produces) the deep cases stroke only 4.2–5.9 mm and the head ends 5.4–9.5 mm. Side effects at the final depth: key bending 28 MPa at μ 0.2 (documents 24), lock factor about 7 (≥ 8.3), pull-out 23–28 N (24–28); the knob limits rise with the band force (favourable) | `stroke7.py`, `keypush_depth7.py`, `key_beam7c.py` | evaluate `key_push` at the final depth inside `key_stroke`'s iteration; add the 0.02·a/L term; settle W1 and recompute the head range; keep the rig's head reading an action band (reprint with `key_fit`) rather than a hard gate until rig data exist |
| **W3** | MINOR | **Owner documents state the friction dependence of the head height backwards.** ASSEMBLY step 6 ("the model: 5.2–8.6 mm, more with low friction, less with high") and COMMISSIONING ("as drawn, more with low friction and less with high"): lower friction gives more band force, more travel and so a *lower* head | the project's own rows: μ 0.2 → travel 6.0–7.3 mm, head 5.2–6.5 mm; μ 0.4 → 3.9–4.5 mm, head 8.0–8.6 mm | `geom7.py` | "lower with low friction, higher with high" |
| **W4** | MINOR *(opinion)* | **The deeper channel now reaches into the corbel's sloped underside.** The channel floor (z 4.39) lies partly beyond the plinth's disc (r 83–90 mm against 86), over the corbel that carries the tower's rear corner: 4.39 mm of stand under most of the floor, 1.0 mm at its outer rear corner (v0.4.3: about 3.4) | `corbel7.py` grid; walls beside and behind the slot unchanged (behind 5.4 mm, in front ≥ 12, 1.0 mm to the pinion tray at the top, 3.4–5 mm outboard); stand printability unchanged (max reach 0.48 mm, no region over 1 mm), thin area 51.9 → 42.3 mm² | `channel7.py`, `corbel7.py` | none needed (the floor carries nothing; the tail's tip stays 1.0 mm above it at the 9.5 mm budget and 0.77 mm at my deepest free-key estimate, W2) |
| **W5** | MINOR *(analysis)* | **`key_fit` is not carried through the model.** `hoodkey.contacts()` puts the tail contact, and `_loads` the key's weight, at `z_tip` rather than `z_key`; `key_stroke` uses `head0 = KEY_STROKE + KEY_HEAD_GAP` and the default key's cover/channel margins whatever `key_fit` is. For a −0.1 key the taper's start reaches the channel 1.2 mm earlier (8.8 mm) and the taper leaves the band at 9.3 mm, both inside the 9.5 mm budget | code reading; `keyfit7.py` (first-touch positions; run-in) | `stand.key_geom`, `hoodkey.py` | use `z_key` in `contacts`/`_loads`; add `key_fit / key_taper` to `head0`, `cover_mm` and `channel_mm`; or state that a reprinted key is checked by the rig reading only (−0.1 is prescribed only after a short stroke, so the practical risk is small) |
| **W6** | MINOR | **The 0.5 kg knob check is described as the weakest direction; it is not quite.** RIG and COMMISSIONING: "towards the rear and up with about 0.5 kg (the weakest direction)". The model's weakest is rearwards and up *and 16–23° outwards along the crank* with the crank arm at 200–225° (forwards and down); a purely rearward-and-up push meets a higher limit | `knob_directions.json`, `knob_dense7.log`; ASSEMBLY's caution does say "rearwards, up and along the crank" | – | describe the direction (crank arm forwards-down, push rearwards-up and slightly outwards) or call it a check at 1.2 × the requirement |

---

## 4. Details

### 4.1 The key leans on the hood at the roof (W1) *(analysis)*

**Geometry (CAD, `geom7.py`, `channel7.py`).** Land corner z 26.892; band 33.39–37.39 (middle 35.39, a = 8.50 mm
above the land); tail tip 12.00 mm below the land at first touch (16–20.5 mm at the end of the stroke); roof
z 71.32, 35.93 mm above the band's middle and 44.43 mm above the land. The hood's slot back wall is at
y_r + 1.50 from the hood's bottom (z 26.75) to the roof, with 3.85 mm of hood behind it at every height
probed; the hood's top surface behind the slot is the roof (z 71.321). The key's back is flat; its T-head
stays above the roof in every case, so the only place the key's back can meet the hood is the top edge of
the slot's back wall.

**A lower bound from the project's own stroke model.** The project's travel s implies a closure at the band
of s/12, of which 0.02 (band offset) + 0.028 (pads) + 1e-3·F (band line) is not the key's motion; the
rest, y_band, is the key's rearward displacement at the band relative to the stand. The land carries the key
at 0.02 + 1e-3·R_land ≈ 0.09 mm. For a beam bent with curvature of one sign, the slope at the band exceeds the
chord slope from the land, so at the roof the key's back is at least
y_band + (y_band − 0.09)·35.93/8.50. This exceeds the 1.47 mm left whenever y_band > 0.354 mm, i.e. travel
> 5.3 mm: the project's own rows μ 0.2 / E 2.5 (7.26), μ 0.2 / E 3.5 (5.98) and μ 0.3 / E 2.5 (5.41). No
other assumption is needed.

**FE beam** (`key_beam7.py`, Euler–Bernoulli on the key's CAD profile: 4.2 mm tail, 1:12 taper from local 18.0
to 33.0, 5.45 body; width 4.8 mm; checked against the closed form to 5 digits, `beam_sanity.py`). Supports as
the project's stroke model ("proj": the land corner and the tail's tip, each yielding 1e-3 mm/N, the back
wall 0.02 and the channel `Fits.snug` away), or with unilateral contact along the whole back wall and tail
("full", which lets the tail's contact move up the channel); the hood's slot back wall as a unilateral
contact at 1.472 mm.

| μ, E | stroke (project) | key at the roof, free: proj / full (mm) | hood takes (N): proj / full |
|---|---|---|---|
| 0.2, 2.5 GPa | 7.26 | 2.48 / 1.98 | 2.37 / 1.55 |
| 0.2, 3.5 GPa | 5.98 | 1.94 / 1.63 | 1.50 / 0.63 |
| 0.3, 2.5 GPa | 5.41 | 1.85 / 1.63 | 0.87 / 0.43 |
| 0.3, 3.5 GPa | 4.60 | 1.48 / 1.30 | 0.02 / 0 |
| 0.4, 2.5 GPa | 4.50 | 1.51 / 1.38 | 0.10 / 0 |
| 0.4, 3.5 GPa | 3.90 | 1.23 / 1.09 | 0 / 0 |

Self-consistent ("proj"; stroke from the beam's own closure; `key_beam7c.py`): with the band force at first
touch the hood takes 2.36 / 1.52 / 0.87 / 0.01 / 0.10 / 0 N in the order above; with the band force at the
final depth (W2) 3.03 / 2.17 / 1.29 / 0.42 / 0.39 / 0 N. The contact force has a 44 mm lever about the land,
so 2.4 N carries about 30 % of the band's moment there.

**Effect on the hood statics** (`hood_roof7.py`: the project's `HoodModel` unchanged, plus a frictionless
force R rearwards on the hood at the top of its slot's back wall and forwards on the key's back at the same
height):

| R | μ 0.2: knob limit (refined dir.) / frictionless pads / rest μ | μ 0.3 | μ 0.4 |
|---|---|---|---|
| 0 (as validated) | 8.64 (8.44) / 6.13 / 0.022 | 7.48 (7.31) / 4.80 / 0.022 | 7.14 (6.87) / 4.11 / 0.022 |
| 1.0 N | 8.05 (7.86) / 5.61 / 0.023 | 6.86 (6.71) / 4.28 / 0.024 | 6.45 (6.20) / 3.59 / 0.024 |
| 2.5 N | 7.16 (7.02) / 4.83 / 0.025 | 5.92 (5.82) / 3.50 / 0.027 | 5.38 (5.17) / 2.81 / 0.029 |

With each case's own band force and roof force (`hood_roof7b.py`, E 2.5 GPa, which gives the larger force):
at the first-touch band force (R = 2.36 / 0.87 / 0.10 N at μ 0.2 / 0.3 / 0.4) the knob limits at the refined
direction are 7.10 / 6.79 / 6.81 N, frictionless pads 4.90 / 4.35 / 4.06 N, rest μ 0.025 / 0.023 / 0.022; at the
final-depth band force (W2: R = 3.03 / 1.29 / 0.39 N, band 45.4 / 31.5 / 24.2 N) 7.86 / 7.42 / 7.39 N,
frictionless pads 5.38 / 4.72 / 4.38 N. The hood still stands with friction ≤ 0.03 (only the wedge's
self-locking). My independent LP agrees: with R = 2.5 N the limit at μ 0.2 falls from 8.66 to 7.21 N and the rest friction rises from 0.021 to 0.025 (`logs/hood_lp7.log`). So W1 contradicts the
narrative and the model's completeness, not the gate's conclusion. It is not new in v0.4.4: the same lower
bound gives about 1.7 mm at the roof for v0.4.3's μ 0.2 / E 2.5 case.

### 4.2 Stroke, head and pull hole (V1, W2) *(analysis; estimate)*

| variant (`stroke7.py`, `key_beam7c.py`) | travel mm | deepest (+1.2) vs budget 9.5 | head above roof, with scatter | pull-hole centre |
|---|---|---|---|---|
| (a) project's `key_stroke` as coded | 3.90–7.26 | 8.46 | 4.04–9.80 | 2.74–8.50 |
| (b) + back-wall offset through the tip-back | 4.02–7.38 | 8.58 | 3.92–9.68 | 2.62–8.38 |
| (c) (b) + band force at the final depth | 4.27–8.53 | **9.73** | **2.77**–9.43 | 1.47–8.13 |
| FE beam, band at final depth, key free | 4.24–8.27 | 9.47 | 3.03–9.46 | 1.73–8.16 |
| FE beam, band at final depth, key on the hood's roof edge (W1) | 4.24–5.89 | 7.09 | 5.41–9.46 | 4.11–8.16 |

The taper covers the band to 10.5 mm and its start reaches the channel at 10.0 mm (I checked both on the
CAD profile: `cover_mm = taper_len − 0.5 − 4.0`, `channel_mm = KEY_STROKE + 0.5`; the 45° lead above the
channel clears the taper's start by 0.6 mm at the budget, and the taper jams in the channel only at about
11.4 mm). So in every variant the head stays ≥ 2.8 mm and the pull hole's lower edge ≥ 0.57 mm above the
roof and the taper stays on the band: the §7 conditions are not met. What is not settled is the head
reading the rig will see: 5.4–9.5 mm if W1's contact is real (inside the 4–10 band), 2.8–9.5 mm if the
key bends freely (the lower end below the band). Fixing W1 by opening the roof gap would move the deep
cases to the second line and the budget would then be exhausted. The ±1.2 mm print scatter (0.1 mm at the
band) remains an assumption covering several printed surfaces at once *(opinion: optimistic but stated)*.

### 4.3 `key_fit` (V2) *(analysis)*

See the V2 row. The run-in is at local height 16–18, so at the end of any stroke in the budget it is above the
channel (it reaches the channel top only after 9.2 mm for +0.1, and is at most 4.3 mm thick against the
channel's 4.32), and for −0.1 the 4.1 mm waist passes the land at mid-stroke (bending stress +5 %). The
stand and the hood do not depend on `key_fit` (every `key_geom` input of theirs identical; the author's test
checks the same). W5 lists what the model still ignores.

### 4.4 Axial knob force and the crank arm (V3) *(analysis)*

- **Sign and magnitude.** An axial force F_x at the knob, r = 18 mm off the axis along the arm (0, cos a,
  sin a), has the moment r·F_x·(0, sin a, −cos a) about any point of the axis. Equal and opposite bearing
  loads C at x_sp and −C at x_jn balance it when C = r·F_x/(x_jn − x_sp)·(0, cos a, sin a): load on the
  spigot +C, on the journal −C, exactly `_load_vec`'s `cpl` with `sg` +1 / −1. A radial force at the knob has
  no bending couple (only a torque about the shaft, which the drive takes), so only the axial part needs it.
- **Filter.** `_on_hood` is applied to `kk·rad + sg·cpl` at each bearing. In the weakest case (u = (0.5, 0.75,
  0.433), arm 210°) the spigot's resultant points forwards-down into the stand's arc and is dropped, the
  journal's (2.23 N per N of knob force, rearwards-up) reaches the hood: the couple raises the hood's share,
  as it should.
- **Weakest combination.** §2 V3 row: the gate's sampled minimum 7.14 N, refined 6.866 N; my search 6.865 N
  (pads) and 3.871 N against 3.877 N (frictionless pads). The arm that matters is antiparallel to the force's
  radial part (200–202°), i.e. a physically consistent push towards the axis; the project's search over all
  arms is conservative (it includes knob forces with a tangential part, which would just turn the crank).
- **Independent model** (the fifth review's `hood_lp6.py` on the v0.4.4 CAD: contacts measured on the
  meshes, own key-push statics 39.3 / 27.6 / 21.4 N; `logs/hood_lp7.log`):

  | μ | no couple | with the couple | frictionless pads (no couple / couple) | with the couple and R = 2.5 N (W1) | rest μ (R = 0 / 2.5 N) |
  |---|---|---|---|---|---|
  | 0.2 | 9.38 N | 8.66 N | 6.27 / 5.77 N | 7.21 N (frictionless pads 4.55) | 0.021 / 0.025 |
  | 0.4 | 8.28 N | 7.84 N | 4.21 / 3.874 N | 6.16 N (2.65) | 0.021 / 0.029 |

  The frictionless-pad figures, which depend only on the pads' and the band's geometry, agree with the
  project's to 0.2 % (5.78 / 3.871 N); with friction mine are 3–14 % higher for the reasons the fifth review
  gave. (R = 2.5 N at μ 0.4 is far above the ≤ 0.4 N the beam gives there; it is a stress case.)

### 4.5 Free play without preload (V5) *(analysis)*

| bearing motion rear-up / into the mesh (mm) | offsets closed | offsets open |
|---|---|---|
| project (`hood_free_play.py`, corner points) | 0.32 / 0.034 | 0.64 / 0.089 |
| mine, all faces within 1 mm, probes every 0.5 mm (393,913) | 0.21 / 0.007 | 0.35 / 0.027 |
| mine, probes every 0.8 mm (158,658; the fifth review's spacing) | 0.29 / 0.025 | 0.42 / 0.045 |
| fifth review, v0.4.3, 0.8 mm | 0.31 / 0.025 | 0.48 / 0.046 |

The mesh model's bound falls as the probes get denser (more of the real faces bind), and it is below the
project's in every case; the project's contact list is a subset of the real faces, so its larger figure is a
safe upper bound, not a sign of a missing stop. The difference is not the key's no-rise constraint
(`free_play_variants7.py`: the project's model with my band-corner constraint gives 0.67 / 0.090, with both
0.64 / 0.089, with none 1.64 / 0.19). With the preload, which is the intended state, there is no free play;
the bound matters only after creep, which the re-push schedule addresses.

### 4.6 Direction refinement (V7) *(analysis)*

LP poses at 1° (`crank_lp7.py`, both families, envelope): free family vertices at poses 291.4°, 300.7–304.8°,
307.1°, 313–317°, 322–325.5°, 339.7° are all reached by gated cases (285–345); the plays rise away from the
304.8° vertex (0.194°); below 285° the poses run along the edge to `yaw_minus` (0.3125°), where v0.4.3 gated
`dir_275` and `dir_280` (0.2625°, 0.25°) on the same crank geometry. Full float: the vertex regions at 278.4° (`comb_300_out` 0.3125°), 303.8–309.9°
(directions 301–313_out, not gated), 314.8–318.2° (`dir_315/320/325_out`, 0.269°) and 345.1°
(`comb_330_out` … 0.2875°). `dir_305_out` (pose 306.4°) gives 0.269° exactly as `dir_315_out`. The
refinement's own justification ("a vertex lies within 15° of a sampled direction") is true of any direction
and does not guarantee that the two least-play samples flank the least-play vertex; here it happens not to
matter. **Phases:** `dir_305` at six more mesh phases, interleaved between the gate's nine (offsets 1, 3, 13,
15, 25 and 27 × pitch/36; `crank_more7.py dir_305@18` with two triples): plays 0.2125 / 0.2313 / 0.1938 /
0.225 / 0.225 / 0.1938°, minimum 0.1938°, the same as the gate's (`logs/crank_more7_305_phases.log`).

### 4.7 Other consequences of v0.4.4

- **Key 71.43 mm, taper 0.5 mm below the band:** the band is 0.15 mm lower (the key is thinner there by
  0.15 mm at first touch), a = 8.50 mm (was 8.65), tail lever 12.0 mm (11.65): band force +2 %, tail force −3 %.
  The band still starts 0.9 mm above the hood's bottom face over its 45° lead; at first touch all of the 4 mm
  band is on the taper (`keyfit7.py`, 401 / 401 points at the least gap). The slot above the band diverges from
  the taper line at 2.4 : 1 and below it at 45°, so no second contact appears in front as the key goes down.
  The key prints on its side, 71.43 × 8 × 4.8 mm (plates updated). The head now stands 12.5 mm above the roof
  at first touch and 4–10 mm after the push (v0.4.3: 2–7.6).
- **Channel 2.35 mm deeper** (floor z 4.39): W4. Walls unchanged in thickness; key insertion path clear over
  76.4 mm, 0.02 mm at the end (`validation.json`).
- **Thin walls and printability:** hood: a fourth small bridge-underside region (4.4 mm², reach 1.2 mm) on the
  band face, which is a bridge underside by design; max reach 2.52 mm (< 3); thin minimum 0.0087 mm at the
  pad-relief corner already explained by the fifth review. Stand: thin area 42.3 mm² (was 51.9), worst points
  on the notch/jaw edges as before. Key: nothing. Support-free.
- **Stability, mass:** 443.1 g, tip at 2.0 N on the top or 14.5 N down on the knob (unchanged).
- **The fifth review's §7 conditions:** not met (§5, §7).

### 4.8 Owner documents against the CAD and the models

Match: key 4.8 × 5.45 × 71 mm, 4.2 mm tail 8 mm into the channel at `Fits.snug`, taper 15.0 mm from 0.5 mm
below a 4 mm band, T-head 8 mm, Ø1.8 hole (RIG, MECHANISM, ASSEMBLY); band forces 22–40 N; knob limits 7.1–8.6
N, refined 6.87 / 3.88 N; head 5.2–8.6 (4.0–9.8) mm and the pass band 4–10 mm (RIG, COMMISSIONING,
`measurements.yaml`); 0.5 kg knob check; re-push after a week and a month; `key_fit` remedies; free-play
figures both ways; 37 parts = BOM = manifest; PRINT_GUIDE header (PRINT-READY PROVISIONAL, coupons first)
and key orientation. Exceptions: W3 (friction dependence reversed), W6 (the "weakest direction"), W1 (the
claim that the key never leans on the hood, in MECHANISM and ASSEMBLY), W2's side figures (24 MPa, ≥ 8.3×,
24–28 N are first-touch values). PRINT_GUIDE's fit table lists `snug` for the key's sides only; it now also
sets the tail's channel clearance (trivial).

---

## 5. Checked and found sound

- **Reproduction:** deterministic build including STEP (83 / 83 manifest hashes, 99 / 99 tracked files, clean
  tree, changed STEP files re-import with the CAD's volume); fast suite 105 passed, 6 skipped; evidence v0.4.4,
  full run, 37 / 37, produced by the committed code (fingerprint), `hood_seat` and `dir_315_out` identical
  when recomputed without the checkpoint; free-play report reproduced byte for byte.
- **V2–V7** as in §2; V1's new structure (gaps, every friction and stiffness, lever at depth, budget below the
  taper's end and the channel, head and hole checks).
- **The axial couple** (derivation, filter, magnitude) and the weakest-combination search.
- **Hood seat with W1's contact added:** about 6.8 N or more in the weakest direction at every μ with each
  case's own roof force (5.17 N even with 2.5 N applied at μ 0.4); rest μ ≤ 0.03; confirmed by my independent
  LP.
- **Head, hole and taper** above the roof / on the band in every stroke variant I could construct.
- **The deeper channel and longer key:** walls, insertion path, printability, mass, stability.
- **Visual intent** *(opinion)*: unchanged.

## 6. Not checked or not checkable

- Full `validate`, `render`, `pytest --runslow` (excluded); renders not regenerated (provenance and two images
  inspected).
- The sweeps, the tolerance cases, the surface and housing gates and the segment-play bisection were not
  re-run (results read; v0.4.4 did not touch the parts they concern except the hood, key and stand, which the
  sweep covers). Recomputed: `hood_seat`, `dir_315_out`, the free-play report; new exact cases `dir_305_out` and `dir_305` at six
  more phases.
- Phases beyond the gate's nine and my six at the worst case; a full direction-by-phase map.
- The key's and land's elastic and creep behaviour beyond the project's beam and line-compliance assumptions;
  my W1/W2 figures inherit E 2.5–3.5 GPa, 1e-3 mm/N per line and the 30 N push. The hood's and the tower's
  own structural compliance is not modelled by anyone.
- The friction at W1's roof contact (I applied it frictionless; with friction the LP could use it in the
  hood's favour); the contact's effect on the push statics (its friction would lower the band force by about
  3 %).
- Slicing, bridge quality of the band, the 0.28 mm segment pads, the narrow 18.5 mm deep channel's printed
  width: no slicer. Dynamics, real friction, fits and print accuracy: no physical data exists.

## 7. Verdict on the release label

**PRINT-READY PROVISIONAL carries over to v0.4.4 at `e6bbac4`** ("printable files, BOM, guides and digital
evidence complete; every fit an assumed value; never printed"):

- *printable files and BOM:* every part rebuilds byte for byte; the three changed parts re-import as valid
  solids; support-free by the project's measures; parts = BOM = manifest (37);
- *digital evidence:* complete, current (one version) and reproducible; the hood-seat gate holds with
  margin in the project's model and still holds when the roof contact it omits (W1) is added;
- *guides:* complete and consistent with the v0.4.4 models, with the exceptions W1, W3 and W6 (wording) and
  the head-height prediction (W2), which concern the rig's key reading, not how to print or assemble.

None of the fifth review's §7 conditions is met: no corrected model of mine has the hood holding less than
4 N with friction at μ 0.2–0.4; in none does the head, the pull hole or the end of the taper reach the roof
or the band within the expected stroke; the evidence is not stale; there are no rig results.

**Do before the sector rig's key test is used as a pass/fail gate:**
1. W1: decide whether the key may lean on the hood at the roof; either give it room (and then redo the stroke
   budget, W2) or model the contact in `hoodkey`; correct D60/MECHANISM/ASSEMBLY;
2. W2: evaluate the band force at the final depth inside `key_stroke`, add the back-wall offset term, and
   derive the head band from the resulting spread (with W1 decided); until then record the head reading
   and use the band only to choose a `key_fit` reprint;
3. W3: correct the friction wording.

**As convenient:** W5 (`key_fit` in `contacts`, `_loads`, `key_stroke`), W6 (the check's direction), W4
(nothing needed).

**What would take the label back to DIGITAL PROTOTYPE:** a corrected model in which the hood holds less than
4 N with friction at μ 0.2–0.4 (for example if W1's contact force were several times my estimate), or in
which the head, the pull hole or the end of the taper reaches the roof or the band within the expected stroke
(for example a W1 fix that opens the roof gap without re-budgeting the stroke: the free-key deepest is
already at the 9.5 mm budget and 0.3 mm short of the channel); a stale or irreproducible evidence set after
further changes; rig results that contradict the models (the hood moving under ~4 N, the key bottoming out,
jamming at its taper's start in the channel or binding in its channel, its head outside the predicted band
with no `key_fit` remedy working, a segment that will not seat).

**What PHYSICALLY VERIFIED needs:** unchanged from the fifth review: coupons measured and `config.Fits`
updated; the sector rig passing its checks (drive both ways, rotor on the bearer, key head height recorded
and the key pulled and refitted, the hood still under the 0.5 kg push, segment seat and joints); then the
full build commissioned per `COMMISSIONING.md`. Nothing in this repository is a physical result yet.

## Appendix: scripts and logs

All in `/tmp/claude-0/-home-user-Mobius-print/43a4f97b-24ab-5e27-ad05-56280c1e8988/scratchpad/review7/`, run as
`/home/user/Mobius_print/.venv/bin/python rr.py <script> [args]`; logs in `logs/`.

| Script | What it does | Log / output |
|---|---|---|
| `rr.py`, `t_iso.py` | clone-only import runner (from review6); isolation check | header of every log |
| `hash_compare.py` | SHA-256 of the rebuilt files vs manifests and HEAD | `hash_compare.log`, `build.log`, `files_*_build.txt` |
| `fp_check.py`, `ck_recompute7.py` | fingerprint vs `validation.json`; fresh recomputation (`hood_seat`; `MESH_CASES=dir_315_out … mesh_case`) | `fp_check.log`, `ck_recompute7_{a,b}.log`, `ck_recompute7_*.json` |
| `geom7.py` | tower, key, hood numbers; `key_push`, `key_stroke` | `geom7.log` |
| `stroke7.py`, `keypush_depth7.py` | stroke variants (a)–(c); key statics at the final depth | `stroke7.log`, `keypush_depth7.log` |
| `key_beam7.py`, `beam_sanity.py`, `key_beam7c.py` | FE beam of the key with unilateral contacts, the hood's slot as a contact; closed-form check; self-consistent strokes (`key_beam7b.py` was an aborted slower variant) | `key_beam7_fixed_s.log`, `key_beam7c.log` |
| `hood_roof7.py`, `hood_roof7b.py` | project's `HoodModel` plus the roof force R (fixed R; each case's own band and roof force) | `hood_roof7.{log,json}`, `hood_roof7b.log` |
| `hood_lp7.py` | independent hood/key statics from measured contacts (review6's `hood_lp6.py`), with a roof-force variant | `hood_lp7.{log,json}` |
| `knob_dense7.py`, `knob_point7.py` | 3-D search over direction and crank arm in the project's model; point checks | `knob_dense7.{log,json}`, `knob_point7.log` |
| `keyfit7.py` | `key_fit` keys from the CAD: thickness profile, first touch in the default hood | `keyfit7.log` |
| `hood_free_play.py` (project), `free_play_variants7.py`, `hood_kin7.py` | free-play bound re-run; no-rise variants; all-faces mesh model (0.5 and 0.8 mm probes, offsets open/closed) | `hood_free_play_rerun.log`, `free_play_variants7.log`, `hood_kin7*.{log,json}` |
| `crank_lp7.py`, `crank_more7.py` | crank extremes at 1° (LP); exact mesh case `dir_305_out`; `dir_305` at six more phases (`NTRIPLES=2 … dir_305@18`) | `crank_lp7.{log,json}`, `crank_more7_305out.log`, `crank_more7_dir_305_out.json`, `crank_more7_305_phases.log`, `crank_more7_dir_305at18.json` |
| `channel7.py`, `corbel7.py` | stand around and under the channel; hood behind the key | `channel7.log`, `corbel7.log` |
| `step_check7.py` | STEP re-import of the changed parts | `step_check7.log` |
