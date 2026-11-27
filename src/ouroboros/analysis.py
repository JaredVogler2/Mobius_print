"""Solid-level verification: gear mesh checks and collision sweeps.

All checks operate on the actual CadQuery solids placed with the transforms
from ``assembly.build`` (the same instances that are rendered/exported).

Pair classification
  mesh     intended gear tooth contact      (bevel pair, crank spur pair)
  bearing  intended running fit             (journal in bore / thrust faces)
  joint    intended rigid/located contact   (fork, hex, keys, pins, saddle)
  None     non-mating: must keep a positive clearance at every pose
"""
from __future__ import annotations

import itertools
import math
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from . import assembly as A
from . import frames as F
from . import kinematics as K
from .config import CFG, Config

# ---- intended-contact table (documented exclusions) ----------------------
STATIC_JOINTS = {
    frozenset(p) for p in [
        ("hoop_front", "hoop_rear"), ("hoop_front", "bowtie_key"),
        ("hoop_rear", "bowtie_key"), ("hoop_front", "pedestal"),
        ("hoop_rear", "pedestal"), ("pin_lug", "pedestal"),
        ("pin_lug", "hoop_front"), ("pin_lug", "hoop_rear"),
        ("drive_cover", "pedestal"), ("pin_cover", "pedestal"),
        ("pin_cover", "drive_cover"), ("crankshaft", "pinion_sleeve"),
        ("crankshaft", "side_sleeve"), ("crankshaft", "knob"),
        ("crankshaft", "pin_shaft"), ("pinion_sleeve", "pin_shaft")]}
BEARINGS = {
    frozenset(p) for p in [
        ("pinion_sleeve", "pedestal"), ("pinion_sleeve", "drive_cover"),
        ("side_sleeve", "pedestal"), ("side_sleeve", "drive_cover")]}


def classify(p: A.PartInst, q: A.PartInst, cfg: Config = CFG) -> str | None:
    """Return the intended-contact class of a pair, or None (non-mating)."""
    n = cfg.ring.n
    a, b = p.part, q.part
    key = frozenset((a, b))
    ins = ("insert", "insert_drive")
    van = ("vane", "vane_drive")
    hoop = ("hoop_front", "hoop_rear")

    def st(x):                       # station index and end of an instance
        return int(x.pid[4:6]), (x.pid[6:7] or "")

    if a in ins and b in ins:
        (i, ei), (j, ej) = st(p), st(q)
        if ei == "P" and ej == "M" and (i + 1) % n == j:
            return "mesh"
        if ej == "P" and ei == "M" and (j + 1) % n == i:
            return "mesh"
        return None
    if (a in ins and b in van) or (a in van and b in ins):
        return "joint" if st(p)[0] == st(q)[0] else None
    if (a in ins and b in hoop) or (a in hoop and b in ins):
        return "bearing"
    if key == frozenset(("pinion_sleeve", "insert_drive")):
        return "mesh"
    if key in STATIC_JOINTS:
        return "joint"
    if key in BEARINGS:
        return "bearing"
    return None


# ---- geometry helpers ------------------------------------------------------
_BB_CACHE: dict = {}


def _local_corners(part: str, cfg: Config) -> np.ndarray:
    key = (part, id(cfg))
    if key not in _BB_CACHE:
        bb = A.part_shape(part, cfg).BoundingBox()
        _BB_CACHE[key] = np.array(list(itertools.product(
            (bb.xmin, bb.xmax), (bb.ymin, bb.ymax), (bb.zmin, bb.zmax))))
    return _BB_CACHE[key]


def world_aabb(p: A.PartInst, cfg: Config = CFG) -> tuple[np.ndarray, np.ndarray]:
    c = F.apply(p.pose, _local_corners(p.part, cfg))
    return c.min(axis=0), c.max(axis=0)


def aabb_gap(a, b) -> float:
    d = np.maximum(np.maximum(a[0] - b[1], b[0] - a[1]), 0.0)
    return float(np.linalg.norm(d))


def min_distance(sa, sb) -> float:
    return float(sa.distance(sb))


