# OUROBOROS v0.4.2: independent engineering review (stage 08, fourth pass)

- **Reviewed:** commit `3859ba6ea5a1cd908d60595d8cdfcbf862c56a17` ("v0.4.2: renders and figures
  regenerated from the final CAD (D59 geometry)"), branch `claude/serene-lamport-nd7nyd`, cloned to
  `/tmp/claude-0/-home-user-Mobius-print/43a4f97b-24ab-5e27-ad05-56280c1e8988/scratchpad/review5/clone`
  (detached HEAD, push URL set to `no_push`). The original repository was not touched. While this
  review ran, the branch moved to `edcc775` ("the complete test suite passes (pytest --runslow:
  101 passed)"), which edits one line each of `docs/FINAL_REPORT.md` and `docs/STATUS.md`; not
  reviewed, and it changes no code or evidence used here.
- **Scripts and logs:** `.../scratchpad/review5/` (scripts) and `.../review5/logs/` (outputs).
  Every Python run went through `.../review5/rr.py`. It strips `/home/user/Mobius_print/src` from
  `sys.path`, puts the clone's `src` first and asserts `ouroboros.__path__ == [<clone>/src/ouroboros]`
  (printed at the top of every log). Spawned workers inherit that path (checked with
  `spawn_test.py`; `crank_more.py` asserts it again inside each worker).
- **Scope:** digital only; nothing has been printed. *(analysis)* marks model-based conclusions,
  *(opinion)* marks judgement. Nothing here is a physical measurement. `docs/FINAL_REPORT.md`,
  `docs/STATUS.md` and the README status section were not used to form the verdict. The author's
  slow suite was running on the same machine; I did not run `pytest --runslow` or the full
  `validate`.

## Verdict in one paragraph

**Keep DIGITAL PROTOTYPE at `3859ba6`.** v0.4.2 closes most of the third review: the build is now
byte-reproducible including STEP, the evidence is complete and current, the catcher (T2), the
band seat (T3) and the seating margin (T4) are fixed and I could confirm them independently, and
the crank model now covers combined poses and gates every clearance at one set of envelope poses
(T5). But T1 is closed only on the premise that **the hood key clamps the hood motionless**, and
that premise is not supported *(analysis)*:

1. **U1, MAJOR.** `statics.hood_seat` checks each seat pad's force against its friction cone but
   never writes the hood's moment equation about the crank axis. The key bears on the hood low
   (the band) and high (the roof, after it tips back), and the stand holds the key at an edge
   4.1 mm below the lowest line on which the V pads can push without friction. A complete 3D
   rigid-body friction LP of hood and key (my own, on the contact faces measured from the CAD)
   needs μ ≥ 0.11 just to stand still, and holds only **1.6 / 2.4 / 3.7 N on the knob** (worst
   direction, rearwards and 25–40° upwards; μ 0.2 / 0.3 / 0.4), against the project's own requirement
   of 4.04 N and its claimed 9.3 / 7.0 / 5.6 N. Dropping only that one equation from my LP gives
   13–22 N, so the omission is what makes the gate pass. Beyond the limit the hood and key rock
   roof-rearward about an axis behind the tower. No surface stops that within 5° (FCL on the real
   meshes; the journal then has moved 2.2 mm back and 2.5 mm up), and the motion compresses the key
   by only 0.11 mm per mm of journal travel, so wedge jamming needs 0.6–1.5 mm of journal motion
   to hold even 4 N.
2. **U2, MAJOR.** The key cannot reach the modelled clamp with its head and pull hole above the
   roof. The hood's bearing band is drawn at 1:15.5, not the key's 1:12 (the drawn contact is a
   line at the band's top edge), the key's taper ends 0.65 mm above that line, and tipping back to
   the roof plus the key's own bending need 2.8–4.1 mm of travel to build the 35–63 N band force
   (beam theory, E 2.5–3.5 GPa; more with crush). The head then stands −0.1 to +1.2 mm above the
   roof, not "about 4 mm", and the paper-clip hole is inside the hood's slot. Taking the hood off
   for service (the pinion is the designed replaceable part) will not work as documented.

Neither is CRITICAL: while the hood is still, the drive works with good margins, which I
reproduced (crank extremes exact, play ≥ 0.19° per side at the envelope, rim ≥ 0.39 mm from the
notch, seating μ ≥ 0.54). Both are fixable by changing how the key's moment is carried and
redrawing the key's stroke, then regenerating the evidence.

---

## 1. Reproduction log

Machine: 4 cores, shared (load 0.7–10 while I worked), Python 3.12 from the original venv.

| # | Command (in the clone, through `rr.py`) | Result | Wall time |
|---|---|---|---|
| 1 | `git clone … review5/clone; git checkout 3859ba6…; git remote set-url --push origin no_push` | detached HEAD at `3859ba6` | – |
| 2 | `rr.py -m ouroboros.cli build` | exit 0, "parts with problems: none" (`logs/build.log`) | 2 m 01 s |
| 3 | `hash_compare.py` + `git status` | **83 / 83 manifest SHA-256 identical, STL and STEP** (release 24 + 24, rig only 2 + 2, rig production list 13, coupons 9 + 9). **122 / 122 tracked files under `output/` and `calibration/` byte-identical to HEAD** after the rebuild (STEP, STL, manifests, BOM, plates); `git status` clean (`logs/hash_compare.log`) | – |
| 4 | `rr.py -m pytest -q -p no:cacheprovider -rs` | **exit 0: 95 passed, 6 skipped (slow), 0 failed** (`logs/pytest_fast.log`) | 5 m 08 s |
| 5 | full `validate`, `render`, `pytest --runslow` | not run (excluded by the brief) | – |

**State of the committed evidence:**
- `output/reports/validation.json`: `"version": "0.4.2"`, `"quick": false`, 6,444 s, **37 / 37**
  verdict checks true. Committed at `c1930c9` (08:15), after the last source change (`e5a3dca`,
  05:48, the HiGHS fallback); the 107-minute run fits in between.
- `docs/VALIDATION_RESULTS.md` matches the JSON.
- `output/reports/crank_directions.json` re-run on the final geometry (`b5a2ed1`).
- Renders and figures regenerated from the final CAD (`3859ba6`). `view_hero.png` shows the
  slatted blue-to-purple band on the dark round plinth; the hood key's head is visible on the
  tower.
- `pyproject.toml` and `config.version` are 0.4.2.
- Numbers I reproduced from the committed code agree with the evidence: the drawn crank
  extremes match MECHANISM.md's table exactly (±0.234 mm, ±1.21°, −0.15/+0.30 mm, 0.85°, 0.76°,
  rock ≤ 0.35°), the envelope extremes match `VALIDATION_RESULTS.md` (e.g. `comb_300` +0.660° /
  −1.686°), and `statics.key_wedge` / `hood_seat` reproduce the hood table (`geom_dump.py`,
  `hood_lp.py`).

---

## 2. Status of the prior findings

### 2a. REVIEW_v0.4.1 §7 (what would change the label)

| # | Condition | Status at `3859ba6` | Reviewer's evidence |
|---|---|---|---|
| 1 | **T2:** catcher ≈ 1.0 mm (or roller fits in the rest model, guard ≥ 0.15), print flat off the roller pins | **Met** | catcher 1.0 mm drawn; rollers sit back 0.3 + 0.15 mm (0.4 + 0.2 at the envelope) in every rest pose and in the sweep (`tolerance.roller_seat`, `assembly.build(roller_seat=…)`); gated ≥ 0.3 mm at all 34 envelope poses: 0.358 mm min. Analytic check: 0.4 / cos 40° = 0.52 mm drop at the tip → 0.48 mm, matching the 0.47 mm of the straight cases. The flats are keyed: the D hole's flat and the pin's flat both face −e_t (`stand._roller_pin_hole`, `roller_pin_pose`), 90° from the radial load (rolling drag tilts it ≤ 4°); the pin can turn only ~7.6° before its flat binds. The D's flat is a floor on the right fork and a 63°-from-horizontal ceiling on the left: printable |
| 2 | **T1:** cap pin as a body or removed; combined tilt+yaw; all gates at the same envelope poses with play > 0.05°, notch ≥ 0.3, zones and housing ≥ 0.2 | **Met inside the model; the model's premise fails (U1)** | Pin replaced by the hood key; 8 tilt/yaw mixes at two floats gated, 24 more in the coverage script; zones 0.235 mm, housing 0.250 mm, notch 0.393 mm, play 0.231° at the same poses. The reachable tilt/yaw set at the envelope is a near-disc of radius 1.754–1.822° (every 5°, `crank_more.py`), so the sampled poses reach the rim of the set; but the play varies faster with direction than the sampling assumes: my exact cases at 305° / 310° / 320° give 0.194° / 0.200° / 0.219° per side, below the gated 0.231° and the coverage script's 0.219° (U9). Still about 4 × the 0.05° gate. **But the hood is held only by friction, and much more weakly than claimed (U1).** |
| 3 | **T3:** key's pull over the rib or foot flat; tilt in the segment gate | **Met** | pads at the joint end, rib 9.5 mm away, pull 0.7 mm from the pads (rib 7.4 %, pads 92.6 % of it); tilt about the pads gated (touch 0.79° ≥ 2 × 0.30°); joints open in the alternating tilt sweep (0.29 mm). My LP: the segment's weight never lifts a pad or the rib at any rotor angle for a key pull ≥ 2.1 N (μ 0.3); at 10 N the rib keeps ≥ 0.84 N (`segment_seat.py`). Print tolerance caveat: U7 |
| 4 | **T4:** profile friction, margin restored or claim reworded | **Met** | worst critical μ 0.539 (project). My independent LP: 0.572 with the project's drag factor and two points per flank, 0.694–0.735 with drag from each roller's own load (pin on the radial resultant, thrust on the axial resultant); same worst case (CoM +2.5 mm, tooth friction +, CW) (`seating_lp.py`) |
| 5 | MINOR T5–T10 | T5, T7, T10 met; T6 mitigated; T8 mostly met; T9 improved | below |

### 2b. T1–T10

| ID | v0.4.1 statement | Status | Evidence |
|---|---|---|---|
| T1 | crank model incomplete (pin tilt, flats, combined poses, gates at the envelope) | **Not closed** | everything asked for is done for the crank train; the hood that replaced the pin is assumed fixed, and its statics model is incomplete (U1). Hood axial position not located (U3, minor) |
| T2 | catcher margin with the rollers in their fits | **Closed** | §2a row 1 |
| T3 | key tips the segments about their rib | **Closed** | §2a row 3; U7 for print tolerance |
| T4 | seating margin at the target | **Closed** | §2a row 4 |
| T5 | zone and housing gates at other poses | **Closed** | `cli.validate` runs `surface_clearances` and `housing_clearances` at `crank_cases(margin=−0.05)` with the rollers back (envelope) |
| T6 | lip contact one layer tall | **Mitigated** | contact now spans print z 9.59–9.71 mm (0.12 mm); PRINT_GUIDE asks for 0.08 mm variable layers there (±0.04 mm of depth) and RIG measures play at four ring positions. Still one or two layers: a physical check |
| T7 | roller-pin service step | **Closed** | ASSEMBLY: "tip the stand forward, more than 45°, until the roller pin slides out" |
| T8 | stale numbers | **Mostly closed** | MECHANISM, PRINT_GUIDE tolerance table (hex 0.05) and the seating numbers match. Left: ARCHITECTURE §4 still gives top lands 1.26 / 0.89 mm (generated 1.24 / 0.86); PRINT_GUIDE header and COMMISSIONING still say v0.4.1 (U6) |
| T9 | tipping stability | **Improved** | stand at 40 % infill: 2.00 N at the top, 14.5 N down on the knob (was 1.63 / 11.8 N). Still a light object *(opinion)*; bumpers recommended |
| T10 | STEP colour order | **Closed** | §1 row 3 and §4.6 |

---

## 3. New findings

| ID | Sev. | Statement | Evidence | Script | Suggested fix |
|---|---|---|---|---|---|
| **U1** | **MAJOR** *(analysis)* | **The hood-seat gate passes only because its model omits the hood's moment equilibrium about the crank axis; complete, it fails the project's own requirement, and the "motionless hood" on which T1's closure rests is held by friction alone.** The key pushes the hood forward at the band (z 33–37) and, once it has tipped back the 0.6 mm `KEY_SLACK`, rearward at the roof (z 71.3). The stand holds the key only at the edge behind it (z 28.47). So hood and key together must be balanced by V-pad reactions whose resultant passes through that edge. Without friction the lowest such line is z 32.60 (the pads' faces run from the blunted wedge tip y 41.74 to the rear y 62.55), 4.1 mm too high. `hood_seat` uses the lever rule along x in y and z and per-pad friction cones, with no M_x | Contact faces measured on the CAD (`hood_contacts.py`): the two pads exactly as claimed (cheek x 49.77–52.96, outer x 75.38–77.54, full contact on both faces), 0.5 mm elsewhere. **3D rigid LP, hood and key, friction pyramids on every face, band normal force fixed at the preload from `key_wedge`:** at rest equilibrium needs **μ ≥ 0.109** (key and pads); with frictionless pads it does not exist. **Largest knob force, worst direction (25–40° above straight rearward):** drawn band 1.62 / 2.44 / 3.72 N, intended full band 1.80 / 2.71 / 4.12 N at μ 0.2 / 0.3 / 0.4. Project: 9.31 / 6.96 / 5.62 N; required 4.04 N. Straight rearward 2.1–4.6 N, straight forward 4.0–8.9 N, up 5.3–19 N. **Control:** the same LP without the hood's M_x row gives 12.8–22.3 N (and frictionless pads become feasible). **Free mode as drawn (no preload, key's 0.6 mm roof gap open):** kinematic LP on 351,504 mesh probes (key self-locked against sliding up): hood and key rock roof-rearward about an axis near y 72.7, z 29.2 (10 mm behind the tower), the key pivoting on the edge, up to the 0.12 rad bound I imposed; finite rotation (FCL): no hood–stand, key–stand or hood–key contact up to 5°; the journal moves (0.43, 0.52) mm per degree, mostly along the pitch line, 0.067 mm/° towards the ring; the hood also has ~0.9° of yaw. **With preload, wedge jamming does not rescue it:** at the limit the collapse mechanism (LP duals) moves the bore rear-up, turns hood and key roof-rearward about an axis near y 61.2, z 23.7 (1.6° per mm of bore motion, key 1.11 × the hood's angle), lifts the hood off the jaws and compresses the band by only 0.11 mm per mm of bore motion; holding 4 / 6 / 10 N on the knob would need band forces of 73 / 110 / 183 N, which the key's bending stiffness (≈ 175–460 N/mm at the band, E 3.5 GPa) reaches only after 0.6–1.5 / 1.3–3.3 / 2.7–7.0 mm of bore motion, and at 110–183 N the key's bending stress would be ≈ 43–71 MPa. The documented checks (knob ≈ 3 N up/down and sideways, hood pushed gently rearwards) are of the order of these limits but skip the weakest direction, the knob pushed rearwards | `hood_contacts.py`, `hood_lp.py` (`--drop-hood-mx`, `--band-ge` variants), `hood_mechanism.py`, `hood_kin.py`, `hood_rock_finite.py` | Carry the key's moment in the stand, e.g. let the key's tip bear on the stand slot's front wall before it reaches the roof (tip clearance ~0.1 mm, roof gap ≥ 1.5 mm), or extend the stand behind the key to the roof; or lengthen the pads' ramp faces rearwards by ≈ 5 mm so the V can react on the edge's line. Add M_x (and axial knob loads) to `hood_seat`, and use a realistic hand force (10–20 N) rather than 10 × 0.4 N |
| **U2** | **MAJOR** *(analysis; estimate)* | **The hood key cannot reach the modelled clamp with its head and pull hole above the roof, so the hood cannot be removed as documented.** (a) `_key_slot_hood` draws the band wall as a straight line from z0 − `KEY_TRAVEL` (where the taper law is clamped at `t_tip`) to the band top: slope 1:15.5 against the key's 1:12, so the drawn contact is a line at the band's top edge (gap 0.020 mm there, 0.095 mm at the bottom; contact over 37 % of the band face). (b) The taper ends at z 37.99, 0.65 mm above that line. (c) To build the band force that the assumed 30 N push gives (34.6–62.7 N), the key must tip back 0.6 mm at the roof (0.12 mm at the band) and bend between edge and roof | Beam model on the exact key and slot geometry, simply supported at the edge and the roof, E 2.5–3.5 GPa, hood/stand/contact compliance ignored (so travel is under-estimated): **2.81–4.14 mm of travel** (stand slot allows 5.0). **Head −0.14 to +1.19 mm above the roof** (docs: "about 4 mm"); **pull-hole centre 0.8–2.1 mm below the roof**, inside the slot whose side walls stand 0.1 mm off; the key has no head to lever under. Even a rigid key needs ≈ 1.5 mm for the tip-back alone (hole centre at the roof line). The largest closure the geometry allows at full travel is 0.29 mm | `key_travel.py`, `hood_contacts.py` | Draw the band with the key's taper; extend the taper (or lower the band) so the working stroke ends well above the roof; add a head or a pull feature that stays clear of the slot, or raise `KEY_PROUD` to ≥ 8 mm; state the expected protrusion from a compliance estimate; make "pull the key" a rig test with a pass criterion |
| U3 | MINOR *(analysis)* | **The hood's axial position is not located.** It sits between its steps with `HOOD_FIT` 0.15 mm each way and is clamped wherever it happens to be; it carries ¾ of both crank end stops. The crank model fixes it at its drawn place | Crank LP with the hood's probe gaps shifted by ±0.15 mm: at +0.15 the inward float is 0.00 mm (drawn), at −0.15 the outward float 0.15 mm; `float_out_tilt_down` grows to −0.86° drawn / −1.55° envelope (from −0.76 / −1.41); other extremes unchanged. Axial friction holds the hood up to roughly 30 N (≈ 40 N on the knob) | `hood_axial.py` | Locate the hood axially (one step face at 0.02) or include ±0.15 mm in `crank_cases` |
| U4 | MINOR *(analysis / opinion)* | **The key's bearing band is a poor printed surface, and the "cosmetic" knife edges sit on bearing faces.** The hood prints on its rear face, so its key slot is a 5 mm bridge and the bearing band is the underside of that bridge (sag, strands). The hood's thinnest sliver (0.016–0.022 mm) runs along the band's lower edge, where the contact moves as the key goes down (U2). The stand's thinnest (0.005 mm) is the top edge of the upper jaw at the outer seat pad. Both parts are exempt from the thin-wall gate as "cosmetic"; R11 says they carry nothing | `validation.json` printability "worst" points mapped back through the print matrices: hood (69.5–72.2, 55.89, 33.43), stand (74.4–76.1, 53.09, 71.32) | `geom_dump.py`, inline mapping in the log of §4.7 | Put the band on a face that prints as a wall (e.g. on the stand side, or print the hood so the band is vertical); check knife edges against bearing faces before exempting them |
| U5 | MINOR | **Stale v0.4.1 cap-pin files are still in the release.** `output/release/{stl,step}/pin_cap.*` and `output/rig/{stl,step}/pin_cap.*` are tracked (last changed at `0c43410`), are in no manifest or BOM, but `scripts/package.py` zips everything under `output/release` and `output/rig` | `git ls-files output \| grep pin_cap`; 25 STL in `release/stl` for 24 manifest parts | – | delete them; let `build` clear its output folders |
| U6 | MINOR | **Stale or contradicted owner text.** PRINT_GUIDE header: "DIGITAL PROTOTYPE (v0.4.1), third independent review pending"; COMMISSIONING: "Release v0.4.1"; ARCHITECTURE top lands 1.26 / 0.89 mm. ARCHITECTURE R9 ("the wedge takes up every clearance even without preload, so the hood cannot back out"), R11, MECHANISM ("about 4 mm proud", "5.6 N"), COMMISSIONING ("29–52 N", "5.5 N") and `measurements.yaml` ("model: about 4") are contradicted by U1/U2 | grep (§4.8) | – | regenerate from the corrected models |
| U7 | MINOR *(opinion)* | **The band seat's 0.05 mm print tolerance is optimistic for the features that set it.** The seat pads are 0.13 mm bumps on a wall that is vertical in print (the inner pad 0.7 × 0.7 mm); the groove depth is in the ring's first layers. A 0.1 mm error gives 0.6° of tilt against the 0.79° touch: joints still open, but not at twice the tolerance. An inner pad that prints flush lets the segment tip ≈ 1° towards the ring centre until the foot lands | `band.pad_spans`, `PAD_Z`, `FOOT_LIFT`; segment touch tilt 0.79° | – | larger pads (≥ 1.5 mm along the ring, 0.3 mm proud), or seat the foot flat on the face; check on the rig with feeler gauges |
| U8 | MINOR | **STEP determinism depends on export order.** OCC writes a per-session counter into each part's `PRODUCT` name ("translator 7.9 N"). The build's fixed order makes it reproducible; a different order (e.g. exporting one part alone) gives different bytes | `step_check.py` [3]: `key_hood` re-exported alone ≠ committed; content identical | `step_check.py` | normalise the PRODUCT name in `canonicalize_step` |
| U9 | MINOR *(analysis)* | **The direction sampling understates the smallest mesh play.** VALIDATION.md: "the 30° sampling overstates the smallest play by about 5 %" (0.219° at 315° vs 0.231° at 300°). The minimum lies between the sampled directions | Project's own `_mesh_case` (3 phases) at my poses: **0.194° at 305°**, 0.200° at 310°, 0.219° at 320° (free float); 16 % under the gated minimum. Margin to the 0.05° gate still ≈ 4 × | `crank_more.py` | gate a finer set (5°) or search the direction for the minimum; sample more mesh phases at the worst direction |

---

## 4. Details

### 4.1 Hood statics (U1) *(analysis)*

**Geometry, measured** (`hood_contacts.py`, every hood and key face sampled and measured against
the stand and each other with FCL on 0.005 mm tessellations):
- the hood touches the stand only on the two V pads: cheek pad (bottom face on the ramp and front
  face on the jaw, x 49.77–52.96; the strip to 53.27 is lost to the cheek relief) and outer pad
  (x 75.38–77.54); both faces in full contact (0.02 mm CAD offset); 0.5 mm off elsewhere, 0.15 mm
  at the steps. The claim in D50/D58 is right as drawn;
- the pads' faces run from y 41.74 (the blunted wedge tip, `crank_cap` cuts everything ahead of
  yc − 0.8) to y 62.55 (rear, bottom face) and to the roof (front face);
