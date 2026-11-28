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
    EX.write_json(dict(version=CFG.version, units="mm", status="PRINT-READY PROVISIONAL "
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
    _log(f"[build] done in {time.time() - t0:.0f} s; parts with problems: {bad or 'none'}")
    return 1 if bad else 0


# ------------------------------------------------------------- validate
def cmd_validate(args) -> int:
    from . import (analysis as AN, assembly as A, fastcheck as FC, kinematics as K,
                   metrics as M, rig as RG)
    from .config import CFG
    rep_dir = OUT / "reports"
    rep_dir.mkdir(parents=True, exist_ok=True)
    quick = args.quick
    rep: dict = dict(version=CFG.version, quick=quick, config=CFG.as_dict())
    t0 = time.time()
    _log("[validate] kinematics")
    rep["kinematics"] = dict(closure=K.closure(CFG), mobility=K.mobility(CFG),
                             backlash=K.backlash(CFG), ratio=CFG.gear.ratio,
                             repeat_period_crank_turns=K.repeat_period(CFG) / (2 * math.pi),
                             drive_graph=K.drive_graph(CFG))
    _log("[validate] solids")
    rep["solids"] = {n: dict(valid=bool(A.part_shape(n).isValid()),
                             solids=len(A.part_shape(n).Solids()),
                             volume_mm3=float(A.part_shape(n).Volume()))
                     for n in A.PART_BUILDERS}
    _log("[validate] bevel mesh on solids")
    rep["mesh"] = AN.bevel_mesh_check(CFG, n_phase=3 if quick else 6)
    _log("[validate] joints (static)")
    rep["joints"] = AN.static_check(CFG)
    _log("[validate] collision sweep")
    fc = FC.FastChecker(CFG)
    period = K.repeat_period(CFG)
    step = math.radians(10.0 if quick else 2.0)
    phis = np.linspace(0.0, period, int(round(period / step)), endpoint=False)
    prog = lambda k, n: (k % 150 == 0) and _log(f"    {k}/{n}")
    rep["sweep"] = fc.sweep(phis, progress=prog)
    rep["sweep"]["step_deg_crank"] = math.degrees(step)
    b = math.radians(K.backlash(CFG)["mesh_rotor_deg"])
    c = CFG.fits.sliding * 1.4
    cases = {"lag_plus_backlash": dict(lag=+b), "lag_minus_backlash": dict(lag=-b),
             "rotor_axial_plus": dict(shift=[0, 0, c]), "rotor_axial_minus": dict(shift=[0, 0, -c]),
             "rotor_radial_down": dict(shift=[0, -c, 0]), "rotor_radial_up": dict(shift=[0, c, 0]),
             "rotor_side": dict(shift=[c, 0, 0])}
    rep["tolerance_cases"] = {}
    cstep = math.radians(30.0 if quick else 10.0)
    coarse = np.linspace(0.0, period, int(round(period / cstep)), endpoint=False)
    for name, kw in cases.items():
        fcx = FC.FastChecker(CFG, builder=lambda phi, lag=None, kw=kw: A.build(
            phi, CFG, lag=kw.get("lag"), rotor_shift=kw.get("shift")))
        fcx.share(fc)                                            # share tessellations
        r = fcx.sweep(coarse)
        rep["tolerance_cases"][name] = dict(
            n_poses=r["n_poses"], global_min=r["global_min"], pair=r["global_min_pair"],
            collisions=len(r["collisions"]),
            mating_hits=sorted({(a, b_, c_) for a, b_, c_, _ in r["mating_hits"]}))
        _log(f"    {name}: min {r['global_min']:.3f} collisions {len(r['collisions'])}")
    _log("[validate] assembly paths")
    rep["assembly_paths"] = FC.assembly_paths(fc, CFG)
    _log("[validate] rig sweep")
    fr = FC.FastChecker(CFG, builder=lambda phi, lag=None: RG.build(phi, CFG))
    span = math.radians(RG.TRAVEL_DEG) * CFG.gear.ratio
    r = fr.sweep(np.arange(-span, span + 1e-9, math.radians(4.0)))
    rep["rig_sweep"] = dict(n_poses=r["n_poses"], global_min=r["global_min"],
                            pair=r["global_min_pair"], collisions=len(r["collisions"]),
                            mating_hits=len(r["mating_hits"]))
    _log("[validate] printability of the exported STLs (support-free, layer on layer)")
    rep["printability"] = printability_report(0.2 if quick else 0.12)
    _log("[validate] envelope / mass / stability / torque / fidelity")
    rep["envelope"] = M.envelope(CFG, step_deg=12.0 if quick else 4.0)
    rep["mass"] = M.mass_properties(CFG)
    rep["stability"] = M.stability(CFG)
    rep["torque"] = M.torque_estimate(CFG)
    rep["tooth_strength"] = M.tooth_strength(CFG)
    rep["fidelity"] = M.orientation_fidelity(CFG)
    rep["min_features"] = M.min_features(CFG)
    rep["seconds"] = time.time() - t0
    rep["verdict"] = verdict(rep)
    (rep_dir / "validation.json").write_text(json.dumps(rep, indent=1, default=float))
    (ROOT / "docs" / "VALIDATION_RESULTS.md").write_text(results_markdown(rep))
    _log(f"[validate] {rep['verdict']['status']} in {rep['seconds']:.0f} s")
    for k, v in rep["verdict"]["checks"].items():
        _log(f"    {'PASS' if v else 'FAIL'}  {k}")
    return 0 if rep["verdict"]["ok"] else 1


def printability_report(pixel: float) -> dict:
    """Layer-on-layer support analysis of every STL that `ouroboros build`
    exported (production parts, rig-only parts, coupons), tied to the
    manifests by SHA-256."""
    from . import exporters as EX, printability as PR
    out: dict = {"parts": {}, "missing": [], "limit_mm": PR.REACH_LIMIT, "ok_mm": PR.REACH_OK}
    sets = [(OUT / "release", lambda m: m["parts"]), (OUT / "rig", lambda m: m["rig_only_parts"]),
            (ROOT / "calibration", lambda m: m["parts"])]
    for folder, pick in sets:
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
            r["file"] = str(stl.relative_to(ROOT))
            out["parts"][name] = r
            _log(f"    {name:28s} max reach {r['max_reach_mm']:.2f} mm")
    out["max_reach_mm"] = max((r["max_reach_mm"] for r in out["parts"].values()), default=None)
    out["support_free"] = (not out["missing"] and bool(out["parts"])
                           and out["max_reach_mm"] <= PR.REACH_LIMIT)
    return out


def verdict(rep: dict) -> dict:
    sw = rep["sweep"]
    checks = {
        "half-twist closure": rep["kinematics"]["closure"]["half_twist"]
        and rep["kinematics"]["closure"]["direction_reverses"],
        "single degree of freedom": rep["kinematics"]["mobility"]["dof"] == 1,
        "all parts valid single solids": all(v["valid"] and v["solids"] == 1 and v["volume_mm3"] > 0
                                             for v in rep["solids"].values()),
        "bevel mesh: no interference": rep["mesh"]["max_interference_mm3"] < 1e-3,
        "bevel mesh: transmission error < 0.2 deg crank": rep["mesh"]["transmission_error_deg"] < 0.2,
        "joints: no interference": all(j["interference_mm3"] < 1e-3 for j in rep["joints"]),
        "sweep: no collisions": len(sw["collisions"]) == 0,
        "sweep: no penetration at running fits": len(sw["mating_hits"]) == 0,
        "sweep: min clearance >= 1.0 mm": sw["global_min"] is not None and sw["global_min"] >= 1.0,
        "tolerance cases: no collisions": all(c["collisions"] == 0
                                              for c in rep["tolerance_cases"].values()),
        "tolerance cases: min clearance >= 0.5 mm": all(c["global_min"] >= 0.5
                                                        for c in rep["tolerance_cases"].values()),
        "assembly path clear: rotor into shoes": rep["assembly_paths"]["rotor_lowering"]["clear"],
        "assembly path clear: crank into mesh": rep["assembly_paths"]["crank_insertion"]["clear"],
        "assembly path clear: crank approach from the rear":
            rep["assembly_paths"]["crank_approach"]["clear"]
            and rep["assembly_paths"]["crank_approach"]["lowest_point_above_desk_mm"] > 0.0,
        "assembly path clear: hood from the rear":
            rep["assembly_paths"]["hood_insertion"]["clear"]
            and rep["assembly_paths"]["hood_insertion"]["lowest_point_above_desk_mm"] > 0.0,
        "assembly path clear: cap pin from above": rep["assembly_paths"]["pin_insertion"]["clear"],
        "rig sweep: no collisions": rep["rig_sweep"]["collisions"] == 0
        and rep["rig_sweep"]["mating_hits"] == 0,
        "printable without support (every STL, reach <= 3 mm)": rep["printability"]["support_free"],
        "envelope within 195 mm target": rep["envelope"]["within_target"],
        "centre of mass inside footprint": rep["stability"]["com_inside_footprint"],
        "orientation error <= 5 deg": rep["fidelity"]["max_abs_error_deg"] <= 5.0,
    }
    ok = all(checks.values())
    return dict(ok=ok, checks=checks,
                status="DIGITAL CHECKS PASS (physical gates pending)" if ok else "BLOCKED")


def results_markdown(rep: dict) -> str:
    v, sw, m, e = rep["verdict"], rep["sweep"], rep["mesh"], rep["envelope"]
    L = ["# Validation results (generated)", "",
         "Generated by `ouroboros validate`" + (" --quick" if rep["quick"] else "")
         + f" for version {rep['version']}.  Do not edit by hand; see `docs/VALIDATION.md` "
         "for method, limits and interpretation.", "",
         f"**Status: {v['status']}**", "", "| Check | Result |", "|---|---|"]
    L += [f"| {k} | {'PASS' if ok else 'FAIL'} |" for k, ok in v["checks"].items()]
    L += ["", "## Gear mesh (exact solids)", "",
          f"- interference at nominal pose: {m['max_interference_mm3']:.4f} mm^3 (max over phases)",
          f"- free play at the crank: {m['play_mean_deg']:.3f} deg mean "
          f"(design {m['design_backlash_crank_deg']:.3f} deg), ripple {m['play_ripple_deg']:.3f} deg",
          f"- transmission error: +/-{m['transmission_error_deg']:.3f} deg of crank", "",
          "| crank phase deg | interference mm^3 | play + deg | play - deg |", "|---|---|---|---|"]
    L += [f"| {r['phi_deg']:.2f} | {r['interference_mm3']:.4f} | {r['play_plus_deg']:.3f} | "
          f"{r['play_minus_deg']:.3f} |" for r in m["rows"]]
    L += ["", "## Collision sweep (full repeat cycle)", "",
          f"- {sw['n_poses']} poses at {sw['step_deg_crank']:.1f} deg of crank over "
          f"{rep['kinematics']['repeat_period_crank_turns']:.0f} crank turns (one rotor turn)",
          f"- method: {sw['method']}, surface tolerance {sw['tessellation_tol']} mm, "
          f"{sw['triangles']} triangles",
          f"- collisions between non-mating parts: {len(sw['collisions'])}",
          f"- penetrations at running fits: {len(sw['mating_hits'])}",
          f"- global minimum clearance: {sw['global_min']:.3f} mm ({sw['global_min_pair']})", "",
          "| part pair | min clearance mm | crank deg | instances |", "|---|---|---|---|"]
    L += [f"| {r['parts']} | {r['min_distance']:.3f} | {r['phi_deg']:.0f} | {r['instances']} |"
          for r in sw["by_part_pair"][:14]]
    L += ["", "## Tolerance cases", "", "| case | poses | min clearance mm | pair | collisions |",
          "|---|---|---|---|---|"]
    L += [f"| {k} | {c['n_poses']} | {c['global_min']:.3f} | {c['pair']} | {c['collisions']} |"
          for k, c in rep["tolerance_cases"].items()]
    ap = rep["assembly_paths"]

    def _path(key, text):
        e = ap[key]
        extra = (f", lowest point {e['lowest_point_above_desk_mm']:.1f} mm above the desk"
                 if "lowest_point_above_desk_mm" in e else "")
        return (f"- {text}: {'clear' if e['clear'] else 'BLOCKED'}, "
                f"min clearance {e['min_clearance_mm']:.2f} mm{extra}")

    L += ["", "## Assembly access (in assembly order)", "",
          _path("rotor_lowering", f"rotor lowered in its plane into the shoes, "
                                  f"{ap['rotor_lowering']['travel_mm']:.0f} mm"),
          _path("crank_approach", f"crank brought in level from behind, "
                                  f"{ap['crank_approach']['straight_back_mm']:.0f} mm"),
          _path("crank_insertion", f"crank pushed up the ramp along the rotor axis into mesh, "
                                   f"{ap['crank_insertion']['travel_mm']:.0f} mm"),
          _path("hood_insertion", f"hood slid in level from behind, "
                                  f"{ap['hood_insertion']['travel_mm']:.0f} mm"),
          _path("pin_insertion", f"cap pin dropped in from above, "
                                 f"{ap['pin_insertion']['travel_mm']:.0f} mm"),
          "", "Minimum clearances along the hood and pin paths are their sliding fits."]
    pr = rep["printability"]
    L += ["", "## Printability without support (measured on the exported STLs)", "",
          "Every layer of every STL is compared with the layer below it; the *reach* is the "
          "largest horizontal distance from newly printed material to material in the layer "
          f"below (a bridge of span L has reach L/2). Up to {pr['ok_mm']:.0f} mm is covered by "
          f"ordinary perimeters; up to {pr['limit_mm']:.0f} mm is a short bridge or ledge; "
          "more would need support.", "",
          f"- parts analysed: {len(pr['parts'])}; missing or stale files: {len(pr['missing'])}",
          f"- largest reach anywhere: {pr['max_reach_mm']:.2f} mm", "",
          "| STL | layers | max reach mm | area with reach > 1 mm, mm^2 | worst place (z, x, y) mm |",
          "|---|---|---|---|---|"]
    for name, r in sorted(pr["parts"].items(), key=lambda kv: -kv[1]["max_reach_mm"]):
        w = r["worst"][0] if r["worst"] else None
        L.append(f"| {name} | {r['layers']} | {r['max_reach_mm']:.2f} | "
                 f"{r['area_reach_over_1mm_mm2']:.1f} | "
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
          "## Hand torque estimate (assumed friction, not measured)", "",
          "| mu | crank torque N mm | handle force N |", "|---|---|---|"]
    L += [f"| {c['mu']} | {c['crank_torque_Nmm']:.1f} | {c['handle_force_N']:.2f} |"
          for c in tq["cases"]]
    L += ["", "## Orientation fidelity", "",
          f"- {fd['samples']} exact sections: max |error| {fd['max_abs_error_deg']:.3f} deg, "
          f"rms {fd['rms_error_deg']:.3f} deg (target <= 5 deg; flat-slat facet limit "
          f"{fd['facet_limit_deg']:.2f} deg)",
          f"- additional error from gear backlash: +/-{fd['backlash_error_deg']:.3f} deg",
          f"- method: {fd['method']}", "", "## Minimum features", ""]
    L += [f"- {k}: {val:.2f}" for k, val in rep["min_features"].items()]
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
                            "fps=12,scale=480:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse",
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
    v.add_argument("--quick", action="store_true", help="coarser sampling (minutes instead of ~20)")
    r = sub.add_parser("render")
    r.add_argument("--frames", type=int, default=120)
    r.add_argument("--no-video", action="store_true")
    a = sub.add_parser("all")
    a.add_argument("--quick", action="store_true")
    a.add_argument("--frames", type=int, default=120)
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
