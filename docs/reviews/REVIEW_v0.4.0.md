> **Archived review of v0.4.0** (stage 08, second independent review, 2026-11-28, of the
> snapshot commit `3391571`). Kept unchanged except that a section of notes for the
> working session was removed. Paths under `/tmp/...` refer to the reviewer's working
> copy and no longer exist. How each finding was answered: `docs/FINAL_REPORT.md`,
> "Independent review (stage 08)".

# OUROBOROS v0.4.0: independent engineering review (stage 08, second pass)

- **Reviewed:** commit `3391571` ("v0.4.0: fix the stage-08 review findings"), branch
  `claude/serene-lamport-nd7nyd`, cloned to
  `/tmp/claude-0/-home-user-Mobius-print/43a4f97b-24ab-5e27-ad05-56280c1e8988/scratchpad/review3`.
  The original repository was not modified.
- **Reviewer's scripts:** `/tmp/claude-0/-home-user-Mobius-print/43a4f97b-24ab-5e27-ad05-56280c1e8988/scratchpad/review_scripts/`.
  Each script prints its results, and most also write a `.json` or `.log` next to it. Run them from
  the clone with
  `/home/user/Mobius_print/.venv/bin/python ../review_scripts/rr.py ../review_scripts/<script>.py`.
  `rr.py` removes the original repository from `sys.path` (§1, "import isolation").
- **Logs:** `/tmp/claude-0/-home-user-Mobius-print/43a4f97b-24ab-5e27-ad05-56280c1e8988/scratchpad/r3logs/`
  and the `.log` files in `review_scripts/`.
- **Scope:** digital only; nothing was printed. *(analysis)* marks model-based predictions and
  *(opinion)* marks judgement. Neither is a test result, and nothing here is a claim about measured
  physical behaviour.
- `docs/FINAL_REPORT.md`, `docs/STATUS.md` and the README status section were ignored, as
  instructed.

## Verdict in one paragraph

**At commit `3391571`, keep DIGITAL PROTOTYPE. PRINT-READY PROVISIONAL is not yet justified,
but v0.4.0 is much closer to it.** The redesign is sound in principle and does what it set out to
do:

- **C1 is fixed.** Exact distances confirm the crank stops at −0.15 / +0.30 mm.
- **M1 is fixed within the modelled clearances.** With the ring resting on the pitch-cone bearer,
  my own mesh check keeps 0.93–1.02° of total free play in the drawn, settled, raised and end-float
  poses, and at least 0.32° under a toe-in tilt twice the project's limit.
- **M4 is fixed.**

What blocks the label:

1. **N1, MAJOR.** The digital evidence for v0.4.0 is not in the commit. The validation report,
   renders and figures are all still the v0.3.0 ones, and my `validate --quick` could not finish
   on the overloaded machine.
2. **N2, MAJOR (analysis).** The ring rests on the bearer with only 0.24–0.55 N. The release gate
   "seated both ways up to μ 0.5" passes only because tooth friction is held at 0.30 while roller
   friction is scanned to 0.50. With tooth friction 0.4 or 0.5, the project's own LP gives a
   critical μ of 0.500 and 0.441: the gate fails.
3. **N3, MAJOR (analysis).** In the settled service pose the rim runs 0.17 mm from the tower notch.
   It is 0.71 mm as drawn, and the assembly manual promises "about half a millimetre on both sides".
   Touching the notch turns the rolling support into a sliding one, which feeds N2.

M5 is only partly fixed. The 0.40 mm joints are now truly constant, but a segment still touches
its neighbour after 0.53° of yaw while its tenon allows ±1.64°.

---

## 1. Reproduction log

Machine: 4 cores. During this review it was shared with the main session's full `validate` and a
`render`, so every wall time below is inflated. Python 3.12.3 from
`/home/user/Mobius_print/.venv`.

**Import isolation.** `ouroboros` has no `__init__.py`, so it is a namespace package. The venv's
editable install (`__editable__.ouroboros-0.1.0.pth`) adds `/home/user/Mobius_print/src`.
`PYTHONPATH=src` alone gives a *merged* `ouroboros.__path__`: clone first, original second. Every
module present in both resolves to the clone, but a module that existed only in the original would
load silently from it. `review_scripts/rr.py` removes the original path and asserts
`ouroboros.__path__ == [clone/src/ouroboros]`. Every run below used it.