- key: rear face on the stand's slot wall below the ramp edge (z 20.3–28.4 drawn), 0.6 mm from the
  hood's slot wall all the way up; front face touches the band only at its top (U2).

**Why friction is needed even at rest.** Take hood and key together. Their only supports are the
V pads (on the hood) and the stand's edge (on the key). With no other load the pad resultant must
pass through the edge (y 60.10, z 28.47). Two frictionless 45° faces give resultants through the
intersection of their normals; the lowest reachable is z = y_jaw − y_ramp + z_c = 32.60 (jaw
contact at the tip y 41.74, ramp contact at the rear y 62.55). The 4.1 mm offset times the net
clamp (29–52 N) is a 120–215 N·mm couple tipping the roof rearwards. Only friction (pads, edge,
band, roof) can supply it.

**LP** (`hood_lp.py`): 3D; pad faces as corner points (any pressure distribution), 8-sided
friction pyramids, the band (drawn top line, or the intended 4 mm band), the roof and the edge;
band normal force fixed at `key_wedge`'s value for the 30 N push (the project's own assumption: the
clamp the push leaves); weights; knob force in the y–z plane split by the project's lever rule
(−1.065 at the spigot, 2.065 at the journal), a bearing load reaching the hood only outside the
stand's 90° arc (as `hood_seat`). The LP may choose every friction force freely inside its cone,
so for a fixed clamp its limits are upper bounds; real friction states depend on the clamping
history.

