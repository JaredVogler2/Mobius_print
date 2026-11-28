"""Dense collision sweep on tessellated solids (FCL bounding-volume trees).

Role in the verification stack
  * ``fastcheck``  -- every part instance of the full assembly, every pose,
    at fine crank steps: mesh-based minimum distances (chordal tolerance
    ``tol`` per surface, so reported gaps are accurate to ~2*tol).
  * ``analysis``   -- exact OpenCascade distances / boolean volumes for gear
    meshes and for confirming the worst cases found here.

A sampled sweep is evidence, not a proof of continuous clearance: between
samples the smallest gaps could be marginally smaller (see docs/VALIDATION).
"""
from __future__ import annotations

import itertools
import math
import time

import fcl
import numpy as np

from . import analysis as AN
from . import assembly as A
from .config import CFG, Config


class FastChecker:
    def __init__(self, cfg: Config = CFG, tol: float = 0.02, ang: float = 0.12,
                 builder=None):
        """``builder(phi, lag=...)`` returns the part instances to check
        (default: the full assembly)."""
        self.cfg, self.tol, self.ang = cfg, tol, ang
        self.builder = builder or (lambda phi, lag=None: A.build(phi, cfg, lag=lag))
        self.models: dict = {}
        self.corners: dict = {}
        self.ntri = 0
        self._dreq = fcl.DistanceRequest(enable_nearest_points=True)
        self._creq = fcl.CollisionRequest(num_max_contacts=1, enable_contact=False)

    def _model(self, name: str):
        if name not in self.models:
            verts, tris = A.part_shape(name, self.cfg).tessellate(self.tol, self.ang)
            V = np.array([v.toTuple() for v in verts], dtype=float)
            T = np.array(tris, dtype=np.int64)
            m = fcl.BVHModel()
            m.beginModel(len(V), len(T))
            m.addSubModel(V, T)
            m.endModel()
            self.models[name] = m
            lo, hi = V.min(axis=0), V.max(axis=0)
            self.corners[name] = np.array(list(itertools.product(*zip(lo, hi))))
            self.ntri += len(T)
        return self.models[name]

    def _aabb(self, p):
        c = self.corners[p.part] @ p.pose[:3, :3].T + p.pose[:3, 3]
        return c.min(axis=0), c.max(axis=0)

    def check(self, phi: float, lag=None, margin: float = 4.0, parts=None) -> dict:
        """One pose.  Returns non-mating pair distances (< margin box gap)
        and the list of intended-contact pairs found interpenetrating."""
        cfg = self.cfg
        parts = self.builder(phi, lag=lag) if parts is None else parts
        objs = [fcl.CollisionObject(self._model(p.part),
                                    fcl.Transform(np.ascontiguousarray(p.pose[:3, :3]),
                                                  np.ascontiguousarray(p.pose[:3, 3])))
                for p in parts]
        boxes = [self._aabb(p) for p in parts]
        lo = np.array([b[0] for b in boxes])
        hi = np.array([b[1] for b in boxes])
        out = {"phi": phi, "pairs": [], "collisions": [], "mating_hits": []}
        n = len(parts)
        for i in range(n):
            gap = np.maximum(np.maximum(lo[i] - hi[i + 1:], lo[i + 1:] - hi[i]), 0.0)
            near = np.nonzero(np.linalg.norm(gap, axis=1) <= margin)[0] + i + 1
            for j in near:
                p, q = parts[i], parts[j]
                if not (p.moving or q.moving):
                    continue
                cls = AN.classify(p, q, cfg)
                if cls == "rigid":
                    continue                      # same rigid group: static_check
                hit = fcl.collide(objs[i], objs[j], self._creq, fcl.CollisionResult()) > 0
                if cls is not None:
                    if hit:
                        out["mating_hits"].append((p.pid, q.pid, cls))
                    continue
                if hit:
                    out["collisions"].append((p.pid, q.pid))
                    out["pairs"].append((p.pid, q.pid, 0.0))
                else:
                    d = fcl.distance(objs[i], objs[j], self._dreq, fcl.DistanceResult())
                    out["pairs"].append((p.pid, q.pid, float(d)))
        return out

    def sweep(self, phis, lag=None, margin: float = 4.0, progress=None) -> dict:
        t0 = time.time()
        inst_min: dict = {}
        type_min: dict = {}
        collisions, mating = [], []
        parts0 = {p.pid: p.part for p in self.builder(0.0)}
        for k, phi in enumerate(phis):
            r = self.check(float(phi), lag=lag, margin=margin)
            for a, b, d in r["pairs"]:
                key = f"{a}|{b}"
                if key not in inst_min or d < inst_min[key][0]:
                    inst_min[key] = (d, float(phi))
                tkey = "|".join(sorted((parts0[a], parts0[b])))
                if tkey not in type_min or d < type_min[tkey][0]:
                    type_min[tkey] = (d, float(phi), key)
            collisions += [(a, b, math.degrees(phi)) for a, b in r["collisions"]]
            mating += [(a, b, c, math.degrees(phi)) for a, b, c in r["mating_hits"]]
            if progress:
                progress(k + 1, len(phis))
        ordered = sorted(type_min.items(), key=lambda kv: kv[1][0])
        return dict(
            method="FCL mesh distance", tessellation_tol=self.tol, triangles=self.ntri,
            n_poses=len(phis), seconds=time.time() - t0,
            global_min=(ordered[0][1][0] if ordered else None),
            global_min_pair=(ordered[0][1][2] if ordered else None),
            by_part_pair=[dict(parts=k, min_distance=v[0], phi_deg=math.degrees(v[1]),
                               instances=v[2]) for k, v in ordered],
            closest_instances=[dict(pair=k, min_distance=v[0], phi_deg=math.degrees(v[1]))
                               for k, v in sorted(inst_min.items(), key=lambda kv: kv[1][0])[:40]],
            collisions=collisions, mating_hits=mating)