| # | Command (in the clone) | Result | Wall time |
|---|---|---|---|
| 1 | `git clone /home/user/Mobius_print review3 && git checkout 3391571` | OK, detached HEAD `3391571` | – |
| 2 | `rr.py -m ouroboros.cli build` | exit 0, "parts with problems: none" (`/tmp/claude-0/-home-user-Mobius-print/43a4f97b-24ab-5e27-ad05-56280c1e8988/scratchpad/r3logs/build.log`) | 2 m 30 s |
| 3 | SHA-256 of every STL against the committed manifests | **48 / 48 identical.** These are 24 release entries, 15 in `output/rig/manifest.json` (2 rig parts and 13 "production parts also needed") and 9 coupons. Raw lists: `/tmp/claude-0/-home-user-Mobius-print/43a4f97b-24ab-5e27-ad05-56280c1e8988/scratchpad/r3committed/stl_sha_committed.txt` = `/tmp/claude-0/-home-user-Mobius-print/43a4f97b-24ab-5e27-ad05-56280c1e8988/scratchpad/r3logs/stl_sha_rebuilt.txt` | – |
| 4 | STEP files | Differ from the commit only in the `FILE_NAME` timestamp line (checked: stand, pinion, track ring, hood). `BOM.csv`, `plates.json` and `plates.png` are unchanged | – |
| 5 | `rr.py -m pytest -q` | **93 collected: 89 passed, 4 skipped (slow), 0 failed** (`/tmp/claude-0/-home-user-Mobius-print/43a4f97b-24ab-5e27-ad05-56280c1e8988/scratchpad/r3logs/pytest_fast.log`) | 3 m 44 s |
| 6 | `rr.py -m ouroboros.cli validate --quick` | **Did not complete.** After 65 min (about 20 CPU-min) it was still in step 5 of about 15 ("mesh over the crank's tolerance poses"). I stopped it so as not to starve the main session's run. The steps before it ran without error (`/tmp/claude-0/-home-user-Mobius-print/43a4f97b-24ab-5e27-ad05-56280c1e8988/scratchpad/r3logs/validate_quick.log`). The same code ran in 6 min on an idle machine at v0.3.0 | > 65 min |
| 7 | `pytest --runslow`, full `validate`, `render` | not run: excluded by the instructions or by machine load | – |

Because step 6 did not finish, the project's own v0.4.0 numbers were not available to me. Those
numbers are: mesh tolerance cases, surface clearances, sweep minima, segment play, assembly paths
and the 0.12 mm printability run. The one exception is the seating LP, which I ran directly
(`statics_tooth_mu.py`). Every v0.4.0 number in this report comes from my own scripts.

**The committed digital evidence is still v0.3.0 (N1).** At `3391571` the following were not
regenerated:

- `output/reports/validation.json`: says `"version": "0.3.0"`, has no `bearer`, `statics` or
  `mesh_tolerance` keys, and describes shoes;
- `docs/VALIDATION_RESULTS.md`: "for version 0.3.0";
- every still, both MP4/GIF loops and the contact sheet in `output/renders/`;
- every figure in `docs/images/`.

`git log` dates them all to `41ace17` (v0.3.0). `ASSEMBLY.md` and `MECHANISM.md` embed these
images (`fig_tower_section.png`, `fig_drive_section.png`, `exploded*.png`) beside text about
rollers, a bearer and the new hood. The original working tree shows modified PNGs, so the main
session appears to be regenerating them.

---

## 2. Status of the prior findings