def interference_volume(sa, sb) -> float:
    try:
        c = sa.intersect(sb)
        return float(c.Volume()) if c.isValid() else float("nan")
    except Exception:
        return float("nan")


# ---- pose-level check -------------------------------------------------------
def check_pose(phi: float, cfg: Config = CFG, margin: float = 3.0,
               lag=None, pid_filter=None, mesh_volume: bool = False) -> dict:
    """Exact check of one pose.

    Non-mating pairs whose boxes come within ``margin`` get an exact minimum
    distance.  Intended-contact pairs optionally get an interference volume
    (must be zero: clearance fits and backlash are modelled in the CAD).
    """
    parts = A.build(phi, cfg, lag=lag)
    if pid_filter is not None:
        parts = [p for p in parts if pid_filter(p)]
    boxes = [world_aabb(p, cfg) for p in parts]
    shapes: dict = {}

    def shape(k):
        if k not in shapes:
            shapes[k] = parts[k].shape_world(cfg)
        return shapes[k]

    out = {"phi": phi, "pairs": [], "intended": []}
    for i, j in itertools.combinations(range(len(parts)), 2):
        p, q = parts[i], parts[j]
        if not (p.moving or q.moving):
            continue                      # static-static checked once elsewhere
        if aabb_gap(boxes[i], boxes[j]) > margin:
            continue
        cls = classify(p, q, cfg)
        if cls is None:
            d = min_distance(shape(i), shape(j))
            out["pairs"].append((p.pid, q.pid, d))
        elif mesh_volume:
            v = interference_volume(shape(i), shape(j))
            out["intended"].append((p.pid, q.pid, cls, v))
    return out


def _worker(args):
    phi, margin, lag, mesh_volume, base_only = args
    flt = None
    if base_only:
        near = {f"{k:02d}" for k in (0, 1, 2, CFG.ring.n - 1, CFG.ring.n - 2)}
        flt = lambda p: (p.group != "ring") or (p.moving and p.pid[4:6] in near)
    return check_pose(phi, CFG, margin, lag, flt, mesh_volume)


def sweep(phis, margin: float = 3.0, lag=None, mesh_volume: bool = False,
          workers: int = 4, base_only: bool = False, progress=None) -> dict:
    """Collision sweep over crank angles.  Returns per-pair minima."""
    t0 = time.time()
    jobs = [(float(p), margin, lag, mesh_volume, base_only) for p in phis]
    res = []
    if workers <= 1:
        for k, j in enumerate(jobs):
            res.append(_worker(j))
            if progress:
                progress(k + 1, len(jobs))
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            for k, r in enumerate(ex.map(_worker, jobs, chunksize=1)):
                res.append(r)
                if progress:
                    progress(k + 1, len(jobs))
    pair_min: dict = {}
    intended_max: dict = {}
    for r in res:
        for a, b, d in r["pairs"]:
            k = f"{a}|{b}"
            if k not in pair_min or d < pair_min[k][0]:
                pair_min[k] = (d, r["phi"])
        for a, b, cls, v in r["intended"]:
            k = f"{a}|{b}"
            if k not in intended_max or v > intended_max[k][1]:
                intended_max[k] = (cls, v, r["phi"])
    ordered = sorted(pair_min.items(), key=lambda kv: kv[1][0])
    return dict(n_poses=len(jobs), seconds=time.time() - t0, margin=margin,
                pair_min=[dict(pair=k, min_distance=v[0], phi_deg=math.degrees(v[1]))
                          for k, v in ordered],
                intended=[dict(pair=k, kind=v[0], max_interference_mm3=v[1],
                               phi_deg=math.degrees(v[2]))
                          for k, v in sorted(intended_max.items())],
                global_min=(ordered[0][1][0] if ordered else None),
                global_min_pair=(ordered[0][0] if ordered else None))


