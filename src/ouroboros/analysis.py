"""Exact (OpenCascade) verification on the real solids: gear mesh
conjugacy/backlash, intended-contact table, static joint checks.

Pair classification (parts of one rigid group never move relative to each
other and are checked once by ``static_check``):
  mesh     pinion <-> track ring teeth
  bearing  ring V rim in the stand shoes; crank sleeve in tower / cap
  None     everything else across groups: must keep positive clearance
"""
from __future__ import annotations

import itertools
import math

import numpy as np

from . import assembly as A
from . import frames as F
from . import kinematics as K
from .config import CFG, Config

RING = ("track_ring", "rig_ring")
STAND = ("stand", "rig_stand")
MESH = {frozenset(("pinion", r)) for r in RING}
BEARING = ({frozenset((r, s)) for r in RING for s in STAND}
           | {frozenset(("crank_sleeve", s)) for s in STAND}
           | {frozenset(("crank_sleeve", "crank_cap"))})


def classify(p, q, cfg: Config = CFG) -> str | None:
    key = frozenset((p.part, q.part))
    if p.group == q.group:
        return "rigid"
    if key in MESH:
        return "mesh"
    if key in BEARING:
        return "bearing"
    return None


def interference_volume(sa, sb) -> float:
    try:
        c = sa.intersect(sb)
        return float(c.Volume()) if c.isValid() else float("nan")
    except Exception:
        return float("nan")


def _free_play(make_b, shape_a, limit: float, vol_tol: float = 1e-4, iters: int = 11):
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


def bevel_mesh_check(cfg: Config = CFG, n_phase: int = 5) -> dict:
    """Conjugacy / backlash test of the crank stage on the real solids.

    For phases across one pinion tooth pitch: (1) interference volume at the
    nominal kinematic pose, (2) free play of the pinion in both senses with
    the rotor held.  Constant, symmetric free play == constant velocity
    ratio (no transmission error) and correct tooth phasing."""
    ring = A.part_shape("track_ring", cfg)
    pin = A.part_shape("pinion", cfg)
    pitch = 2 * math.pi / cfg.gear.z_pinion
    ax = F.crank_axis_world(cfg)
    base = F.frame([0.0, ax[1], ax[2]], [1, 0, 0], [0, 1, 0])
    rows = []
    for k in range(n_phase):
        phi = k * pitch / n_phase
        R_ = ring.moved(F.to_location(A.rotor_pose(phi, cfg)))

        def make_b(d, phi=phi):
            pose = base @ F.rot([1, 0, 0], K.crank_shaft_angle(phi, cfg) + d)
            return pin.moved(F.to_location(pose))

        v = interference_volume(R_, make_b(0.0))
        plus, minus = _free_play(make_b, R_, math.radians(5.0))
        rows.append(dict(phi_deg=math.degrees(phi), interference_mm3=v,
                         play_plus_deg=math.degrees(plus), play_minus_deg=math.degrees(minus)))
    tot = [r["play_plus_deg"] + r["play_minus_deg"] for r in rows]
    asym = [r["play_plus_deg"] - r["play_minus_deg"] for r in rows]
    return dict(rows=rows,
                design_backlash_crank_deg=math.degrees(cfg.gear.backlash / cfg.gear.r_pinion),
                play_mean_deg=float(np.mean(tot)), play_ripple_deg=float(np.ptp(tot)),
                transmission_error_deg=float(0.5 * np.ptp(asym)),
                max_interference_mm3=float(max(r["interference_mm3"] for r in rows)))


def static_check(cfg: Config = CFG, margin: float = 1.5) -> list[dict]:
    """Pairs inside one rigid group (joints): interference volume must be
    zero -- every fit is modelled with its clearance."""
    parts = A.build(0.0, cfg)
    boxes = []
    for p in parts:
        bb = p.shape_world(cfg).BoundingBox()
        boxes.append((np.array([bb.xmin, bb.ymin, bb.zmin]), np.array([bb.xmax, bb.ymax, bb.zmax])))
    out = []
    for i, j in itertools.combinations(range(len(parts)), 2):
        p, q = parts[i], parts[j]
        if p.group != q.group:
            continue
        d = np.maximum(np.maximum(boxes[i][0] - boxes[j][1], boxes[j][0] - boxes[i][1]), 0.0)
        if float(np.linalg.norm(d)) > margin:
            continue
        v = interference_volume(p.shape_world(cfg), q.shape_world(cfg))
        out.append(dict(a=p.pid, b=q.pid, group=p.group, interference_mm3=v))
    return out