ROTOR_PATH_DEG = 30.0


def assembly_paths(fc: "FastChecker", cfg: Config = CFG, reach: float = 40.0,
                   step: float = 0.5) -> dict:
    """Assembly access, checked on the meshes.

    1. Rotor: with the crank absent, the assembled rotor is lowered in its
       own plane into the three shoes, coming from the upper side away from
       the crank tower (``ROTOR_PATH_DEG`` off the in-plane vertical).
    2. Crank: with the rotor seated and the rear plug absent, the crank
       assembly is pushed along the rotor axis into mesh (the only direction
       in which a bevel pair can engage).
    A path is clear when no pose along it shows a collision."""
    from . import frames as F
    from . import stand as S
    out = {}
    # in the rotor plane, upwards and 30 deg away from the crank tower: this
    # leaves all three shoes radially and moves the ring away from the tower
    a = math.radians(ROTOR_PATH_DEG)
    RW = F.rotor_to_world(cfg)
    up = -math.sin(a) * RW[:3, 0] + math.cos(a) * RW[:3, 1]
    worst, clear = None, True
    for s_ in np.arange(step, reach + 1e-9, step):
        parts = [p for p in A.build(0.0, cfg) if p.group != "crank"
                 and p.pid not in ("CAP-01", "PIN-C1")]
        for p in parts:
            if p.group == "rotor":
                p.pose = F.trans(s_ * up) @ p.pose
        c = fc.check(0.0, parts=parts)
        if c["collisions"] or c["mating_hits"]:
            clear = False
            out["rotor_first_hit"] = dict(travel_mm=float(s_), hits=(c["collisions"] + c["mating_hits"])[:3])
            break
        d = min([x[2] for x in c["pairs"]] or [99.0])
        worst = d if worst is None else min(worst, d)
    out["rotor_lowering"] = dict(clear=clear, travel_mm=reach, min_clearance_mm=worst)
    d_load = S.load_dir(cfg)
    worst, clear = None, True
    for s_ in np.arange(step, reach + 1e-9, step):
        parts = [p for p in A.build(0.0, cfg) if p.pid not in ("CAP-01", "PIN-C1")]
        for p in parts:
            if p.group == "crank":
                p.pose = F.trans(s_ * d_load) @ p.pose
        c = fc.check(0.0, parts=parts)
        if c["collisions"] or c["mating_hits"]:
            clear = False
            out["crank_first_hit"] = dict(travel_mm=float(s_), hits=(c["collisions"] + c["mating_hits"])[:3])
            break
        d = min([x[2] for x in c["pairs"]] or [99.0])
        worst = d if worst is None else min(worst, d)
    out["crank_insertion"] = dict(clear=clear, travel_mm=reach, min_clearance_mm=worst)
    return out