# ---- gear mesh checks ---------------------------------------------------------
def _free_play(make_b, shape_a, limit: float, vol_tol: float = 1e-4, iters: int = 10):
    """Bisection on the extra rotation of B (either sense) until it starts
    to interfere with A.  Returns (plus, minus) in rad."""
    out = []
    for sgn in (+1, -1):
        lo, hi = 0.0, limit
        for _ in range(iters):
            mid = 0.5 * (lo + hi)
            if interference_volume(shape_a, make_b(sgn * mid)) > vol_tol:
                hi = mid
            else:
                lo = mid
        out.append(lo)
    return tuple(out)


def bevel_mesh_check(cfg: Config = CFG, vertex: int = 0, n_phase: int = 6) -> dict:
    """Conjugacy / backlash test on the real insert solids at one vertex.

    For phases across one tooth pitch: (1) interference volume at the
    nominal kinematic pose, (2) free play of the driven gear in both senses.
    Constant, symmetric free play == constant velocity ratio."""
    ins = A.part_shape("insert", cfg)
    step = cfg.twist_step
    pitch = 2 * math.pi / cfg.bevel.z
    rows = []
    for k in range(n_phase):
        a0 = k * pitch / n_phase
        A_ = ins.moved(F.to_location(F.vane_pose(vertex, a0, cfg)
                                     @ F.gear_frame_in_station(+1, cfg)))

        def make_b(d, a0=a0):
            m = F.vane_pose(vertex + 1, a0 + step + d, cfg) @ F.gear_frame_in_station(-1, cfg)
            return ins.moved(F.to_location(m))

        v = interference_volume(A_, make_b(0.0))
        plus, minus = _free_play(make_b, A_, math.radians(4.0))
        rows.append(dict(phase_deg=math.degrees(a0), interference_mm3=v,
                         play_plus_deg=math.degrees(plus),
                         play_minus_deg=math.degrees(minus)))
    tot = [r["play_plus_deg"] + r["play_minus_deg"] for r in rows]
    asym = [r["play_plus_deg"] - r["play_minus_deg"] for r in rows]
    return dict(rows=rows, design_backlash_deg=math.degrees(cfg.bevel.backlash / cfg.bevel.r_pitch),
                play_mean_deg=float(np.mean(tot)), play_ripple_deg=float(np.ptp(tot)),
                transmission_error_deg=float(0.5 * np.ptp(asym)),
                max_interference_mm3=float(max(r["interference_mm3"] for r in rows)))


def spur_mesh_check(cfg: Config = CFG, n_phase: int = 6) -> dict:
    """Same test for the crank stage (pinion vs spur ring on the drive
    insert), using the kinematic phasing of ``kinematics.crank_shaft_angle``."""
    pitch_phi = 2 * math.pi / cfg.drive.z_pinion      # crank angle per tooth
    rows = []
    for k in range(n_phase):
        phi = k * pitch_phi / n_phase
        parts = {p.pid: p for p in A.build(phi, cfg)}
        ring = parts[K.insert_id(0, +1, cfg)].shape_world(cfg)
        pin = parts["PNS-01"]
        base = A.PB.crank_frame_world(cfg)

        def make_b(d, phi=phi):
            pose = base @ F.rot([1, 0, 0], K.crank_shaft_angle(phi, cfg) + d)
            return A.part_shape("pinion_sleeve", cfg).moved(F.to_location(pose))

        v = interference_volume(ring, make_b(0.0))
        plus, minus = _free_play(make_b, ring, math.radians(6.0))
        rows.append(dict(phi_deg=math.degrees(phi), interference_mm3=v,
                         play_plus_deg=math.degrees(plus),
                         play_minus_deg=math.degrees(minus)))
    tot = [r["play_plus_deg"] + r["play_minus_deg"] for r in rows]
    asym = [r["play_plus_deg"] - r["play_minus_deg"] for r in rows]
    return dict(rows=rows, play_mean_deg=float(np.mean(tot)),
                play_ripple_deg=float(np.ptp(tot)),
                transmission_error_deg=float(0.5 * np.ptp(asym)),
                max_interference_mm3=float(max(r["interference_mm3"] for r in rows)))


