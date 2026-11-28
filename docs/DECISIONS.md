# Decision log

Newest last. "Evidence" points at files or commands that can be re-run.

| # | Stage | Decision | Why | Evidence |
|---|---|---|---|---|
| D1 | 00 | CadQuery 2.8.0 / OCP 7.9.3.1.1 on Python 3.12 is the geometry source of truth; `uv.lock` + `requirements.lock.txt` pin the environment | reproducible builds | `pyproject.toml`, `uv.lock` |
| D2 | 00 | One typed config (`src/ouroboros/config.py`), mm / rad, named frames (`frames.py`) | single place for every dimension | source |
| D3 | 01 | Gear teeth are exact spherical involutes built as ruled lofts through the apex | credible, conjugate bevel geometry instead of approximated blanks | `gears.py`, `VALIDATION_RESULTS.md` |
| D4 | 01 | First selected architecture: C, a closed ring of crown-bevel pairs pivoting 12 blades in place inside a split hoop | fewest parts among in-place mechanisms; A leaves 8–35 % band coverage, B has zero net twist | `study/vane_ring_prototype.json` |
| D5 | 01–05 | C fully modelled and verified: 0 mm³ mesh interference, ±0.004° transmission error, 360-pose sweep with 0 collisions, min clearance 0.79 mm | prove the mechanism before styling | same file; git history (commits `cb0844b`, `9a20f4f`) |
| D6 | 04 | Verification stack: FCL mesh distances for dense full-assembly sweeps, exact OpenCascade booleans for gear meshes and joints | exact distances on the full assembly took minutes per pose | `fastcheck.py`, `analysis.py` |
| D7 | owner | Owner shared the reference picture and asked for (a) more depth and one constant thickness all round, then (b) "a knot like the image" | visual intent takes over from the in-place mechanism | conversation, 2026-11-27 |
| D8 | 01 | Finding: the knot (a/R ≈ 0.65, hairline seams) cannot be made from individually pivoting rigid slats. Seams need ≈ 12 mm per station; wide blades collide at the inner radius; hub couplings in series stack ≈ 1° per joint; a common drive member would cross the swept torus | geometry and tolerance, not preference | `ARCHITECTURE.md` §3 |
| D9 | owner | Owner chose "Knot band, turns whole" over keeping the pivoting-blade ring, and again over a Möbius-gear style with a TPU or jointed band | all-rigid PLA+, lowest risk, matches the picture | conversation, 2026-11-27 |
| D10 | 01 | Selected architecture E: rigid slatted knot band, rear bevel ring gear, three V shoes, side crank. The rotation reproduces the reference field α(θ, φ) exactly | §1 of `ARCHITECTURE.md` | `tests/test_kinematics.py` |
| D11 | 03 | Band = 60 **flat** slats (3° steps) fused into 12 segments, instead of a smooth loft | the lofted solid of one segment would not mesh watertight; flat slats are all-planar, mesh cleanly, and look like the picture's rigid bars. Cost: ≤ 1.5° facet error at slat edges | `band.py`; `metrics.orientation_fidelity` |
| D12 | 03 | Segments are fixed by a web + tusk tenon + wedge key through the ring; position comes from the tenon, not from the joint faces | reversible, no glue, takes up print tolerance, any assembly order | `band.py`, `track.py` |
| D13 | 03 | Bevel 16:80, module 1.5, ring addendum 0.90 m | module per brief; stub ring avoids interference with a 16-tooth pinion (limit 0.954 m) | `ARCHITECTURE.md` §4 |
| D14 | 03 | Rotor runs in plain V shoes rather than rollers | no extra parts or axles; estimated handle force 0.8–2.1 N | `metrics.torque_estimate` |
| D15 | 03 | Crank shaft is a flat-printed hex bar with a separate round journal sleeve; the pinion is the replaceable weak link | layers along the shaft; true round journal from a vertical print | `drive.py` |
| D16 | 04 | Stand cut by the rotor's swept volume + 1.6 mm at build time | clearance by construction, then confirmed by the sweep | `stand.py` |
| D17 | 04 | Default colours: segments 01–06 blue, 07–12 purple; any per-segment grouping can be set in `Colors.band_groups` | two spools give the blue-to-purple read; more tones are optional | `config.py` |
| D18 | 04 | No wall mount | not structurally verified; the brief makes it optional | — |
| D19 | 06 | No 3MF and no slicer time estimate | no slicer in the build environment; STL + layouts + settings supplied instead | `PRINT_GUIDE.md` |
| D20 | 07 | Release label: **PRINT-READY PROVISIONAL** | every fit is an assumed baseline until coupon and rig feedback | `STATUS.md` |
| D21 | 05 | Every assembly step is walked on the meshes (rotor, crank approach, crank into mesh, hood, cap pin), the moved part checked against everything | the first path check (rotor, crank) had passed while the rear plug could not be inserted at all: its guard plate met the plinth after 1 mm | `fastcheck.assembly_paths`, negative controls in `tests/test_checks.py` |
| D22 | 06 | Printability is measured, not asserted: `printability.py` compares every layer of every exported STL with the layer below | with no slicer, "no supports" was a design rule nobody had checked. First run: rear plug oriented upside down (22 mm reach), first tower with walls hanging over its loading slots (15 mm), tower corner 7 mm beyond the plinth rim, Ø13 flat recesses, 1.9 mm ledges under the slat steps | `VALIDATION_RESULTS.md`, "Printability" |
| D23 | 03 | Crank tower redesigned: V-mouth open to the rear (45° ramp + 45° upper jaw + quarter-round seat), wedge hood sliding in level, vertical cap pin | removes both D21 and D22 defects at once; no opening at the back; the stand has no surface that starts in mid-air; same part count | `stand.py`, `MECHANISM.md`, `images/fig_tower_section.png` |
| D24 | 04 | 45° bevel under every slat step of the band; 45° corbel under the tower corner; bumper recesses replaced by locator rings; 45° roof in the knob bore | brings the reach of every part under 1.5 mm; the band is the centrepiece and should not carry drooped ledges | `band._step_support`, `stand._corbel` |
| D25 | 06 | Track ring printed in the gear colour (gray), not charcoal | matches the renders and the reference picture's gray gears; a test now ties render colours to the print plan | `printplan.py`, `tests/test_checks.py` |

## Deviations from the written brief

- **Vanes do not pivot individually** (README "ring of rigid vanes changes orientation").
  The owner's later instruction for the knot shape overrides this; D8 explains why both
  cannot be had in rigid PLA+.
- **Band proportions** R 52 / width 68 instead of the suggested R 60–70 / width 24–32: the
  knot look needs a/R ≈ 0.65.
- **Stations**: 60 slats in 12 printed segments instead of 12–24 pivoting stations.
- **Tilt** 45° instead of near vertical, to show the band's depth like the picture.