| μ (key and pads) | 0.2 | 0.3 | 0.4 |
|---|---|---|---|
| band force from the 30 N push (project) | 62.7 N | 44.5 N | 34.6 N |
| project `hood_seat` knob limit | 9.31 N | 6.96 N | 5.62 N |
| my LP, drawn band, worst direction | **1.62 N** (40°) | **2.44 N** (30°) | **3.72 N** (25°) |
| my LP, intended 4 mm band | 1.80 N | 2.71 N | 4.12 N |
| my LP without the hood's M_x (control) | 20.1 N | 15.5 N | 12.8 N |
| required (10 × 0.40 N) | 4.04 N | 4.04 N | 4.04 N |

Directions are measured from straight rearward (+y) towards up (+z).

**Can wedge jamming hold it?** If the band force may rise freely above the preload, a rigid model finds equilibrium for any knob force (`hood_lp.py --band-ge`): the extra friction from a larger clamp can always outgrow the load. Whether the real seat gets there depends on how fast the failure motion compresses the key. The LP duals at the limit (μ 0.3, 30°, `hood_mechanism.py`) give that motion: the bore moves rear-up (0.85, 0.53 per mm), hood and key turn roof-rearward together (key 1.11 × the hood's angle, 1.6° per mm), the band closes by only 0.11 mm per mm of bore motion, the roof and the edge open slightly. A rigid model needs 73 / 110 / 183 N of band force to hold 4 / 6 / 10 N on the knob (preload 44.5 N). With the key's bending stiffness at the band (≈ 175–460 N/mm, beam estimate with E 3.5 GPa) that takes 0.6–1.5 / 1.3–3.3 / 2.7–7.0 mm of bore motion, and the band forces stress the key to ≈ 28 / 43 / 71 MPa in bending. So under a few newtons in the weak direction the hood visibly shifts before it jams, and near 10 N the key is overloaded.

**What happens beyond the limit** (`hood_kin.py`, `hood_rock_finite.py`). As drawn (no preload,
the key's 0.6 mm roof gap still open) and with the key self-locked against sliding up, the
linearised gap LP lets hood and key turn roof-rearward together, the key pivoting on the edge,
about an axis near (y 72.7, z 29.2), up to the bound I set. With preload the collapse mechanism
is the one above (axis near y 61.2, z 23.7, band slowly compressed). I rotated the real meshes about that axis (key about its edge at 1.1 × the angle): no
contact up to 5°, smallest gaps 0.019–0.025 mm. Per degree the journal moves 0.43 mm rearward and
0.52 mm up: almost all along the pitch line, which the free rotor follows, plus 0.067 mm/° towards
the ring, which tips the rotor towards the notch's front flank (0.39 mm left at the worst envelope
case, so ~6° of rocking). The hood's tray corner meets the stand at about 6–7° (linearised). The
mesh itself is little affected while the hood only rocks (both bearings move together), but the
crank's position then wanders, and the "hood clamped" premise of every T1 gate no longer holds.
Without preload (creep, or a key that lost it) the same LP also allows ≈ 0.9° of hood yaw, i.e.
crank yaw of the order the third review found for the pinned hood.

### 4.2 Key travel and removal (U2) *(analysis; estimate)*

`key_travel.py` pushes the drawn key down by d, finds where its taper penetrates the band (exact
`key_geom` and slot lines), subtracts the tip-back to the roof, and converts the rest into band
force with the bending compliance of the key (4.8 × 4.5 mm, simply supported at the edge and the
roof, load at the contact height).

| E | μ | band force needed | travel | head above roof | pull-hole centre |
|---|---|---|---|---|---|
| 2.5 GPa | 0.2 / 0.3 / 0.4 | 62.7 / 44.5 / 34.6 N | 4.14 / 3.50 / 3.16 mm | −0.14 / +0.50 / +0.84 mm | −2.14 / −1.50 / −1.16 mm |
| 3.5 GPa | 0.2 / 0.3 / 0.4 | same | 3.51 / 3.06 / 2.81 mm | +0.49 / +0.94 / +1.19 mm | −1.51 / −1.06 / −0.81 mm |

Hood, stand and contact compliance and crushing at the band's line contact and the stand's 45°
edge add travel. The documented fix "if the head reaches the roof, print a key 0.2 mm thicker"
moves the start 2.4 mm up and would partly recover the pull hole; it should be the default, not
the remedy.

### 4.2b The brief's hood-key questions, answered

- **Does the key really clamp the hood onto its two pads?** Geometrically yes: the pads are the
  only contacts, the 0.5 mm relief is real, the key bears on the hood and on the stand's edge
  (§4.1). But the band contact is a line, not the 4 mm band (U2), and the clamp leaves the hood in
  a moment balance that only friction keeps (U1).
- **Self-locking and strength:** self-locking by a wide margin (4.8 × at μ 0.2). Bending between
  the edge and the roof: 24 MPa (project), ≈ 28 MPa with the drawn top-line contact, under a
  sustained load; it relaxes by creep, and the band forces that wedge jamming would need at 6–10 N
  on the knob (110–183 N) would take it to 43–71 MPa (§4.1).
- **`statics.key_wedge`** (tipping back onto the roof) I reproduce exactly; it is sound as a
  model of the key alone. **`statics.hood_seat`** lacks M_x (U1).
- **Relying on static friction at the pads** *(opinion)*: not fair as the gate's basis. The
  project's own frictionless bound (3.9 N) already fails its requirement, and with M_x the seat
  needs friction even at rest. Printed PLA faces under cranking vibration and creep are a weak
  thing to stake the crank's location on.
- **Is 30 N plausible?** *(opinion)* A firm thumb push on a 4.8 × 4.5 mm head (≈ 1.4 MPa on the
  skin) or a screwdriver handle, checked on a kitchen scale as ASSEMBLY suggests: yes. But the key
  has to travel 3–4 mm to take it (U2), and an owner who stops when the head is flush gets less.
- **Is "clamped and motionless" a fair model; what freedom is left?** Knob forces: U1 (a few
  newtons rearwards). Creep: the preload falls, and with none the hood can rock by degrees and
  yaw ≈ 0.9° (§4.1). The steps along the axis: ±0.15 mm, held only by friction (≈ 30 N), not in
  the model (U3). The key's own fit: 0.1 mm across its slots; it locates nothing.
- **Assembly and removal:** the hood slides in level and the key drops in (the project's path
  walks, clearances 0.15 / 0.02 mm). Removal: U2.
- **Printability:** the key slot is a 5.04 mm bridge (reach 2.52 mm, within the 3 mm limit) whose
  underside is the bearing band (U4); the key prints on its side with the taper in the bed plane,
  fine.

### 4.3 Crank extremes (T1) *(analysis)*

- **Reproduction:** `crank_cases(margin=0)` and `(margin=−0.05)` reproduce MECHANISM.md's drawn
  table and the envelope columns of `VALIDATION_RESULTS.md` to the printed digits.
- **Coverage:** the reachable tilt/yaw radius at the envelope, every 5°, is 1.754–1.822°: a
  near-disc, so the 30° gated mixes plus the 15° coverage set sample its rim within ~4 %. The
  project's coverage numbers are consistent: smallest play 0.219° at 315°, 0.231° at 300°, 0.256°
  at 330°.
- **Extra exact cases** (project's `_mesh_case`, 3 phases, my poses):

  | pose (free float) | tilt / yaw | min play per side | mean total | tip clearance | notch | catcher | interference |
  |---|---|---|---|---|---|---|---|
  | `mix_305` | +1.024° / −1.475° | **0.194°** | 0.531° | 0.278 mm | 0.777 mm | 0.474 mm | 0 |
  | `mix_310` | +1.081° / −1.432° | 0.200° | 0.540° | 0.273 mm | 0.772 mm | 0.473 mm | 0 |
  | `mix_320` | +1.447° / −1.071° | 0.219° | 0.583° | 0.242 mm | 0.775 mm | 0.474 mm | 0 |

  So the smallest play is about 16 % below the gated minimum (0.231° at 300°), not "about 5 %" as
  VALIDATION.md says, and the 15° coverage set (0.219° at 315°) missed it; the play is not smooth
  enough in direction for 15° steps (and only three mesh phases are sampled). The margin to the
  0.05° gate is still about 4 × (U9).
- **Other freedoms:** the end float in and out increases play at the critical directions
  (`mix_315_out` 0.269° > `mix_315` 0.219°; `tilt_spigot_up_in` 0.406° > `tilt_spigot_up` 0.319°),
  and radial shifts are taken up by the rotor on the bearer, so tilt/yaw at free float is the right
  family to search. Inside the project's model I find nothing worse than ≈ 0.19° per side against
  the 0.05° gate. The model's open question is the hood (U1) and its axial position (U3).
- **HiGHS fallback** (`tolerance._linprog`, `highs_fallback.py`): at the drawn (margin 0) and
  envelope (−0.05) extremes all 84 LP calls solve with the default driver. At margin +0.06 (the
  sweep's crank cases) one call, the "smallest motion" tie-break of one case, fails in HiGHS and in
  the dual simplex (status 4) and is solved by the interior-point driver. It only picks among
  equally extreme poses; benign.

### 4.4 Rollers in their fits and the catcher (T2) *(analysis)*

`roller_seat` moves each roller 0.30 mm outwards (bore 0.20 + pin in the cheeks 0.10; 0.40 at
the envelope) and 0.15 mm rearwards (0.20), and `assembly.build(roller_seat=…)` moves rollers
and pins in the sweep. The load on each roller is radial in the rotor plane plus the rearward
axial share of the weight, so those directions are right. The tip of the rim closes on the
catcher by 0.52 mm at the envelope, matching the 0.47–0.48 mm reported in the straight cases;
the worst 0.358 mm (`crank_up`) comes from the rotor tipping. The D-keyed pins: §2a row 1.

### 4.5 Band seat (T3) *(analysis)*

- Geometry from `band.py`: pads at e_t 0.45–1.15 mm from the joint face (inner pad r 43.75–44.45,
  outer r 52.75–56.00), rib at 10.3 mm (r 44.6–55.0, 0.9 mm high, 45° flanks), pull at the tenon
  window centre, 1.5 mm. Rib share 0.7 / 9.5 = 7.4 %.
- Seat constraint: pads and rib fix z, tilt about e_r and e_t, e_t and yaw; the radial position
  is left to friction and the tenon's 0.1 mm radial fit. Fine.
- `segment_seat.py`: 12 segments, rotor angle every 10°, friction 0.3: the smallest key pull that
  keeps every contact loaded is 1.7–2.1 N; at 10 N the rib carries ≥ 0.84 N. Without friction the
  radial weight component needs the tenon (not modelled), as expected.
- Tolerance: ±0.28° yaw and ±0.30° tilt for 0.05 mm, touch at 1.34° / 0.79°. Print caveat U7.
- Interference: pads clear the face's inner chamfer and the slot's mouth chamfer by 0.15 mm by
  construction; the 12 mm foot lies inside the segment's own 30° span; the project's joint
  booleans and the alternating yaw/tilt sweeps find no contact.
- Likeness *(opinion)*: in `view_hero.png` the 1.0 mm joints read like the 1.0 mm slat seams, as
  in the owner's slatted reference picture. The joints are through-gaps and the seams 0.8 mm
  grooves, so against a bright background the joints will show light; the owner should judge it
  on the rig's three segments.

### 4.6 STEP canonicaliser (D55)

`step_check.py`:
- all 35 part STEP files (release, rig-only, coupons) re-import as one valid solid with the CAD's
  volume (relative error < 1e-6), exact bounding box (< 1e-5 mm) and centroid;
- the release assembly reads back through the XDE reader with **37 / 37** components named by
  instance (`STD-01`, `KEY-06`, …) at the right places (centroid error ≤ 9.1e-6 mm, volume ≤ 1e-6) and 5 colours;
  the rig assembly **17 / 17**. COLOUR_RGB stores the CAD values (e.g. 0.8, 0.66, 0.25);
- canonicalising a fresh export preserves the entity content (multiset of resolved entities) and
  is idempotent. Only the per-session PRODUCT counter is left (U8).

### 4.7 Printability notes

- Hood key slot: a 5.04 mm bridge (reach 2.52 mm, inside the 3 mm limit); the band is that
  bridge's underside (U4).
- Hood key: prints on its side, the 1:12 taper in the bed plane, layers along the key; its
  bending stress (24 MPa project, ≈ 28 MPa with the drawn top-line contact at μ 0.2) runs along
  the layers. That is about half of PLA+'s strength under a sustained load: creep will relax the
  clamp, as the docs say.
- Thin walls: hood 16.9 mm², stand 48.5 mm², both exempt; locations of the thinnest in U4.

### 4.7b Other v0.4.2 changes and risks

- **Tower 2.1 mm deeper:** envelope 191.6 × 172.0 × 166.8 mm, inside 195. Behind the key there
  are only 2.4 mm of stand (its edge is a 45° corner carrying the whole key reaction, a crush and
  creep site) and 1.85 mm of hood wall (the roof contact).
- **Rollers r 16 and larger forks:** flange-to-ring zones ≈ 0.30 mm at every pose (0.298 mm minimum, gate 0.2); the fork coupon
  must be reprinted, as COMMISSIONING says.
- **Stand at 40 % infill:** stability 2.00 N at the top / 14.5 N down on the knob; ≈ 197 g stand.
  Print time not estimated (no slicer).
- **Cheek-face relief (D59):** the end face now stops only inside r 9.6; the 0.3 mm recess lies on
  a face that is vertical in the stand's print, close to FDM resolution, so its depth will vary.
- **Lip contact from 62.55 at 1.45:1 (D59):** no lip overlap at any envelope pose (project); the
  zone minimum (0.235 mm) is another pair; I did not extract the lip-to-heel distance.
- **Sweep backlash centring, grooves short of the chamfer, ribs from r 44.6:** as described;
  the ring's thin-wall area is now 0.
- **HiGHS fallback:** used once, benign (§4.3).

### 4.8 Owner documents against the CAD

Match: notch 0.75 / 1.40, catcher 1.0 (≈ 0.6 with the rollers back), rollers ±40° r 16 on Ø2.5
D-keyed pins, rim 4.2 × 2.2, joints 1.0, tenon 7 × 3 in 7.2 × 3.5 at r 48.6, foot 12 mm, rib
0.9 mm, pads at the joint end, key 2.6 → 3.4 × 11, hood key 4.8 × 4.5 at 1:12 over 18 mm, pads
of the hood (cheek, outer 2 mm), lip 62.55–63.2, bearer 61.45–63.6, backlash 1.2°, end float
−0.15 / +0.30, 37 parts = BOM = manifest (24 designs) = assembly. Fork coupon carries the D hole;
COMMISSIONING asks to reprint it. Exceptions: U2 (key protrusion and removal), U5, U6.

---

## 5. Checked and found sound

- **Reproduction:** deterministic build including STEP (83 / 83 manifest hashes, 122 / 122 tracked
  files); fast suite 95 passed, 6 skipped; evidence v0.4.2, full run, 37 / 37, newer than the code.
- **Crank train model:** drawn and envelope extremes reproduced; tilt/yaw coverage adequate;
  play ≥ 0.19° per side (my extra poses; gated 0.231°), tip clearance ≥ 0.217 mm, notch ≥ 0.393 mm, catcher ≥ 0.358 mm, zones
  ≥ 0.235 mm, housing ≥ 0.250 mm, all at the same envelope poses — **as long as the hood stays
  where it is drawn**.
- **Rollers in their fits (T2)**, **D-keyed roller pins**, **band seat (T3)**, **seating (T4)**:
  §2a, §4.4–4.5.
- **Hood geometry:** pads exactly as described; 0.5 mm relief elsewhere; key slot 1 mm from the
  pinion tray; hood and key go in along their paths (the project's walks; I did not re-walk them).
- **Wedge self-locking:** with friction on both faces the 4.76° taper locks with a large factor
  (project 4.8 ×; 2μ/ tan α ≈ 4.8 at μ 0.2); the key will not be pushed out by the hood.
- **STEP files (D55)**: valid, re-importable, same geometry, names and colours.
- **D59:** the sweep centres the rotor's teeth (`cli.validate` uses `ring_lag(eye, rest)`); the
  ring's thin-wall area is now 0 (grooves end short of the chamfer); the cheek relief keeps the end
  face's stop inside r 9.6.
- **Visual intent** *(opinion)*: unchanged slatted blue-to-purple band on a dark round plinth.

## 6. Not checked or not checkable

- Full `validate`, `render`, `pytest --runslow` (excluded by the brief).
- Elastic or creep behaviour of the hood/key clamp: my hood statics is rigid-body with friction;
  U2's travel uses a beam formula with an assumed modulus.
- Exact mesh at my extra poses was run with the project's own `_mesh_case`; I did not re-implement
  the boolean mesh check this time (the third review's FCL check agreed with it within 0.04°).
- Assembly path walks, sweeps and printability scans were not re-run; I read their results.
- The lip-to-tooth-heel distance at the worst cases (D59 says ≥ 0.34 mm) is not broken out in the
  JSON; only the zone minimum (0.235 mm, a different pair) is.
- Slicing, toolpaths, bridging quality: no slicer.
- Dynamics (impacts, stick-slip), tooth strength, real friction, fits and print accuracy.
- Physical data: none exists.

## 7. Verdict on the release label

**At `3859ba6` keep DIGITAL PROTOTYPE.** The coupons may be printed now. The sector rig carries
the real tower, hood and hood key, so it would show U1 and U2 physically; printing it as a
learning piece is reasonable *(opinion)*, but its pass criteria should be fixed first (below).

**Why not PRINT-READY PROVISIONAL:** the label needs the digital evidence to support the claims.
One gated claim ("hood key holds the hood on both seat pads at 10 × the cranking force") passes
only because its model lacks an equilibrium equation; completed, it fails at every μ in the
project's range (U1). T1's closure stands on it. The assembly and service guides describe a key
position and a removal method that the geometry does not allow (U2).

**What would change it:**

1. **U1:** a key force path that the stand carries without relying on pad friction for the
   moment (or a complete hood model, with M_x and axial knob loads, that holds a realistic hand
   force of about 10–20 N in every direction at μ 0.2–0.4), regenerated evidence, and the residual
   hood freedom with no preload stated or bounded.
2. **U2:** the band drawn on the key's taper, a stroke that leaves the head and its pull feature
   above the roof after the specified push (with a compliance estimate), and RIG/COMMISSIONING
   criteria for "key proud ≥ x mm" and "key pulls out".
3. **MINOR, as convenient:** U3–U8, the remaining T8 text, T6 on the rig.

If 1 and 2 are done and the regenerated evidence shows the stated margins, I would expect the
label to be justified *(opinion)*; everything else the third review asked for is now in place.

## Appendix: scripts and logs

All in `/tmp/claude-0/-home-user-Mobius-print/43a4f97b-24ab-5e27-ad05-56280c1e8988/scratchpad/review5/`,
run as `/home/user/Mobius_print/.venv/bin/python rr.py <script> [args]`; logs in `logs/`.

| Script | What it does | Log / output |
|---|---|---|
| `rr.py` | clone-only import runner (asserts `ouroboros.__path__`) | header of every log |
| `spawn_test.py` | spawned workers import from the clone | console |
| `hash_compare.py` | SHA-256 of the rebuilt files vs manifests and HEAD | `hash_compare.log` |
| `geom_dump.py` | tower, hood, key and crank stations; `key_wedge` values | `geom_dump.log` |
| `hood_contacts.py` | which hood/key faces touch, gaps elsewhere | `hood_contacts.{log,json}` |
| `hood_lp.py` | 3D rigid friction LP of hood and key: μ at rest, knob limits; `--drop-hood-mx`, `--band-ge` variants | `hood_lp*.{log,json}` |
| `hood_mechanism.py` | collapse mechanism at the limit (LP duals), jamming demand | `hood_mechanism.log` |
| `hood_kin.py` | free motions of hood and key with no preload (mesh probes) | `hood_kin*.{log,json}` |
| `hood_rock_finite.py` | finite rocking of the real meshes, FCL distances | `hood_rock_finite.log` |
| `key_travel.py` | key travel, head and pull-hole position for the modelled clamp | `key_travel.log` |
| `hood_axial.py` | crank extremes with the hood shifted ±0.15 mm axially | `hood_axial.{log,json}` |
| `crank_more.py` | crank extremes reproduced, tilt/yaw disc, exact mesh at 305/310/320° | `crank_more.{log,json}` |
| `highs_fallback.py` | which crank LPs use the HiGHS fallback | `highs_fallback.{log,json}` |
| `seating_lp.py` | independent rotor seating LP | `seating_lp.{log,json}` |
| `segment_seat.py` | band segment seat under its own weight vs key pull | `segment_seat.{log,json}` |
| `step_check.py` | STEP re-import, assembly names/colours/placements, canonicaliser | `step_check_parts.log`, `step_check_asm.{log,json}` |