# ---- symmetry-reduced vertex sweep ---------------------------------------------
def vertex_sweep(cfg: Config = CFG, step_deg: float = 1.0, vertex: int = 0) -> dict:
    """Clearances of everything meeting at one vertex over a full repeat
    (vane half turn), at ``step_deg`` of VANE rotation (= 2x that of crank).

    Bodies: fin+knuckle unit (journal cavity filled, so only its outer skin
    is tested against the gears), a local arc of the hoop, the two inserts
    and the two vanes.  All 12 vertices are congruent, so this covers every
    seam of the ring; full-assembly spot checks confirm the symmetry."""
    from . import parts_frame as PF
    import cadquery as cq
    loc = F.to_location(F.vertex_frame(vertex, cfg))
    skin = PF.knuckle_solid(cfg).fuse(PF.fin_solid(cfg)).clean()
    slab = cq.Workplane("XY").box(40, 60, 2 * cfg.hoop.half_t).val()
    skin = skin.intersect(slab).moved(loc)
    th = math.degrees(F.theta(vertex + 0.5, cfg))
    arc = (cq.Workplane("XY").circle(cfg.hoop_r_out).circle(cfg.hoop_r_in)
           .extrude(2 * cfg.hoop.half_t).translate((0, 0, -cfg.hoop.half_t)).val())
    wedge = (cq.Workplane("XY").polyline([(0, 0), (-70, -120), (70, -120)]).close()
             .extrude(20).translate((0, 0, -10)).val()
             .rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), th))
    arc = arc.intersect(wedge)
    ins = A.part_shape("insert", cfg)
    # insert without its journal (journal/knuckle is a bearing pair)
    core = cq.Workplane("XY").circle(0.5 * cfg.insert.flange_d + 0.45).extrude(
        cfg.insert.thrust_z + 0.01).val()
    ins_nj = ins.cut(core)
    vane = A.part_shape("vane", cfg)
    names = ["fin-insertA", "fin-insertB", "fin-vaneA", "fin-vaneB", "hoop-vaneA",
             "hoop-vaneB", "hoop-insertA", "vaneA-vaneB", "vaneA-insertB", "vaneB-insertA"]
    mins = {k: (1e9, None) for k in names}
    n = int(round(180.0 / step_deg))
    for k in range(n):
        a0 = math.radians(k * step_deg)
        pa = F.vane_pose(vertex, a0, cfg)
        pb = F.vane_pose(vertex + 1, a0 + cfg.twist_step, cfg)
        iA = ins_nj.moved(F.to_location(pa @ F.gear_frame_in_station(+1, cfg)))
        iB = ins_nj.moved(F.to_location(pb @ F.gear_frame_in_station(-1, cfg)))
        vA, vB = vane.moved(F.to_location(pa)), vane.moved(F.to_location(pb))
        vals = [skin.distance(iA), skin.distance(iB), skin.distance(vA), skin.distance(vB),
                arc.distance(vA), arc.distance(vB), arc.distance(iA),
                vA.distance(vB), vA.distance(iB), vB.distance(iA)]
        for nm, d in zip(names, vals):
            if d < mins[nm][0]:
                mins[nm] = (float(d), k * step_deg)
    return dict(step_deg_vane=step_deg, n_poses=n,
                minima={k: dict(min_distance=v[0], vane_angle_deg=v[1]) for k, v in mins.items()},
                global_min=min(v[0] for v in mins.values()))


def static_check(cfg: Config = CFG, margin: float = 2.0) -> list[dict]:
    """Static-vs-static pairs: joints must not interpenetrate, everything
    else must have positive clearance.  Run once (pose independent)."""
    parts = [p for p in A.build(0.0, cfg) if not p.moving]
    boxes = [world_aabb(p, cfg) for p in parts]
    out = []
    for i, j in itertools.combinations(range(len(parts)), 2):
        if aabb_gap(boxes[i], boxes[j]) > margin:
            continue
        p, q = parts[i], parts[j]
        sa, sb = p.shape_world(cfg), q.shape_world(cfg)
        cls = classify(p, q, cfg)
        v = interference_volume(sa, sb)
        d = None if cls else min_distance(sa, sb)
        out.append(dict(a=p.pid, b=q.pid, kind=cls or "non-mating",
                        interference_mm3=v, min_distance=d))
    return out