| ID | Prior statement (short) | Status at `3391571` | Evidence (reviewer's own unless stated) |
|---|---|---|---|
| **C1** | Crank slides 1.2 mm inwards; teeth jam | **Resolved** | `crank_stops.log` (written by `crank_mesh_exact.py`, step 1). Exact BRepExtrema distances; the crank group is shifted along X and the sleeve is pushed by the hub. Drawn gaps: pinion end face to cheek 0.150 mm (stand and hood halves), hub to sleeve flange 0.150, sleeve flange to tower 0.150. Inwards, the pinion meets the cheek at exactly −0.150 mm and stays in contact at −0.16 and −0.20. Outwards, hub meets sleeve at +0.15 and sleeve meets tower at +0.30. The arm (0.6 mm) and the cross pin (≥ 1.2 mm from the cheek) are not stops. With the ring on the bearer, end float leaves 0.93–1.02° of free play (`mesh_on_bearer_fcl.py`) |
| **M1** | Gravity seats the ring 0.38 mm into mesh, beyond the backlash | **Resolved within the modelled clearances; model gap N4** | *(analysis, fine meshes)* `mesh_on_bearer_fcl.py` uses my own crank extremes and my own ring follow: the ring is tipped about the roller line until the lip is 0.002 mm off the bearer. Total free play at 4 phases: drawn 0.955–0.972°, end float −0.15 / +0.30 mm 0.926–1.015°, hood settled with the crank resting in it 0.960–0.977° (ring tips −0.889°), crank pushed to the ring 0.954–0.972°, yaw ±0.25/∓0.45 mm 0.28–0.32° after centring. Toe-in tilt of 2.3–2.6° (spigot to the ring, journal into the settled hood) leaves 0.32–0.43°. The project's LP limits that tilt to 1.29°. Design backlash is 0.955°. The depth is set by the bearer |
| **M2** | Rotor climbs out of its shoes above μ ≈ 0.2 in one direction | **Mostly resolved; margin overstated (N2)** | The sliding shoes are gone. Rolling V rollers and the bearer remove the old climb-out at μ ≈ 0.2. *(analysis)* My own LP (`seating_lp_independent.py`, force check in `seating_debug.py`) keeps the rotor seated both ways for roller drag k_r ≤ 0.10, with tooth and bearer friction up to 0.5. The bearer carries only 0.548 N (0.267 W) at nominal with no drag, and 0.24 N at the worst centre of mass. It reaches zero at k_r ≈ 0.10 with tooth μ 0.5, or k_r ≈ 0.15 with tooth μ 0.3. The project's own LP fails its μ 0.5 gate when tooth friction is 0.4 or more (N2) |
| **M3** | Whole-pair exclusions hide minima | **Largely resolved; residual N5** | `analysis.classify` now excuses only roller↔ring and pinion↔ring as "contact". Their non-contact zones are measured on exact zone sub-solids (≥ 0.20 mm). Ring↔stand is measured: ≥ 1.0 mm outside `guard_region`, ≥ 0.15 inside. **Residual:** the "fit" class still pairs the *whole* pinion and *whole* sleeve with the whole stand and hood, at a 0.10 mm minimum. Example: the pinion teeth's toe sits 0.45 mm from the cheek face (0.30 with the crank pushed in). That breaks the general 1.0 / 0.5 mm criterion and is accepted silently (`fit_pair_clearance.py`) |
| **M4** | Printability blind to steep continuous overhangs | **Resolved** (facet angles) | `facet_audit_v04.py` on the exported STLs. Pinion: 0.6 mm² at 55–60° and 3.4 mm² above 60°. Its print radius grows at 45° from the collar to the heel (r 10.6 → 12.47 mm, 0.16 mm per 0.16 mm layer) and again to the tips (12.08 → 13.31). Before: 157 mm² steeper than 64°. Band segments: 0–3.0 mm² at 65–75° each (before: 83–206 mm² at 55–75° on seven segments). Stand: 4.3 mm² at 55–60°. Hood: two roof-like regions of 30–32 mm² at 65–85° with only 0.27–0.30 mm rise (slot and pin-hole crowns). The new facet screen in `printability.overhangs` is sound in method |
| **M5** | Joints tighter than the segment play; friction-only location | **Partly resolved; open** | `segment_play_fcl.py` (0.01 mm meshes, all 12 segments). Drawn joint gap: **0.400 mm at every joint** (constant gap verified; before, 0.11 mm at the inner edge). A segment turned about its tenon axis touches a fixed neighbour at **0.53°** (segments 6/7). If the neighbour turns the opposite way, they touch at **0.28° each**. The tenon fit allows **±1.64°**. A segment can therefore still close its joint within about a third of its fit play. Location against yaw still rests on the friction of the tusk key clamping the now larger 9 × 15 mm foot. `segment_play` is computed in `validate` but is **not in the verdict**. The `segments_yaw_±` sweep cases cannot see segment-to-segment contact, because band pairs share the "rotor" rigid group and are skipped |
| m1 | Interpreter not pinned | **Resolved** | `.python-version` 3.12; `requires-python >=3.11,<3.13`. `pyproject` version is still 0.3.0 (N10) |
| m2 | ASSEMBLY ring teeth-down on the table | **Resolved** | ASSEMBLY §2.1: blocks at least 6 mm thick |
| m3 | Segment service step omitted cap pin, hood, crank | **Resolved** | ASSEMBLY "Replace a segment", steps 1–3 |
| m4 | "Push the key out from the thick end" | **Resolved** | ASSEMBLY service step 5: by its thin end |
| m5 | No elephant-foot relief on production precision faces | **Resolved in CAD** | Bore countersinks on the pinion, sleeve and knob (`drive._hex_chamfer`). 0.3 mm chamfers on the crankshaft's bed edges, 0.4 mm on the tenon's long bed edges, chamfer frusta on the ring slots, roller bed edges. ASSEMBLY §0 adds deburring |
| m6 | `fig_tower_section.png` stale | **Not resolved at this commit (now all figures)** | No figure in `docs/images/` was regenerated (N1) |
| m7 | Stale or wrong statements | **Resolved** in the documents reviewed | grep finds no "60° flanks", "rear plug" plate, "key 3 high" or "plug in slot" outside the DECISIONS history. FINAL_REPORT excluded |
| m8 | Animation sampling freezes the seams | **Partly resolved; new aliasing (N9)** | Frames 120 → 126 per rotor turn (`cli.py:573`), not yet rendered. *(analysis)* MP4 at 24 fps: 0.476 slat pitch per frame, at the aliasing limit, so seam motion is ambiguous. GIF at 12 fps: 0.952 pitch per frame, so the seams appear to **crawl backwards** at 0.048 pitch per frame (`fit_pair_clearance.py`) |
| m9 | Tower sliver; cross-pin hole 0.4 mm above the bed | **Cross-pin hole resolved; tower not verified** | The spigot is 1 mm longer (cross-pin bridge 1.15 mm). The new thin-wall screen exempts `stand` and `crank_cap` from the verdict (`cli.THIN_COSMETIC`, "cut-intersection edges, no function"). I did not re-measure the tower sliver |

---

## 3. New findings

| ID | Sev. | Statement | Evidence | Script | Suggested fix |
|---|---|---|---|---|---|
| **N1** | MAJOR (process) | The v0.4.0 digital evidence is not in the release commit. `validation.json`, `VALIDATION_RESULTS.md`, every render and every figure are v0.3.0 and show the shoe rotor and old tower. The assembly and mechanism documents embed them beside text about rollers and the bearer. The README's "see it" links point to v0.3.0 renders. The label's own definition ("digital evidence complete") is not met | `git log -1 -- output/reports docs/images output/renders` → `41ace17`. `validation.json` has `"version": "0.3.0"`. My `validate --quick` did not finish (§1) | §1 | Run full `validate`, `render` and `make figures` on v0.4.0, commit them, and check the generated numbers against N2–N4 before any label change |
| **N2** | MAJOR *(analysis)* | The ring is held on the bearer by a small preload, and the seating gate depends on an inconsistent friction assumption. In service the bearer carries only 0.55 N (0.267 W) at nominal, and 0.24 N at the worst centre of mass and rotor angle. Tooth separating force and tooth friction remove it. The project's LP scans roller friction to 0.5 but fixes tooth friction (PLA on PLA, same pair) at 0.30. Once the bearer unloads, the ring rises off it towards the notch (mesh shallower, sliding at the notch), so the "rides the bearer" claim fails before any roller lift-off | **Project's own LP** (`statics.seating`, only `TOOTH_FRICTION` changed): tooth μ 0.30 → worst critical μ 0.578 (gate passes); **0.40 → 0.500 (gate fails); 0.50 → 0.441 (fails).** **Reviewer's LP:** at roller drag 0.143 (= the project's μ 0.5) and the nominal centre of mass, the CW bearer load is 0.134 N with tooth μ 0.3 and **0.000 N with tooth μ 0.5**. Over centre-of-mass ±2.5 mm and rotor angle: infeasible at k_r 0.15 with tooth μ 0.5, and at k_r 0.20 with tooth μ 0.3 (CW). Fine at k_r ≤ 0.10 | `statics_tooth_mu.py`, `seating_lp_independent.py`, `seating_debug.py` | Raise the bearer preload: move the rollers or the bearer so that more of the axial weight sits on the bearer, or add a light hold-down at the mesh. Cut roller drag: larger roller-to-pin radius ratio, dry PTFE as a requirement. Use one friction value for teeth and rollers in the gate, and include bearer traction of either sign. Measure μ on the rig (G5) before the full print |
| **N3** | MAJOR *(analysis)* | The "never touched" tower notch has a 0.17 mm service margin. The hood settles 0.43 mm down its ramp and the crank rests in it. The ring follows on the bearer (tip −0.89°), so the rim's rear flank moves towards the notch: 0.71 mm as drawn, **0.17 mm in the settled pose** with the project's 0.05 mm clearance envelope (about 0.20 mm without it; estimated, not computed). That is of the order of one printed-surface tolerance stack: rim V, notch V, lip top layer (N8), bearer radius, pin and hood fits. A touch turns the rolling bearer support into sliding on the notch, adds drag (worsening N2) and makes noise. ASSEMBLY §5 tells the builder to expect "about half a millimetre on both sides". In service the front flank has about 1.2 mm and the rear about 0.2 mm | Rim solid against the stand mesh near the notch (FCL, 0.002 / 0.01 mm). Drawn 0.712 (front flank). Service settled 0.170 (rear flank, at rotor polar ≈ 9°, the groove block's inner rear corner). Crank pushed to the ring 0.533. Toe-in tilt 0.499. End float out 0.667 | `notch_margin_fcl.py` (ring follow from `mesh_on_bearer_fcl.py`) | Make the notch asymmetric (rear-flank clearance at least 1.0 mm), or remove the hood settle (tapered or drawbore cap pin, as MECHANISM suggests). Correct ASSEMBLY §5. Add a guard minimum (≥ 0.3 mm) in the settled pose to the verdict |
| **N4** | MINOR *(analysis, model gap; could be MAJOR)* | `crank_cases` moves the pinion, shaft and sleeve as one rigid body. It omits the two snug hex fits (pinion on shaft, shaft in sleeve, 0.10 mm per flat each), the hood's small rotations about its single pin, and every roller clearance (rollers and pins sit in the rigid "base" group: 0.20 mm pin-in-roller, ±0.15 mm side play, never moved). Its staged LP also never seeks maximum tilt at full outward end float: it fixes tilt at 70 % first, then maximises float (+0.18 mm). Toe-in tilt is the only crank motion that changes depth, and it is exactly what a rear-down push on the knob produces every turn (spigot reaction ≈ 0.93 × knob force towards the ring) | Sensitivity on fine meshes, minimum total play over 6 phases. Drawn clearances, no hex: 0.43° (0.26° with +0.30 float). Hex chain 0.2 mm added: 0.19° (**0.01° with float**). With the 0.05 mm envelope and hex 0.2 mm: 0.05° (**binds with float**). **Caveat:** my extremes do not apply the end-face and sleeve-flange limits on tilt that the project's LP uses. The binding poses (2.9–3.2° tilt) are therefore **not shown to be reachable**. With full outward float, though, the pinion's end-face limit opens to about 2.8°, so reach cannot be ruled out either | `mesh_on_bearer_fcl.py`, `mesh_sensitivity_fcl.py` | Add the hex fits and the hood rotation as LP variables. Add a "float out, then tilt" stage. Re-run `mesh_tolerance_check`. If the margin is thin, tighten the pinion-on-shaft fit (press fit, measured by coupon) |
| N5 | MINOR | Residual of M3. The "fit" class covers whole parts: pinion and sleeve against the whole stand and hood, minimum 0.10 mm. Any non-bearing surface of those parts (e.g. the teeth's toe, 0.45 / 0.30 mm from the cheek) escapes the 1.0 / 0.5 mm criterion | `analysis.FIT`. Exact distances | `fit_pair_clearance.py` | Define fit zones (spigot, end face, journal, flanges) the way contact zones are defined; measure the rest at 1.0 / 0.5 mm |
| N6 | MINOR | The roller pins are held by friction only. Each pin enters from behind through the rear cheek and stops in a blind hole in the front cheek. Its axis is the rotor axis, 45° up towards the viewer, so gravity and cranking vibration push it back out of the open rear hole. Nothing covers that hole. With the rotor out (service), the pins carry no load at all | `stand.roller_pin_pose`; `roller_pin_len` (flush at the rear); ASSEMBLY §1.2; snug fit 0.10 mm per side | code | Add a head or flat-and-key at the rear end, or specify a measured press fit from the coupon |
| N7 | MINOR | The M5 check is not gated, and the sweep cannot see segment-to-segment contact (§2, M5) | `cli.verdict` has no segment-play entry; `analysis.classify` returns "rigid" for band↔band | code | Gate "touch yaw ≥ fit yaw" or add a second locating feature against yaw. Check band↔band pairs in the yaw cases |
| N8 | MINOR *(opinion / analysis)* | The bearer lip's contact face lies on the ring pitch cone, 11.3° from the bed, and spans only 0.21 mm in print Z (r 60.89 → 61.97 at print z 9.81 → 9.60). That is 1–1.3 layers at 0.16 mm. It will print as a terrace, so the contact sits on a layer edge and the mesh depth set by the bearer is quantised by about ±0.08 mm (about ±0.06 mm of the 0.20 mm backlash). The contact is also a sharp printed edge carrying the whole bearer load, so creep and wear deepen the mesh | `track.lip_profile`. Ring printed face down, lip on top | `geom_dump.py` | Add a lip and bearer pair to the coupons (the rig ring already carries the real geometry, so check its depth there), or reshape the lip so that its contact is steep in print |
| N9 | MINOR | Animation aliasing (m8): the GIF seams appear to move backwards | §2 m8 | `fit_pair_clearance.py` | 240 or more frames per rotor turn, or a GIF frame step that is not near a multiple of the 6° slat pitch |
| N10 | MINOR | `pyproject.toml` says `version = "0.3.0"`; `config.py` says 0.4.0 | file | – | Align before tagging |

---

## 4. Details

### N2: how small the bearer preload is *(analysis)*
- Force balance at nominal, no drag (`seating_debug.py`; matches a hand calculation). The weight
  (2.054 N; CAD mass 209.4 g; centre of mass (−1.87, 0.48, −13.61) mm in the rotor frame) has an
  axial component of 0.707 W towards the apex.
- The band's forward mass (centre of mass 28 mm in front of the rim plane) creates a
  forward-tipping moment. Only the roller flanks, 43.9 mm below the axis, can resist it. They take
  0.445 W of the axial load, which leaves **0.267 W = 0.548 N on the bearer**.
- Moving the centre of mass 2.5 mm forward (the project's own uncertainty) lowers that to about
  0.46 N. The worst rotor angle with in-plane ±1 mm brings it to 0.24 N.
- At the project's μ = 0.5 drag level (`statics.roller_drag` 0.286 × μ = 0.143), the CW drive
  needs 0.76–0.84 N of tooth force. Its separating part (sin α plus the tooth friction along the
  profile) then removes the preload completely when tooth friction is 0.5.
- Unloading does not throw the rotor out. Its V rim stays in both rollers. The ring rises at the
  mesh until the notch's front flank stops it (about 1.2 mm in the settled pose). With the ring
  lifted about 1.7 mm, the working depth falls from 2.85 mm to about 1.1 mm. Expect rough running
  and possible skipping under load *(analysis)*.
- **Sensitivity of the conclusion:**
  - The project's LP uses point contacts and adds tooth friction purely along the separation
    direction. Mine uses line contacts and friction along the profile. Both reach the same
    qualitative answer.
  - The real friction is unknown. At μ ≈ 0.3 everywhere (k_r ≈ 0.09, tooth 0.3), my LP keeps
    0.05–0.10 N of bearer load: seated, with little margin.

### N3: why the notch margin shrinks in service
`tolerance.hood_settle`, which I accept as a model, drops the hood 0.15 mm onto its ramp and
slides it 0.283 mm down the ramp until the cap pin binds. The bearer load and the knob load push
the crank into the hood. The pinion therefore sits about 0.63 mm "low" (MECHANISM.md says so),
and the ring follows it on the bearer, tipping 0.89° about its roller line. At the notch (polar 0,
r ≈ 62 mm), 43.9 mm from that line, the rim moves about 0.6 mm towards the apex. Its rear flank
(normal 0.661 axial) closes on the notch by about 0.4 mm. The exact result, 0.17 mm, also includes
the 0.05 mm envelope and the groove block's inner corner. The notch was sized at 0.75 mm "so the
rotor rides the bearer in service", but the drawn 0.75 mm sits symmetrically about a rim position
that service never uses.

### N4: tilt and the knob *(analysis)*
- The shaft is a beam on the spigot (x ≈ 51.5 mm from the apex) and the journal (x ≈ 72), with
  the knob overhanging at x ≈ 91.
- A knob force F pushes the journal with 1.93 F and pulls the spigot the other way with 0.93 F.
  When the hand pushes the knob rear-down, the spigot rises towards the ring and the journal sinks
  into the settled hood: toe-in tilt, once per turn, with forces far above the 0.24–0.55 N bearer
  load.
- Toe-in tilt is the motion the bearer cannot compensate. The ring follows at the heel while the
  toe goes deeper.
- The mesh tolerates a lot of it: 0.32° of play at 2.6° tilt, against the project's LP limit of
  1.29°. That margin is consumed only when the omitted hex fits and full outward float are stacked
  on top.

### M1: what the bearer achieves (reviewer's mesh check)
- **Method.** Ring and pinion tooth solids from `gears.bevel_teeth`, exactly as fused into the
  parts. Lip from `track.lip_profile`; bearer from the `drive.pinion_profile` segment.
  Tessellated at 0.005 mm (teeth) and 0.001 mm (lip, bearer); FCL.
- **Sanity check.** Drawn total play 0.955–0.972°, against the design value of 0.955° and the
  v0.3.0 exact value of 0.93°.
- **End float, settle, raised crank.** End float of −0.15 / +0.30 mm changes total play by less
  than ±0.05°. The settled hood and the crank pushed to the ring change only the play split
  (0.25 / 0.71°), not the total (0.96–0.98°). That is the bearer working.
- **Tilt and yaw.** Toe-in tilt of 2.6° (with the 0.05 mm envelope) leaves 0.32°. Yaw of
  ±0.25/∓0.45 mm leaves 0.28–0.32° after centring.

---

## 5. Checked and found sound

- **Reproduction.** The build is deterministic: 48 / 48 STL hashes equal the committed manifests,
  and STEP files differ only in their timestamp line. The fast suite passes (89 passed, 4 slow
  tests skipped).
- **Crank train axial stops (C1).** Exact distances, §2. Both stops are made by the crank's own
  parts.
- **The bearer principle** *(analysis)*:
  - The bearer cone lies on the pinion pitch cone and the lip on the ring pitch cone. With the
    ring resting on it, mesh depth no longer depends on the bearing clearances.
  - End float only slides the bearer along its generatrix: the ring follows 0.196 mm per mm.
  - The roller and bearer layout is a correct exact constraint of the five non-drive freedoms, as
    long as the bearer stays loaded (N2).
- **Hood statics** *(hand calculation)*. The ramp (normal rear-up), the upper jaw (normal
  rear-down) and the vertical cap pin (horizontal reaction) balance a crank load in any direction
  in the Y–Z plane. The hood's tray section sits between cheek and tower wall with 0.15 mm end
  clearance, which limits its yaw about the pin to about 0.5°, or about 0.17 mm at the spigot.
  That is small but unmodelled (N4).
- **Printability (M4).** Facet audit, §2.
- **Assembly text (m2–m4):**
  - Ring on blocks; service order cap pin, hood, crank, rotor; thin-end key release.
  - The crank-insertion logic is consistent: the bearer meets the lip at nominal tooth depth
    whatever height the ring has dropped to on the notch.
- **Elephant-foot relief (m5)** is in the CAD on every precision face named in the first review.
- **Classification (M3).** Ring↔stand is no longer excused, and the contact pairs' non-contact
  zones are measured on exact zone sub-solids.
- **Joint geometry.** Constant 0.400 mm at all 12 joints, including 12↔01 across the half twist.
- **Visual intent** *(opinion, brief)*:
  - The visible design is unchanged from v0.3.0 apart from even 0.40 mm seams. That suits the
    owner's reference picture: a wide slatted blue-to-purple band on A-frames over a round dark
    plinth.
  - No v0.4.0 render exists to compare (N1).
  - The animation aliasing (N9) matters for a client who judges by the look.

## 6. Not checked or not checkable

- **Project v0.4.0 validation numbers.** `validate --quick` did not finish (§1). I did not see the
  project's mesh-tolerance table, sweep minima, assembly-path walks, rig sweep, thin-wall results or
  the tower sliver (m9) for v0.4.0.
- **Toolpaths.** No slicer was available, so toolpaths, bridging, the hood's roof regions and the
  lip's top layers (N8) were not seen.
- **Physical data.** No friction values (N2 hinges on them), no creep of the key preload, no
  PLA+ strength, no printed hole sizes. Every fit is the assumed `Fits` value.
- **Reachable tilt.** Whether the N4 binding poses are reachable needs the project's gap LP
  extended with the hex fits. My extremes are deliberately crude.
- **Dynamics.** Ring lift-off and impact, stick-slip at the bearer, chatter. All statics here are
  quasi-static LPs.
- **Continuous collision between samples.** My mesh check samples 4 crank phases, the sensitivity
  run 6.
- **Assembly paths.** I re-read the walk code (it now includes ring-follow on the notch and the
  bearer) but did not re-walk the paths myself.
- **Abandoned exact runs.** The OpenCascade versions of the mesh and segment checks
  (`crank_mesh_exact.py`, `segment_play_exact.py`) were too slow on the loaded machine. Only the
  crank-stop part of `crank_mesh_exact.py` completed (`crank_stops.log`). The FCL versions replace
  the rest.

## 7. Verdict on the release label

**PRINT-READY PROVISIONAL is not justified at `3391571`. Keep DIGITAL PROTOTYPE.** The coupons and
the sector rig may be printed now as learning pieces. The rig ring carries the real bearer and lip
geometry, so it is also the cheapest physical check of N2, N3 and N8.

Reasons:

- **N1.** The evidence the label rests on, a v0.4.0 validation report and renders, does not exist
  in the commit, and the documents show the superseded mechanism.
- **N2.** The seating gate passes only under a friction assumption that treats the teeth more
  kindly than the rollers. With a consistent μ ≥ 0.4, the project's own LP fails its own μ 0.5
  target.
- **N3.** The central claim "nothing slides in service" rests on a 0.17 mm notch margin in the
  service pose.

**What would change it to PRINT-READY PROVISIONAL:**

1. Full `validate` (all checks pass), `render` and figures regenerated for v0.4.0 and committed.
   Their numbers should be consistent with this review's independent ones: drawn play about 0.96°,
   toe-in cases above 0.3°.
2. Either the bearer preload raised and roller drag reduced so that the seating LP passes μ 0.5
   with tooth friction also 0.5 and bearer traction ±0.5, or the label stated explicitly as valid
   for μ ≤ 0.35 only, with a rig friction test (G5) as a hard gate before the full print.
3. A notch clearance of at least 0.3 mm in the **settled** service pose (asymmetric notch or a
   zero-give hood), gated in the verdict, and ASSEMBLY §5 corrected.
4. M5 closed: either a second locating feature against segment yaw, or the segment-play check
   gated, with the assembly step stating that joints are set by eye before the key is driven.
5. N4 closed by adding the hex fits and a float-out-then-tilt stage to `crank_cases`, re-running
   the mesh tolerance check, and showing free play above 0.05° per side.
6. MINOR items as convenient: N5, N6, N8, N9, N10, m6, m8.
