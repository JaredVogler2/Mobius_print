"""Command line: ``ouroboros build | validate | render | all``.

build     export every part (STEP + oriented STL), assembly STEP, manifest,
          BOM, plate layouts, sector rig and calibration coupons
validate  kinematics, solid validity, exact gear-mesh and joint checks,
          full-cycle collision sweep with tolerance cases, envelope, mass,
          stability, torque estimate -> output/reports + docs tables
render    stills, phase strip, contact sheet and looped animation from the
          real CAD transforms (needs a display: run under xvfb-run)
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "output"


def _log(msg: str) -> None:
    print(msg, flush=True)


# ---------------------------------------------------------------- build
def cmd_build(args) -> int:
    from . import assembly as A, coupons as C, exporters as EX, printplan as PP, rig as RG
    from .config import CFG
    rel = OUT / "release"
    t0 = time.time()
    _log("[build] production parts")
    manifest = EX.export_parts(rel, CFG, log=_log)
    EX.write_json(dict(version=CFG.version, units="mm", status=f"{CFG.release_label} "
                       "(digital validation only; physical gates G2/G5 pending)",
                       parts=manifest), rel / "manifest.json")
    EX.write_bom(manifest, rel / "BOM.csv", CFG)
    shutil.copy(rel / "BOM.csv", ROOT / "docs" / "BOM.csv")
    pl = EX.plates(manifest, CFG)
    EX.write_json(pl, rel / "plates.json")
    EX.draw_plates(pl, rel / "plates.png", CFG)
    _log("[build] assembly STEP")
    EX.export_assembly_step(rel / "step" / "OUROBOROS_assembly.step", 0.0, CFG)
    _log("[build] sector rig")
    rig = OUT / "rig"
    rig_counts = RG.part_counts(CFG)
    rig_only = [n for n in rig_counts if n in A.EXTRA_BUILDERS]
    rig_manifest = EX.export_parts(rig, CFG, parts=rig_only, counts=rig_counts, log=_log)
    production = {n: dict(quantity=q, stl=f"../release/stl/{n}.stl",
                          stl_sha256=manifest[n]["stl_sha256"])
                  for n, q in rig_counts.items() if n not in rig_only}
    EX.write_json(dict(status="PROTOTYPE (stage-02 sector rig)", rig_only_parts=rig_manifest,
                       production_parts_also_needed=production,
                       rotor_travel_each_way_deg=RG.TRAVEL_DEG), rig / "manifest.json")
    import cadquery as cq
    from . import frames as F
    asm = cq.Assembly(name="OUROBOROS_rig")
    for p in RG.build(0.0, CFG):
        asm.add(A.part_shape(p.part, CFG), name=p.pid, loc=F.to_location(p.pose),
                color=cq.Color(*getattr(CFG.colors, p.color), 1.0))
    asm.save(str(rig / "step" / "OUROBOROS_rig_assembly.step"))
    EX.canonicalize_step(rig / "step" / "OUROBOROS_rig_assembly.step")
    _log("[build] calibration coupons")
    cal = ROOT / "calibration"
    cm = {}
    for name, fn in C.COUPONS.items():
        shape = fn(CFG)
        cm[name] = EX.export_shape(name, shape, EX.drop_pose(shape), cal, CFG)
        _log(f"  exported {name}")
    EX.write_json(dict(status="PROTOTYPE (calibration coupons)", parts=cm), cal / "manifest.json")
    bad = [n for m in (manifest, rig_manifest, cm) for n, e in m.items()
           if not (e["mesh"]["watertight"] and e["valid_solid"] and e["solids"] == 1)]
    gone = (_prune(rel, manifest, ("OUROBOROS_assembly.step",))
            + _prune(rig, rig_manifest, ("OUROBOROS_rig_assembly.step",)) + _prune(cal, cm))
    if gone:
        _log(f"[build] removed files this build did not write: {', '.join(gone)}")
    _log(f"[build] done in {time.time() - t0:.0f} s; parts with problems: {bad or 'none'}")
    return 1 if bad else 0


def _prune(outdir: Path, names, keep=()) -> list:
    """Delete the part files in ``outdir``/stl and ``outdir``/step that this
    build did not write (parts since removed or renamed)."""
    gone = []
    for sub in ("stl", "step"):
        d = outdir / sub
        if not d.is_dir():
            continue
        own = {f"{n}.{sub}" for n in names} | set(keep)
        for f in sorted(d.iterdir()):
            if f.is_file() and f.name not in own:
                f.unlink()
                gone.append(str(f.relative_to(ROOT)))
    return gone


# ------------------------------------------------------------- validate
def cmd_validate(args) -> int:
    from . import (analysis as AN, assembly as A, checkpoint as CK, fastcheck as FC,
                   kinematics as K, metrics as M, rig as RG, statics as ST, tolerance as TL)
    from .config import CFG
    rep_dir = OUT / "reports"
    rep_dir.mkdir(parents=True, exist_ok=True)
    quick = args.quick
    rep: dict = dict(version=CFG.version, quick=quick, config=CFG.as_dict())
    t0 = time.time()
    if getattr(args, "checkpoint", None):
        d = CK.open_dir(args.checkpoint, CFG, extra=f"quick={quick}")
        _log(f"[validate] checkpoint {d} (run {len(json.loads((d / 'sessions.json').read_text()))})")
    stage = CK.stage
    _log("[validate] kinematics")
    rep["kinematics"] = dict(closure=K.closure(CFG), mobility=K.mobility(CFG),
                             backlash=K.backlash(CFG), ratio=CFG.gear.ratio,
                             repeat_period_crank_turns=K.repeat_period(CFG) / (2 * math.pi),
                             drive_graph=K.drive_graph(CFG))
    _log("[validate] solids")
    rep["solids"] = stage("solids", lambda: {
        n: dict(valid=bool(A.part_shape(n).isValid()), solids=len(A.part_shape(n).Solids()),
                volume_mm3=float(A.part_shape(n).Volume())) for n in A.PART_BUILDERS})
    _log("[validate] bevel mesh on the tooth solids (nominal)")
    rep["mesh"] = stage("mesh", lambda: AN.bevel_mesh_check(CFG, n_phase=3 if quick else 5))
    _log("[validate] bearer cone on the ring lip")
    rep["bearer"] = stage("bearer", lambda: AN.bearer_check(CFG))
    _log("[validate] mesh over the crank's tolerance poses (rotor follows the bearer)")
    rep["mesh_tolerance"] = stage("mesh_tolerance", lambda: AN.mesh_tolerance_check(
        CFG, n_phase=1 if quick else 3, refine=not quick))
    for k, c in rep["mesh_tolerance"]["cases"].items():
        _log(f"    {k:24s} interference {c['max_interference_mm3']:.4f}  "
             f"min play {c['min_play_deg']:.3f} deg  rotor tip {c['tip_deg']:+.3f} deg")
    _log("[validate] surface clearances of the contact pairs (nominal and the envelope poses)")
    env = rep["mesh_tolerance"]["envelope_mm"]

    def surfaces():
        surf = {"nominal": AN.surface_clearances(CFG, phis=(0.0, 0.11) if quick else (0.0, 0.11, 0.23))}
        for name, cp in TL.crank_cases(CFG, margin=-env).items():
            if quick and name not in ("crank_up", "crank_down", "tilt_spigot_up", "crank_out"):
                continue
            rd, _ = TL.ring_follow(cp.crank, CFG, margin=0.0, envelope=env)
            surf[name] = AN.surface_clearances(CFG, phis=(0.05,), crank_delta=cp.crank, ring_delta=rd,
                                               lag=TL.ring_lag(cp.crank, rd, CFG),
                                               roller_seat=TL.roller_seat(CFG, env))
        return dict(cases={k: dict(min_mm=v["min_mm"], worst=v["worst"]) for k, v in surf.items()},
                    nominal_rows=surf["nominal"]["rows"],
                    min_mm=min(v["min_mm"] for v in surf.values()),
                    required_mm=AN.SURFACE_MIN, method=surf["nominal"]["method"])
    rep["surfaces"] = stage("surfaces", surfaces)
    _log(f"    min {rep['surfaces']['min_mm']:.3f} mm")
    _log("[validate] pinion's non-bearing surfaces against the tower and the hood")
    rep["housing"] = stage("housing", lambda: AN.housing_clearances(CFG, TL.crank_cases(CFG, margin=-env)))
    _log(f"    min {rep['housing']['min_mm']:.3f} mm ({rep['housing']['worst']})")
    _log("[validate] rotor seating (quasi-static LP, both directions)")
    rep["statics"] = stage("statics", lambda: ST.seating(CFG, quick=quick))
    sv = rep["statics"]["cases"]["service"]
    _log(f"    service contacts: worst critical mu {sv['worst']['critical_mu']:.3f}; "
         f"nominal CCW {sv['nominal_ccw']:.3f}, CW {sv['nominal_cw']:.3f}")
    _log("[validate] hood key: seat pads loaded")
    rep["hood_seat"] = stage("hood_seat", lambda: ST.hood_seat(CFG, rep["statics"]))
    hs = rep["hood_seat"]
    _log(f"    worst mu {hs['worst_mu']}: clamp {hs['clamp_N']:.1f} N; stands at rest from mu "
         f"{hs['rest_mu_max']:.3f}; knob force limit {hs['knob_force_limit_N']:.2f} N (frictionless "
         f"pads {hs['knob_force_limit_no_pad_friction_N']:.2f}; required {hs['required_N']:.2f}); key "
         f"stroke {hs['stroke']['travel_mm'][0]:.1f}-{hs['stroke']['travel_mm'][1]:.1f} mm")
    _log("[validate] joints (static)")
    rep["joints"] = stage("joints", lambda: AN.static_check(CFG))
    _log("[validate] collision sweep")
    _fc = {}

    def fcheck():                                    # tessellations shared by the later stages
        if "fc" not in _fc:
            _fc["fc"] = FC.FastChecker(CFG)
        return _fc["fc"]
    period = K.repeat_period(CFG)
    step = math.radians(10.0 if quick else 2.0)

    def sweep():
        rest = TL.ring_follow(np.eye(4), CFG)[0]     # rotor at rest, rollers back in their fits,
        seat = TL.roller_seat(CFG)                   # turned to centre its teeth in their
        lag0 = TL.ring_lag(np.eye(4), rest, CFG)     # backlash (it is free to turn)
        fcs = FC.FastChecker(CFG, builder=lambda phi, lag=None: A.build(
            phi, CFG, lag=lag0 if lag is None else lag, ring_delta=rest, roller_seat=seat)).share(fcheck())
        phis = np.linspace(0.0, period, int(round(period / step)), endpoint=False)
        prog = lambda k, n: (k % 150 == 0) and _log(f"    {k}/{n}")
        r = fcs.sweep(phis, progress=prog)
        r["step_deg_crank"] = math.degrees(step)
        return r
    rep["sweep"] = stage("sweep", sweep)
    g_ = CFG.gear
    r_mean = 0.5 * (g_.ring_a_in + g_.ring_a_out) * math.sin(g_.gamma_ring)
    half_b = 0.5 * math.radians(K.backlash(CFG)["mesh_rotor_deg"]) - BACKLASH_SHORT / r_mean
    cases = {"lag_plus_backlash": dict(lag=+half_b), "lag_minus_backlash": dict(lag=-half_b)}
    for name, cp in TL.crank_cases(CFG, margin=0.06).items():     # 0.06: mesh chordal error
        if name.startswith("comb_") and name.endswith("_out"):
            continue                                 # (the mesh check covers those)
        cases[name] = TL.pose_kwargs(cp, CFG, margin=0.06)
    yaw, tilt = A.segment_fit_yaw(CFG), A.segment_fit_tilt(CFG)   # every segment at its seat's
    alt = np.array([1.0 if k % 2 == 0 else -1.0 for k in range(CFG.band.n_seg)])   # print tolerance,
    cases["segments_yaw_plus"] = dict(segment_yaw=+yaw * alt)                      # neighbours opposite
    cases["segments_yaw_minus"] = dict(segment_yaw=-yaw * alt)
    cases["segments_tilt_plus"] = dict(segment_tilt=+tilt * alt)
    cases["segments_tilt_minus"] = dict(segment_tilt=-tilt * alt)
    rep["tolerance_cases"] = {}
    cstep = math.radians(30.0 if quick else 10.0)
    coarse = np.linspace(0.0, period, int(round(period / cstep)), endpoint=False)
    import multiprocessing as mp
    from concurrent.futures import ProcessPoolExecutor, as_completed
    done = {}
    for name in cases:                               # cases saved one by one (checkpoint)
        found, r = CK.load(f"case tolerance {name}")
        if found:
            done[name] = r
    todo = [name for name in cases if name not in done]
    if todo:
        with ProcessPoolExecutor(3, mp_context=mp.get_context("spawn")) as ex:
            futs = {ex.submit(_tolerance_sweep, (name, cases[name], coarse)): name for name in todo}
            for f in as_completed(futs):
                done[futs[f]] = f.result()
                CK.save(f"case tolerance {futs[f]}", done[futs[f]])
    for name in cases:
        r = rep["tolerance_cases"][name] = done[name]
        _log(f"    {name:24s} free min {r['global_min']:.3f}  fits {r['fit_min']:.3f}  "
             f"guards {r['guard_min']:.3f}  collisions {r['collisions']}  "
             f"penetrations {len(r['mating_hits'])}"
             + (f"  joints {r['joint_min']:.3f}" if r["joint_min"] is not None else ""))
    _log("[validate] band segment play about the tenons")
    rep["segment_play"] = stage("segment_play", lambda: AN.segment_play(fcheck(), CFG))
    sp_ = rep["segment_play"]
    _log(f"    yaw: a segment touches a neighbour at {sp_['min_touch_yaw_deg']:.2f} deg; its seat "
         f"holds it to {sp_['fit_yaw_deg']:.2f} deg (required {sp_['required_deg']:.2f})")
    _log(f"    tilt: touches at {sp_['min_touch_tilt_deg']:.2f} deg; seat holds it to "
         f"{sp_['fit_tilt_deg']:.2f} deg (required {sp_['required_tilt_deg']:.2f})")
    _log("[validate] assembly paths")
    rep["assembly_paths"] = stage("assembly_paths", lambda: FC.assembly_paths(fcheck(), CFG))
    _log("[validate] rig sweep")

    def rig_sweep():
        fr = FC.FastChecker(CFG, builder=lambda phi, lag=None: RG.build(phi, CFG))
        span = math.radians(RG.TRAVEL_DEG) * CFG.gear.ratio
        r = fr.sweep(np.arange(-span, span + 1e-9, math.radians(4.0)))
        return dict(n_poses=r["n_poses"], global_min=r["global_min"],
                    pair=r["global_min_pair"], collisions=len(r["collisions"]),
                    mating_hits=len(r["mating_hits"]), fit_min=r["fits"]["min"],
                    guard_min=r["guards"]["min"])
    rep["rig_sweep"] = stage("rig_sweep", rig_sweep)
    _log("[validate] printability of the exported STLs (support-free, layer on layer, overhangs)")
    rep["printability"] = stage("printability", lambda: printability_report(0.2 if quick else 0.12))
    _log("[validate] envelope / mass / stability / torque / fidelity")
    rep["envelope"] = stage("envelope", lambda: M.envelope(CFG, step_deg=12.0 if quick else 4.0))
    rep["mass"] = M.mass_properties(CFG)
    rep["stability"] = M.stability(CFG)
    rep["torque"] = M.torque_estimate(CFG)
    rep["tooth_strength"] = M.tooth_strength(CFG)
    rep["fidelity"] = stage("fidelity", lambda: M.orientation_fidelity(CFG))
    rep["min_features"] = stage("min_features", lambda: M.min_features(CFG))
    rep["seconds"] = time.time() - t0
    ck = CK.summary()
    if ck:                                           # assembled from several runs of the same code
        ck["seconds_this_run"] = rep["seconds"]
        rep["checkpoint"] = ck
        rep["seconds"] = ck["seconds_all_runs"]
        CK.close()
    rep["verdict"] = verdict(rep)
    (rep_dir / "validation.json").write_text(json.dumps(rep, indent=1, default=float))
    (ROOT / "docs" / "VALIDATION_RESULTS.md").write_text(results_markdown(rep))
    _log(f"[validate] {rep['verdict']['status']} in {rep['seconds']:.0f} s")
    for k, v in rep["verdict"]["checks"].items():
        _log(f"    {'PASS' if v else 'FAIL'}  {k}")
    return 0 if rep["verdict"]["ok"] else 1


_FCX = {}


def _tolerance_sweep(job) -> dict:
    """One tolerance case of ``validate`` (spawned worker; tessellations are
    kept for the worker's later cases)."""
    from . import assembly as A, fastcheck as FC
    from .config import CFG
    name, kw, phis = job
    base = _FCX.setdefault("fc", FC.FastChecker(CFG))
    fcx = FC.FastChecker(CFG, builder=lambda phi, lag=None: A.build(phi, CFG, **kw)).share(base)
    r = fcx.sweep(phis, joints=name.startswith("segments_"))
    return dict(n_poses=r["n_poses"], global_min=r["global_min"], pair=r["global_min_pair"],
                collisions=len(r["collisions"]), fit_min=r["fits"]["min"], guard_min=r["guards"]["min"],
                joint_min=(r["joints"]["min"] if r["joints"] else None),
                mating_hits=sorted({(a, b_, c_) for a, b_, c_, _ in r["mating_hits"]}))


def printability_report(pixel: float) -> dict:
    """Layer-on-layer support analysis of every STL that `ouroboros build`
    exported (production parts, rig-only parts, coupons), tied to the
    manifests by SHA-256."""
    from . import exporters as EX, printability as PR
    out: dict = {"parts": {}, "missing": [], "limit_mm": PR.REACH_LIMIT, "ok_mm": PR.REACH_OK}
    sets = [(OUT / "release", lambda m: m["parts"], "release"),
            (OUT / "rig", lambda m: m["rig_only_parts"], "rig"),
            (ROOT / "calibration", lambda m: m["parts"], "coupon")]
    for folder, pick, kind in sets:
        mf = folder / "manifest.json"
        if not mf.exists():
            out["missing"].append(str(mf.relative_to(ROOT)))
            continue
        for name, e in pick(json.loads(mf.read_text())).items():
            stl = folder / e["stl"]
            if not stl.exists() or EX.sha256(stl) != e["stl_sha256"]:
                out["missing"].append(str(stl.relative_to(ROOT)))
                continue
            r = PR.analyse_stl(stl, layer=e.get("layer_mm", 0.2) or 0.2, pixel=pixel)
            r["file"], r["set"] = str(stl.relative_to(ROOT)), kind
            out["parts"][name] = r
            _log(f"    {name:28s} max reach {r['max_reach_mm']:.2f} mm, cantilever "
                 f"{r['overhangs']['largest_cantilever_mm2']:.1f} mm2, walls < {r['thin']['limit_mm']} mm "
                 f"over {r['thin']['thin_area_mm2']:.1f} mm2")
    out["max_reach_mm"] = max((r["max_reach_mm"] for r in out["parts"].values()), default=None)
    out["largest_cantilever_mm2"] = max((r["overhangs"]["largest_cantilever_mm2"]
                                         for r in out["parts"].values()), default=None)
    out["overhang_limit_deg"] = PR.OVERHANG_MAX_DEG
    out["cantilever_limit_mm2"] = PR.CANTILEVER_MAX_MM2
    prod = {n: r for n, r in out["parts"].items() if r["set"] == "release"}
    out["production_max_reach_mm"] = max((r["max_reach_mm"] for r in prod.values()), default=None)
    out["support_free"] = (not out["missing"] and bool(prod)
                           and out["production_max_reach_mm"] <= PR.REACH_LIMIT
                           and all(r["overhangs"]["ok"] for r in prod.values()))
    # thin walls: every functional production part must be clear; the stand and
    # hood keep knife edges where two cavities meet (cosmetic, listed in the results)
    out["thin_limit_mm"], out["thin_area_max_mm2"] = PR.THIN_MM, PR.THIN_AREA_MAX_MM2
    out["thin_cosmetic_parts"] = list(THIN_COSMETIC)
    out["thin_functional_ok"] = all(r["thin"]["ok"] for n, r in prod.items()
                                    if n not in THIN_COSMETIC)
    return out


THIN_COSMETIC = ("stand", "crank_cap", "rig_stand")   # cut-intersection edges, no function
BACKLASH_SHORT = 0.04     # mm: the backlash cases stop this short of tooth contact
NOTCH_SERVICE_MIN = 0.30  # mm: the rim clears the tower notch by this at every crank extreme
CATCHER_SERVICE_MIN = 0.30  # mm: ... and the bottom catcher (rollers back in their fits)


def _min_catcher(mt: dict) -> float:
    """Smallest rim-to-catcher gap over the crank tolerance poses."""
    return mt.get("min_catcher_gap_mm", min(c["catcher_gap_mm"] for c in mt["cases"].values()))


def verdict(rep: dict) -> dict:
    sw, ap, mt = rep["sweep"], rep["assembly_paths"], rep["mesh_tolerance"]
    tc = rep["tolerance_cases"].values()
    from . import analysis as AN, hoodkey as HK, statics as ST
    checks = {
        "half-twist closure": rep["kinematics"]["closure"]["half_twist"]
        and rep["kinematics"]["closure"]["direction_reverses"],
        "single degree of freedom": rep["kinematics"]["mobility"]["dof"] == 1,
        "all parts valid single solids": all(v["valid"] and v["solids"] == 1 and v["volume_mm3"] > 0
                                             for v in rep["solids"].values()),
        "bevel mesh: no interference (nominal)": rep["mesh"]["max_interference_mm3"] < 1e-3,
        "bevel mesh: transmission error < 0.2 deg crank": rep["mesh"]["transmission_error_deg"] < 0.2,
        "bearer cone touches the ring lip, no interference": rep["bearer"]["max_distance_mm"] < 0.02
        and rep["bearer"]["max_interference_mm3"] < 1e-3,
        "mesh at every crank tolerance pose: no interference, free play > 0.05 deg each side":
            mt["max_interference_mm3"] < 1e-3 and mt["min_play_deg"] > 0.05,
        f"mesh at every crank tolerance pose: tip clearance >= {mt['tip_required_mm']} mm":
            mt["min_tip_clearance_mm"] >= mt["tip_required_mm"],
        "no wall under 0.6 mm on any functional production part (stand and hood edges listed)":
            rep["printability"]["thin_functional_ok"],
        "rotor rides the bearer at every crank tolerance pose (lip clear of the teeth, notch untouched)":
            mt["max_lip_interference_mm3"] < 1e-3 and not mt["on_notch"],
        f"rim clears the tower notch by >= {NOTCH_SERVICE_MIN} mm at every crank tolerance pose "
        "(hood clamped, rollers back in their fits)": mt["min_notch_gap_mm"] >= NOTCH_SERVICE_MIN,
        f"rim clears the bottom catcher by >= {CATCHER_SERVICE_MIN} mm at every crank tolerance "
        "pose (rollers back in their fits)": _min_catcher(mt) >= CATCHER_SERVICE_MIN,
        f"pinion's non-bearing surfaces >= {AN.SURFACE_MIN} mm from the tower and hood "
        "(nominal and envelope crank poses)": rep["housing"]["ok"],
        f"contact pairs: other surfaces >= {AN.SURFACE_MIN} mm (nominal and envelope crank poses)":
            rep["surfaces"]["min_mm"] >= AN.SURFACE_MIN,
        f"hood and key stand at rest with friction <= {HK.REST_MU_MAX}, hold {HK.HOOD_MARGIN:.0f} x the "
        f"cranking force on the knob in every direction at mu {HK.KEY_MU[0]}-{HK.KEY_MU[-1]} (assumed "
        f"{HK.KEY_PUSH_N:.0f} N push; complete rigid-body statics); the key self-locks and its stroke "
        "keeps the head above the roof": rep["hood_seat"]["ok"],
        f"rotor stays seated both ways up to mu {rep['statics']['target_mu']} for teeth and rollers "
        "alike (worst case, bearer friction not relied on)": rep["statics"]["seated_to_target"],
        f"every seat (roller flanks, bearer) carries >= {rep['statics']['min_seat_required_N']} N "
        "at zero friction": rep["statics"]["seats_loaded"],
        "band segments: the seat holds each one; a joint closes only beyond twice its print "
        "tolerance, in yaw and in tilt": rep["segment_play"]["ok"],
        "joints: no interference": all(j["interference_mm3"] < 1e-3 for j in rep["joints"]),
        "sweep: no collisions": len(sw["collisions"]) == 0,
        "sweep: no penetration at contacts, fits or guards": len(sw["mating_hits"]) == 0,
        "sweep: free clearance >= 1.0 mm": sw["global_min"] is not None and sw["global_min"] >= 1.0,
        f"sweep: running fits >= {AN.FIT_MIN} mm": sw["fits"]["min"] is not None
        and sw["fits"]["min"] >= AN.FIT_MIN,
        f"sweep: notch and catcher >= {AN.GUARD_MIN} mm": sw["guards"]["min"] is not None
        and sw["guards"]["min"] >= AN.GUARD_MIN,
        "tolerance cases: no collisions, no penetrations": all(c["collisions"] == 0 and not c["mating_hits"]
                                                              for c in tc),
        "tolerance cases: free >= 0.5 mm (fits and notch may close, never penetrate)": all(
            c["global_min"] >= 0.5 and c["fit_min"] >= 0.0 and c["guard_min"] >= 0.0 for c in tc),
        "segment yaw and tilt cases: band joints stay open": all(
            c["joint_min"] is None or c["joint_min"] > 0.0 for c in tc),
        "assembly path clear: rollers and their pins": all(
            v["clear"] for k, v in ap.items() if k.startswith("roller_")),
        "assembly path clear: rotor onto the rollers": ap["rotor_lowering"]["clear"],
        "assembly path clear: crank from the rear and up the ramp into mesh":
            ap["crank_approach"]["clear"] and ap["crank_insertion"]["clear"]
            and ap["crank_approach"]["lowest_point_above_desk_mm"] > 0.0,
        "assembly path clear: hood from the rear": ap["hood_insertion"]["clear"]
        and ap["hood_insertion"]["lowest_point_above_desk_mm"] > 0.0,
        "assembly path clear: hood key from above": ap["key_insertion"]["clear"],
        "rig sweep: no collisions or penetrations": rep["rig_sweep"]["collisions"] == 0
        and rep["rig_sweep"]["mating_hits"] == 0,
        "printable without support (every production STL: reach <= 3 mm, no cantilever > 60 deg "
        "over 3 mm2; rig and coupons listed)": rep["printability"]["support_free"],
        "envelope within 195 mm target": rep["envelope"]["within_target"],
        "centre of mass inside footprint": rep["stability"]["com_inside_footprint"],
        "orientation error <= 5 deg": rep["fidelity"]["max_abs_error_deg"] <= 5.0,
    }
    ok = all(checks.values())
    return dict(ok=ok, checks=checks,
                status="DIGITAL CHECKS PASS (physical gates pending)" if ok else "BLOCKED")


def _arm_text(case: dict) -> str:
    """The crank arm's direction in a hood-seat case (only an axial knob force depends on it)."""
    arm = case.get("worst_arm_deg")
    return "-" if arm is None else f"{arm:.0f}"


def results_markdown(rep: dict) -> str:
    v, sw, m, e = rep["verdict"], rep["sweep"], rep["mesh"], rep["envelope"]
    mt, bc, sf, stx = rep["mesh_tolerance"], rep["bearer"], rep["surfaces"], rep["statics"]
    L = ["# Validation results (generated)", "",
         "Generated by `ouroboros validate`" + (" --quick" if rep["quick"] else "")
         + f" for version {rep['version']}.  Do not edit by hand; see `docs/VALIDATION.md` "
         "for method, limits and interpretation.", "",
         f"**Status: {v['status']}**", "", "| Check | Result |", "|---|---|"]
    ck = rep.get("checkpoint")
    if ck and ck["runs"] > 1:
        L[4:4] = [f"Assembled from {ck['runs']} runs of the same source code and configuration "
                  f"(checkpoint `{ck['fingerprint']}`, `ouroboros validate --checkpoint`): "
                  f"{len(ck['reused_stages'])} stages and {ck['reused_cases']} cases of the mesh and "
                  "tolerance checks were carried over from the earlier runs.", ""]
    L += [f"| {k} | {'PASS' if ok else 'FAIL'} |" for k, ok in v["checks"].items()]
    L += ["", "## Gear mesh (exact tooth solids, nominal pose)", "",
          f"- interference at nominal pose: {m['max_interference_mm3']:.4f} mm^3 (max over phases)",
          f"- free play at the crank: {m['play_mean_deg']:.3f} deg mean "
          f"(design {m['design_backlash_crank_deg']:.3f} deg; the pinion's crowning adds play towards "
          f"both ends of the face), ripple {m['play_ripple_deg']:.3f} deg",
          f"- transmission error: +/-{m['transmission_error_deg']:.3f} deg of crank", "",
          "| crank phase deg | interference mm^3 | play + deg | play - deg |", "|---|---|---|---|"]
    L += [f"| {r['phi_deg']:.2f} | {r['interference_mm3']:.4f} | {r['play_plus_deg']:.3f} | "
          f"{r['play_minus_deg']:.3f} |" for r in m["rows"]]
    L += ["", "## Bearer (pinion bearer cone on the ring lip, nominal pose)", "",
          f"- distance {bc['max_distance_mm']:.4f} mm (in contact), interference "
          f"{bc['max_interference_mm3']:.4f} mm^3", "",
          "## Mesh over the crank's tolerance poses", "",
          "Each case drives the crank train to one extreme inside its clearances: the pinion's "
          "pitch point up, down or sideways, a tilt, a yaw, a mix of tilt and yaw every 30 deg "
          "(`comb_*`), the end float, or the end float and then a tilt or a mix (`*_out`, "
          "`float_*`); round the direction with the least play in each of the two families (free "
          "float, full outward float) the mixes are then taken every 5 deg over +-25 deg "
          "(`dir_*`).  Bodies: the hex shaft (three translations, tilt and yaw); the pinion on "
          "it, shifting and rocking inside its hex bore's play; the sleeve, shifting, rocking and "
          "sliding on the shaft between the pinion hub and the crank arm.  The hood is clamped "
          "in the tower's V by its key, wherever it sits within its steps' axial play (a variable "
          "of each case, +-0.15 mm drawn).  The extreme is the "
          "solution of a linear programme over every gap between these bodies and what holds "
          "them that is under 1.2 mm at the nominal pose (from the meshes, faces sampled every "
          f"1.5 mm), with every clearance {mt['envelope_mm']:.2f} mm larger than drawn.  The "
          "rotor then tips about its roller line onto the bearer (or onto the tower notch), with "
          "both rollers back in their fits (same envelope), and turns to centre the teeth in their "
          "backlash (it is free to turn).  Interference includes a tip reaching the other gear's "
          "root land; the tip clearance is measured separately.", "",
          "| case | tilt deg | yaw deg | end float mm | rotor tip deg | interference mm^3 | "
          "min play deg | total play deg | tip clearance mm | notch gap mm | catcher gap mm | "
          "limited by |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    L += [f"| {k} | {c['tilt_deg']:+.3f} | {c['yaw_deg']:+.3f} | {c['end_float_mm']:+.3f} | "
          f"{c['tip_deg']:+.3f}{' (notch)' if c['on_notch'] else ''} | "
          f"{c['max_interference_mm3']:.4f} | {c['min_play_deg']:.3f} | {c['mean_total_play_deg']:.3f} | "
          f"{c['tip_clearance_mm']:.3f} | {c['notch_gap_mm']:.3f} | {c['catcher_gap_mm']:.3f} | "
          f"{'; '.join(c['limited_by'])} |"
          for k, c in mt["cases"].items()]
    rf = mt.get("refinement", {})
    if rf.get("phases"):
        p = rf["phases"]
        cen = {f: ", ".join(f"{a:.0f}" for a in rf[f].get("centres_deg", [rf[f]["sampled_worst_deg"]]))
               for f in ("free", "out")}
        L += ["", f"Direction refinement: every 5 deg over +-15 deg round the sampled directions with "
              f"the least play, {cen['free']} deg (free float) and {cen['out']} deg (outward float); "
              f"{len(rf['added'])} mixes added.  The case with the least play, {p['case']}, re-run at "
              f"{p['n_phase']} mesh phases: min play {p['min_play_deg']:.3f} deg, interference "
              f"{p['max_interference_mm3']:.4f} mm^3, tip clearance {p['tip_clearance_mm']:.3f} mm."]
    L += ["", f"Worst case: {mt['worst_case']} (min play {mt['min_play_deg']:.3f} deg); smallest tip "
          f"clearance {mt['min_tip_clearance_mm']:.3f} mm (required {mt['tip_required_mm']}); "
          f"smallest gap between the rim and the tower notch {mt['min_notch_gap_mm']:.3f} mm "
          f"(required {NOTCH_SERVICE_MIN}), and the bottom catcher {_min_catcher(mt):.3f} mm "
          f"(required {CATCHER_SERVICE_MIN}).  The ring lip never reaches the pinion's tooth heels "
          f"(largest lip/pinion overlap {mt['max_lip_interference_mm3']:.5f} mm^3); the rotor "
          "rests on the bearer in every case"
          + (f", except on the notch in {', '.join(mt['on_notch'])}" if mt["on_notch"] else "")
          + ".", "",
          "## Surface clearances of the contact pairs", "",
          f"Each contact zone (roller groove, rim; tooth flanks; bearer cone, lip) may touch only "
          f"its partner; every other zone pair must keep {sf['required_mm']} mm. "
          f"Method: {sf['method']}.", "",
          f"- minimum over the nominal pose and the crank's envelope poses (the same poses as the "
          f"mesh check, rollers back in their fits): {sf['min_mm']:.3f} mm", "",
          "| pose | min mm | where |", "|---|---|---|"]
    L += [f"| {k} | {c['min_mm']:.3f} | {c['worst']} |" for k, c in sf["cases"].items()]
    L += ["", "| zone pair (nominal) | distance mm |", "|---|---|"]
    rows = sorted(sf["nominal_rows"].items(), key=lambda kv: kv[1]["distance_mm"])
    seen = set()
    for k, r in rows:
        a_, b_ = k.split(" vs ")
        key = frozenset((a_, b_))
        if key in seen:
            continue
        seen.add(key)
        L.append(f"| {k} | {r['distance_mm']:.3f} |")
        if len(seen) >= 12:
            break
    hz = rep.get("housing")
    if hz:
        L += ["", "## Pinion against its housing (non-bearing surfaces)", "",
              f"The pinion's spigot and end face run in the cheek and are checked as running fits "
              f"in the sweep. Its other surfaces (teeth, bearer, collar, hub) must keep "
              f"{hz['required_mm']} mm from the tower and the hood at the nominal pose and at every "
              f"envelope crank pose (as in the mesh check). Method: {hz['method']}.", "",
              f"- minimum {hz['min_mm']:.3f} mm ({hz['worst']})"]
    sv, sn = stx["cases"]["service"], stx["cases"]["with_notch_stop"]
    sb = stx["cases"].get("service_bearer_friction")
    L += ["", "## Rotor seating (quasi-static, both crank directions)", "",
          f"Linear programme: can the rotor turn steadily on its two V rollers and the bearer "
          f"with all contact forces >= 0? One friction coefficient mu for everything: roller drag "
          f"factor {stx['roller_drag_factor']:.3f} x mu (pin and thrust friction brought out to "
          f"the rim, plus slip), tooth friction +mu, 0 or -mu along the tooth profile, "
          f"the tooth force on the drive flank or, when gravity overruns the crank, on the coast "
          f"flank. The bearer's static friction is not relied on. Worst over the rotor angle and "
          f"the centre of mass +/-{stx['com_shift_mm']} mm along the axis. Target: seated up to "
          f"mu {stx['target_mu']}.", "",
          f"- rotor {stx['rotor_mass_g']:.1f} g, centre of mass (rotor frame) "
          f"({stx['com_rt'][0]:.1f}, {stx['com_rt'][1]:.1f}, {stx['com_rt'][2]:.1f}) mm",
          f"- service contacts: nominal critical mu {sv['nominal_ccw']:.3f} (CCW) / "
          f"{sv['nominal_cw']:.3f} (CW); worst case {sv['worst']['critical_mu']:.3f} "
          f"(CoM {sv['worst']['com_dz_mm']:+.1f} mm, tooth friction {sv['worst']['tooth_sign']:+.0f} x mu, "
          f"{'CCW' if sv['worst']['sense'] > 0 else 'CW'})"]
    if sb:
        L.append(f"- the same, allowing the bearer's static friction: worst case "
                 f"{sb['worst']['critical_mu']:.3f}")
    L += [f"- with the tower notch as a stop: worst case {sn['worst']['critical_mu']:.3f}",
          f"- lightest seat at zero friction (each roller flank, the bearer): "
          f"{stx['min_seat_force_N']:.3f} N (required {stx['min_seat_required_N']} N)",
          f"- at mu 0.3: tooth force {stx['forces_at_mu_0_3']['ccw']['gear_N']:.2f} N (CCW), "
          f"{stx['forces_at_mu_0_3']['cw']['gear_N']:.2f} N (CW); bearer load "
          f"{stx['forces_at_mu_0_3']['ccw']['forces']['bearer']:.2f} / "
          f"{stx['forces_at_mu_0_3']['cw']['forces']['bearer']:.2f} N"]
    hs = rep.get("hood_seat")
    if hs:
        stk = hs["stroke"]
        L += ["", "## Hood key and hood seat", "",
              f"The key is pushed home with an assumed {hs['key_push_N']:.0f} N (about 3 kg). Its tapered "
              "face bears on the hood's band; its back bears on the stand at the ramp's edge and its tail "
              "on a narrow channel in the stand lower down, so the stand carries the key's tipping moment "
              "and the hood feels only the band. The hood and key are checked as rigid bodies with all six "
              "equilibrium equations each, every contact face as corner points with a friction pyramid, "
              "the band's normal force fixed at the preload (no gain from wedge jamming), and the knob "
              f"force in {hs['n_directions']} directions (also along the crank; an axial force with its "
              "couple about the crank arm, the arm in its worst direction). Friction is the same on "
              f"the key and the pads, over {hs['mu_range'][0]}-{hs['mu_range'][-1]}. Method: {hs['method']}.",
              "",
              "| mu | band force N | edge N | tail N | key bending MPa | self-locking x | stands at rest from mu "
              "| knob limit N | (frictionless pads) N | worst direction (x, y, z) | crank arm deg |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
        L += [f"| {m} | {c['key']['band_N']:.1f} | {c['key']['edge_N']:.1f} | {c['key']['tail_N']:.1f} | "
              f"{c['key']['bending_MPa']:.1f} | {c['key']['lock_factor']:.1f} | {c['rest_mu']:.3f} | "
              f"{c['knob_force_limit_N']:.2f} | {c['knob_force_limit_no_pad_friction_N']:.2f} | "
              f"{', '.join(f'{v:+.2f}' for v in c['worst_direction'])} | {_arm_text(c)} |"
              for m, c in hs["cases"].items()]
        L += ["", f"- required: {hs['required_N']:.2f} N on the knob ({hs['required_N'] / hs['cranking_force_N']:.0f} x "
              f"the largest cranking force, {hs['cranking_force_N']:.2f} N); the seat must stand at rest with "
              f"friction <= {hs['rest_mu_required']} (it needs {hs['rest_mu_max']:.3f}: only the wedge's "
              "self-locking)",
              f"- service loads (bearer + tooth force at mu 0.3, aligned with the knob's): spigot "
              f"{hs['service_load_N']['spigot']:.2f} N, journal {hs['service_load_N']['journal']:.2f} N",
              f"- the key's stroke from its drawn (first touch) position to the clamp: "
              f"{stk['travel_mm'][0]:.1f}-{stk['travel_mm'][1]:.1f} mm over mu "
              f"{hs['mu_range'][0]}-{hs['mu_range'][-1]} and E 2.5-3.5 GPa (estimate: the drawn gaps the "
              "key closes first, bending and bearing compliance), "
              f"+/-{stk['scatter_mm']:.1f} mm for 0.1 mm of print scatter: deepest {stk['deepest_mm']:.1f} mm "
              f"against the {stk['budget_mm']:.1f} mm budget (the taper leaves the band at "
              f"{stk['cover_mm']:.1f} mm, its start reaches the channel at {stk['channel_mm']:.1f} mm); the "
              f"T-head's underside ends {stk['head_with_scatter_mm'][0]:.1f}-"
              f"{stk['head_with_scatter_mm'][1]:.1f} mm above the roof, the pull hole's centre "
              f"{stk['hole_with_scatter_mm'][0]:.1f}-{stk['hole_with_scatter_mm'][1]:.1f} mm"]
    L += ["", "## Collision sweep (full repeat cycle)", "",
          f"- {sw['n_poses']} poses at {sw['step_deg_crank']:.1f} deg of crank over "
          f"{rep['kinematics']['repeat_period_crank_turns']:.0f} crank turns (one rotor turn), the "
          "rotor at rest with both rollers back in their fits and turned to centre its teeth in "
          "their backlash",
          f"- method: {sw['method']}, surface tolerance {sw['tessellation_tol']} mm, "
          f"{sw['triangles']} triangles; the stand is measured as `stand@main` and "
          "`stand@guards` (notch and catcher)",
          f"- collisions: {len(sw['collisions'])}; penetrations at contacts, fits or guards: "
          f"{len(sw['mating_hits'])}",
          f"- free pairs, global minimum: {sw['global_min']:.3f} mm ({sw['global_min_pair']})",
          f"- running fits, minimum: {sw['fits']['min']:.3f} mm; notch and catcher, minimum: "
          f"{sw['guards']['min']:.3f} mm", "",
          "| free part pair | min clearance mm | crank deg | instances |", "|---|---|---|---|"]
    L += [f"| {r['parts']} | {r['min_distance']:.3f} | {r['phi_deg']:.0f} | {r['instances']} |"
          for r in sw["by_part_pair"][:14]]
    L += ["", "| fit / guard pair | min distance mm |", "|---|---|"]
    L += [f"| {r['parts']} | {r['min_distance']:.3f} |"
          for r in sw["fits"]["by_part_pair"] + sw["guards"]["by_part_pair"]]
    L += ["", "## Tolerance cases (full cycle, coarse)", "",
          "| case | poses | free min mm | pair | fits min | guards min | collisions | penetrations |",
          "|---|---|---|---|---|---|---|---|"]
    L += [f"| {k} | {c['n_poses']} | {c['global_min']:.3f} | {c['pair']} | {c['fit_min']:.3f} | "
          f"{c['guard_min']:.3f} | {c['collisions']} | {len(c['mating_hits'])} |"
          for k, c in rep["tolerance_cases"].items()]
    L += ["", "Crank cases: the crank train at each extreme of its clearances (0.06 mm short of contact "
          "for the meshes), the rotor at rest on rollers and bearer, teeth centred in their backlash. "
          f"`lag_*_backlash`: the rotor turned through its backlash, stopping {BACKLASH_SHORT} mm "
          "short of tooth contact. `segments_yaw_*` / `segments_tilt_*`: every band segment turned "
          "about its tenon, or tilted about its seat pads, by its seat's print tolerance, "
          "neighbours in opposite senses, with the segment joints measured too:", "",
          "| case | joint min mm |", "|---|---|"]
    L += [f"| {k} | {c['joint_min']:.3f} |" for k, c in rep["tolerance_cases"].items()
          if c.get("joint_min") is not None]
    sp = rep.get("segment_play")
    if sp:
        L += ["", "## Band segment location", "",
              "Each segment's foot sits on the ring face on two pads at its joint end and on a "
              "radial V rib at its far end, in a V groove in the ring; the tusk key clamps between "
              "them, so all three stay loaded. The rib holds the segment along the ring and against "
              "turning about its tenon; pads and rib set its tilt. What is left is what a rib "
              "printed 0.05 mm off would give: across the groove at one end (yaw) or deeper or "
              "shallower (tilt about the pads). One segment turned or tilted, neighbours fixed. "
              f"Method: {sp['method']}.", "",
              f"- before the key is driven, the tenon alone allows +/-{sp['loose_yaw_deg']:.2f} deg",
              f"- clamped, the seat holds it to +/-{sp['fit_yaw_deg']:.2f} deg of yaw and "
              f"+/-{sp['fit_tilt_deg']:.2f} deg of tilt",
              f"- a segment first touches a neighbour at {sp['min_touch_yaw_deg']:.2f} deg of yaw "
              f"(required {sp['required_deg']:.2f}) and {sp['min_touch_tilt_deg']:.2f} deg of tilt "
              f"(required {sp['required_tilt_deg']:.2f}): twice the seat's tolerance", "",
              "| segment | yaw + deg | yaw - deg | tilt + deg | tilt - deg |", "|---|---|---|---|---|"]
        L += [f"| {r['segment']:02d} | {r['yaw_plus_deg']:.2f} | {r['yaw_minus_deg']:.2f} | "
              f"{r['tilt_plus_deg']:.2f} | {r['tilt_minus_deg']:.2f} |" for r in sp["rows"]]
    ap = rep["assembly_paths"]

    def _path(key, text):
        e_ = ap[key]
        extra = (f", lowest point {e_['lowest_point_above_desk_mm']:.1f} mm above the desk"
                 if "lowest_point_above_desk_mm" in e_ else "")
        return (f"- {text}: {'clear' if e_['clear'] else 'BLOCKED'}, "
                f"min clearance {e_['min_clearance_mm']:.2f} mm{extra}")

    L += ["", "## Assembly access (in assembly order)", ""]
    for k in sorted(x for x in ap if x.startswith("roller_")):
        L.append(_path(k, ("roller " + k.split("_")[1] + (" slid into its fork" if k.endswith("fork")
                                                           else " pin pushed in from the front")
                           + f", {ap[k]['travel_mm']:.0f} mm")))
    L += [_path("rotor_lowering", f"rotor lowered in its plane onto the rollers, "
                                  f"{ap['rotor_lowering']['travel_mm']:.0f} mm"),
          _path("crank_approach", f"crank brought in level from behind, "
                                  f"{ap['crank_approach']['straight_back_mm']:.0f} mm"),
          _path("crank_insertion", f"crank pushed up the ramp along the rotor axis into mesh, "
                                   f"{ap['crank_insertion']['travel_mm']:.0f} mm (the rotor rests "
                                   "on the notch, then rides up on the bearer)"),
          _path("hood_insertion", f"hood slid in level from behind, "
                                  f"{ap['hood_insertion']['travel_mm']:.0f} mm"),
          _path("key_insertion", f"hood key dropped in from above, "
                                 f"{ap['key_insertion']['travel_mm']:.0f} mm"),
          "", "Minimum clearances along the roller, pin, hood and key paths are their sliding fits."]
    pr = rep["printability"]
    L += ["", "## Printability without support (measured on the exported STLs)", "",
          "Two screens on every STL in its print pose. Layer on layer: the *reach* is the largest "
          "horizontal distance from newly printed material to material in the layer below (a "
          f"bridge of span L has reach L/2; up to {pr['ok_mm']:.0f} mm ordinary perimeters, up to "
          f"{pr['limit_mm']:.0f} mm a short bridge). Surface: down-facing facets steeper than "
          f"{pr['overhang_limit_deg']:.0f} deg from vertical, grouped into regions; a region rising "
          "over more than two layers is a *cantilever* (it droops) and must stay under "
          f"{pr['cantilever_limit_mm2']:.0f} mm^2.", "",
          f"- parts analysed: {len(pr['parts'])}; missing or stale files: {len(pr['missing'])}",
          f"- largest reach anywhere: {pr['max_reach_mm']:.2f} mm; largest cantilever region: "
          f"{pr['largest_cantilever_mm2']:.1f} mm^2", "",
          f"Wall thickness: rays from points over every face run inwards to the opposite face; "
          f"surface where the wall is under {pr['thin_limit_mm']} mm (about 1.5 extrusion widths) "
          f"is a sliver. Every functional part must have under {pr['thin_area_max_mm2']:.0f} mm^2 "
          f"of it. The stand and the hood keep knife edges where two cut volumes meet (rotor "
          f"keep-out against a roller pocket or the tower's cavities): they carry nothing and "
          f"print as a feathered edge; their area is listed. Thin features on the bed itself "
          f"(fillets meeting the first layer) are not counted.", "",
          "| STL | layers | max reach mm | steep area mm^2 | largest cantilever mm^2 | "
          "wall < limit mm^2 | thinnest mm | worst place (z, x, y) mm |",
          "|---|---|---|---|---|---|---|---|"]
    for name, r in sorted(pr["parts"].items(), key=lambda kv: -kv[1]["max_reach_mm"]):
        w = r["worst"][0] if r["worst"] else None
        o, tn = r["overhangs"], r["thin"]
        L.append(f"| {name} | {r['layers']} | {r['max_reach_mm']:.2f} | {o['steep_area_mm2']:.1f} | "
                 f"{o['largest_cantilever_mm2']:.1f} | {tn['thin_area_mm2']:.1f}"
                 + (" (edges)" if name in pr["thin_cosmetic_parts"] else "")
                 + f" | {tn['min_mm']:.2f} | "
                 + (f"{w['z']:.1f}, {w['x']:.1f}, {w['y']:.1f}" if w else "-") + " |")
    st, tq, fd, mp = rep["stability"], rep["torque"], rep["fidelity"], rep["mass"]
    L += ["", "## Envelope, mass, stability", "",
          f"- envelope incl. crank sweep: {e['size'][0]:.1f} x {e['size'][1]:.1f} x "
          f"{e['size'][2]:.1f} mm (target {e['target']:.0f}, limit {e['limit']:.1f})",
          f"- mass estimate: {mp['total_g']:.0f} g (" + ", ".join(
              f"{k} {val:.0f} g" for k, val in mp['by_group_g'].items()) + f"); {mp['method']}",
          f"- centre of mass: ({mp['com'][0]:.1f}, {mp['com'][1]:.1f}, {mp['com'][2]:.1f}) mm; "
          f"margin to the plinth rim {st['min_edge_margin_mm']:.1f} mm",
          f"- horizontal push at the top that starts tipping: {st['tip_push_at_top_N']:.2f} N",
          f"- downward force on the crank knob that starts tipping: "
          f"{st['tip_force_down_on_knob_N']:.1f} N", "",
          "## Hand torque estimate (seating model, assumed friction, not measured)", "",
          "| mu | crank torque N mm | handle force N |", "|---|---|---|"]
    L += [f"| {c['mu']} | {c['crank_torque_Nmm']:.1f} | {c['handle_force_N']:.2f} |"
          for c in tq["cases"] if c["crank_torque_Nmm"] is not None]
    L += ["", "## Orientation fidelity", "",
          f"- {fd['samples']} exact sections: max |error| {fd['max_abs_error_deg']:.3f} deg, "
          f"rms {fd['rms_error_deg']:.3f} deg (target <= 5 deg; flat-slat facet limit "
          f"{fd['facet_limit_deg']:.2f} deg)",
          f"- additional error from gear backlash: +/-{fd['backlash_error_deg']:.3f} deg",
          f"- method: {fd['method']}", "", "## Minimum features", ""]
    L += [f"- {k}: " + (" - ".join(f"{x:.2f}" for x in val) if isinstance(val, (list, tuple))
                        else f"{val:.2f}") for k, val in rep["min_features"].items()]
    L += ["", f"Run time {rep['seconds']:.0f} s."]
    return "\n".join(L) + "\n"


# --------------------------------------------------------------- render
def cmd_render(args) -> int:
    from PIL import Image
    from . import assembly as A, kinematics as K, render as R, rig as RG
    from .config import CFG
    rd = OUT / "renders"
    rd.mkdir(parents=True, exist_ok=True)
    period = K.repeat_period(CFG)
    size = (1280, 960)
    _log("[render] stills")
    for view in ("hero", "front", "three_q", "rear", "side", "mech", "top"):
        R.render_view(rd / f"view_{view}.png", 0.0, view, size, CFG)
    R.render_view(rd / "exploded.png", 0.0, ((560, -640, 520), (30, 30, 112), (0, 0, 1), 26),
                  size, CFG, explode=1.0)
    R.render_view(rd / "exploded_rear.png", 0.0, ((470, 600, 380), (40, 40, 95), (0, 0, 1), 26),
                  size, CFG, explode=1.0)
    R.render_section(rd / "section_mechanism.png", 0.0, size, CFG)
    sc = R.Scene(size=(1000, 750), cfg=CFG)
    sc.set_parts(RG.build(0.0, CFG))
    sc.camera(((330, -330, 260), (30, 10, 55), (0, 0, 1), 24))
    sc.save(rd / "rig.png")
    _log("[render] phase strip")
    tiles = []
    sc = R.Scene(size=(640, 480), cfg=CFG)
    for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
        sc.set_parts(A.build(frac * period, CFG))
        sc.camera("hero")
        tiles.append(Image.fromarray(sc.image()))
    strip = Image.new("RGB", (640 * 5, 480), "white")
    for i, t in enumerate(tiles):
        strip.paste(t, (640 * i, 0))
    strip.save(rd / "phases_0_90_180_270_360.png")
    _log("[render] contact sheet")
    n = 16
    sheet = Image.new("RGB", (480 * 4, 360 * 4), "white")
    sc = R.Scene(size=(480, 360), cfg=CFG)
    for i in range(n):
        sc.set_parts(A.build(period * i / n, CFG))
        sc.camera("hero")
        sheet.paste(Image.fromarray(sc.image()), (480 * (i % 4), 360 * (i // 4)))
    sheet.save(rd / "contact_sheet.png")
    if args.no_video:
        return 0
    _log("[render] animation frames")
    fd = OUT / "frames"
    if fd.exists():
        shutil.rmtree(fd)
    fd.mkdir(parents=True)
    nf = args.frames
    for name, view, sz in (("hero", "hero", (960, 720)), ("mech", "mech", (960, 720))):
        sc = R.Scene(size=sz, cfg=CFG)
        for i in range(nf):
            sc.set_parts(A.build(period * i / nf, CFG))
            sc.camera(view)
            sc.save(fd / f"{name}_{i:04d}.png")
        mp4 = rd / f"loop_{name}.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "24", "-i",
                        str(fd / f"{name}_%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        "-crf", "20", str(mp4)], check=True)
        if name == "hero":
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp4), "-vf",
                            "scale=480:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse",
                            str(rd / "loop_hero.gif")], check=True)
    shutil.rmtree(fd)
    _log("[render] done")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="ouroboros", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    v = sub.add_parser("validate")
    v.add_argument("--quick", action="store_true",
                   help="coarser sampling (minutes instead of about three hours)")
    v.add_argument("--checkpoint", metavar="DIR", help="save each stage and case under DIR as it "
                   "finishes; a stopped run continues with the same code (see checkpoint.py)")
    r = sub.add_parser("render")
    # 144 frames per repeat: 2.5 deg of rotor per frame, under half the 6 deg slat
    # pitch, so the seams read as moving forwards (no wagon-wheel effect); every
    # frame also goes into the GIF
    r.add_argument("--frames", type=int, default=144)
    r.add_argument("--no-video", action="store_true")
    a = sub.add_parser("all")
    a.add_argument("--quick", action="store_true")
    a.add_argument("--checkpoint", metavar="DIR")
    a.add_argument("--frames", type=int, default=144)
    a.add_argument("--no-video", action="store_true")
    args = ap.parse_args(argv)
    if args.cmd == "build":
        return cmd_build(args)
    if args.cmd == "validate":
        return cmd_validate(args)
    if args.cmd == "render":
        return cmd_render(args)
    rc = cmd_build(args)
    rc |= cmd_validate(args)
    rc |= cmd_render(args)
    return rc


if __name__ == "__main__":
    sys.exit(main())
