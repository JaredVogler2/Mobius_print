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
        self.verts: dict = {}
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
            self.verts[name] = V
            lo, hi = V.min(axis=0), V.max(axis=0)
            self.corners[name] = np.array(list(itertools.product(*zip(lo, hi))))
            self.ntri += len(T)
        return self.models[name]

    def share(self, other: "FastChecker") -> "FastChecker":
        """Reuse another checker's tessellations (same configuration)."""
        self.models, self.verts, self.corners = other.models, other.verts, other.corners
        return self

    def lowest_z(self, p) -> float:
        """Lowest world z of a part instance (exact on the mesh vertices)."""
        self._model(p.part)
        return float((self.verts[p.part] @ p.pose[:3, :3].T + p.pose[:3, 3])[:, 2].min())

    def _aabb(self, p):
        c = self.corners[p.part] @ p.pose[:3, :3].T + p.pose[:3, 3]
        return c.min(axis=0), c.max(axis=0)

    def check(self, phi: float, lag=None, margin: float = 4.0, parts=None,
              joints: bool = False) -> dict:
        """One pose.  Every pair of parts from different rigid groups whose
        boxes come within ``margin`` is measured and filed by its class
        (``analysis.classify``): contact pairs may touch but not penetrate;
        fit and guard pairs must keep their designed minimum; all others
        are free and go into ``pairs`` (the clearance minima).  With
        ``joints`` the band segments, which share the rotor's rigid group,
        are also measured against each other (``joints``)."""
        cfg = self.cfg
        parts = self.builder(phi, lag=lag) if parts is None else parts
        parts = AN.expand_for_check(parts)
        objs = [fcl.CollisionObject(self._model(p.part),
                                    fcl.Transform(np.ascontiguousarray(p.pose[:3, :3]),
                                                  np.ascontiguousarray(p.pose[:3, 3])))
                for p in parts]
        boxes = [self._aabb(p) for p in parts]
        lo = np.array([b[0] for b in boxes])
        hi = np.array([b[1] for b in boxes])
        out = {"phi": phi, "pairs": [], "collisions": [], "mating_hits": [], "fits": [],
               "guards": [], "contacts": [], "joints": []}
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
                    if joints and p.part.startswith("band_") and q.part.startswith("band_"):
                        hit = fcl.collide(objs[i], objs[j], self._creq, fcl.CollisionResult()) > 0
                        d = 0.0 if hit else float(fcl.distance(objs[i], objs[j], self._dreq,
                                                               fcl.DistanceResult()))
                        out["joints"].append((p.pid, q.pid, d))
                    continue                      # same rigid group: static_check
                hit = fcl.collide(objs[i], objs[j], self._creq, fcl.CollisionResult()) > 0
                if cls == "contact":
                    if hit:
                        out["mating_hits"].append((p.pid, q.pid, cls))
                    out["contacts"].append((p.pid, q.pid, 0.0))
                    continue
                d = 0.0 if hit else float(fcl.distance(objs[i], objs[j], self._dreq,
                                                       fcl.DistanceResult()))
                if cls in ("fit", "guard"):
                    out[cls + "s"].append((p.pid, q.pid, d))
                    if hit:
                        out["mating_hits"].append((p.pid, q.pid, cls))
                    continue
                if hit:
                    out["collisions"].append((p.pid, q.pid))
                out["pairs"].append((p.pid, q.pid, d))
        return out

    def sweep(self, phis, lag=None, margin: float = 4.0, progress=None,
              joints: bool = False) -> dict:
        t0 = time.time()
        joint_min = None
        inst_min: dict = {}
        type_min: dict = {}
        cls_min: dict = {"fits": {}, "guards": {}}
        collisions, mating = [], []
        parts0 = {p.pid: p.part for p in AN.expand_for_check(self.builder(0.0))}
        for k, phi in enumerate(phis):
            r = self.check(float(phi), lag=lag, margin=margin, joints=joints)
            for a, b, d in r["joints"]:
                if joint_min is None or d < joint_min[0]:
                    joint_min = (d, f"{a}|{b}", math.degrees(phi))
            for a, b, d in r["pairs"]:
                key = f"{a}|{b}"
                if key not in inst_min or d < inst_min[key][0]:
                    inst_min[key] = (d, float(phi))
                tkey = "|".join(sorted((parts0[a], parts0[b])))
                if tkey not in type_min or d < type_min[tkey][0]:
                    type_min[tkey] = (d, float(phi), key)
            for c in ("fits", "guards"):
                for a, b, d in r[c]:
                    tkey = "|".join(sorted((parts0[a], parts0[b])))
                    if tkey not in cls_min[c] or d < cls_min[c][tkey][0]:
                        cls_min[c][tkey] = (d, float(phi))
            collisions += [(a, b, math.degrees(phi)) for a, b in r["collisions"]]
            mating += [(a, b, c, math.degrees(phi)) for a, b, c in r["mating_hits"]]
            if progress:
                progress(k + 1, len(phis))
        ordered = sorted(type_min.items(), key=lambda kv: kv[1][0])

        def _cls(c):
            rows = [dict(parts=k, min_distance=v[0], phi_deg=math.degrees(v[1]))
                    for k, v in sorted(cls_min[c].items(), key=lambda kv: kv[1][0])]
            return dict(min=(rows[0]["min_distance"] if rows else None), by_part_pair=rows)

        return dict(
            method="FCL mesh distance", tessellation_tol=self.tol, triangles=self.ntri,
            n_poses=len(phis), seconds=time.time() - t0,
            global_min=(ordered[0][1][0] if ordered else None),
            global_min_pair=(ordered[0][1][2] if ordered else None),
            by_part_pair=[dict(parts=k, min_distance=v[0], phi_deg=math.degrees(v[1]),
                               instances=v[2]) for k, v in ordered],
            closest_instances=[dict(pair=k, min_distance=v[0], phi_deg=math.degrees(v[1]))
                               for k, v in sorted(inst_min.items(), key=lambda kv: kv[1][0])[:40]],
            fits=_cls("fits"), guards=_cls("guards"),
            joints=(None if joint_min is None else
                    dict(min=joint_min[0], pair=joint_min[1], phi_deg=joint_min[2])),
            collisions=collisions, mating_hits=mating)


def _walk(fc: "FastChecker", cfg: Config, who, offsets, absent=(), ring_follows: bool = False) -> dict:
    """Move a set of parts (part ids and/or group names in ``who``) rigidly
    through ``offsets`` (world vectors, mm) and check every pose against
    everything else.  Stops at the first collision.  With ``ring_follows``
    the rotor rests where it really would at each step: on the bearer of
    the moving pinion, or on the tower notch once the pinion has gone; it
    is free to turn, so its teeth stay centred in the backlash."""
    from . import frames as F
    from . import tolerance as TL
    who = (who,) if isinstance(who, str) else tuple(who)
    worst, lowest = None, None
    for off in offsets:
        rd = lag = None
        if ring_follows:                          # the rotor rests where it would and, being
            rd = TL.ring_follow(F.trans(off), cfg)[0]     # free to turn, keeps its teeth
            lag = TL.ring_lag(F.trans(off), rd, cfg)      # centred between the pinion's
        seat = TL.roller_seat(cfg) if ring_follows else None
        parts = [p for p in A.build(0.0, cfg, ring_delta=rd, lag=lag, roller_seat=seat)
                 if p.pid not in absent and p.group not in absent]
        walked = [p for p in parts if p.pid in who or p.group in who]
        for p in walked:
            p.pose = F.trans(off) @ p.pose
            p.group, p.moving = "walk", True      # checked against its own former group too
        c = fc.check(0.0, parts=parts)
        ids = {p.pid for p in walked}
        hits = [h for h in c["collisions"] + c["mating_hits"] if h[0] in ids or h[1] in ids]
        if hits:
            return dict(clear=False, min_clearance_mm=worst, lowest_point_mm=lowest,
                        first_hit=dict(offset_mm=[float(v) for v in off], hits=hits[:3]))
        d = min([x[2] for x in c["pairs"] if x[0] in ids or x[1] in ids] or [99.0])
        worst = d if worst is None else min(worst, d)
        z = min(fc.lowest_z(p) for p in walked)
        lowest = z if lowest is None else min(lowest, z)
    return dict(clear=True, min_clearance_mm=worst, lowest_point_mm=lowest)


def assembly_paths(fc: "FastChecker", cfg: Config = CFG, reach: float = 40.0,
                   step: float = 0.5) -> dict:
    """Assembly access, checked on the meshes, in assembly order.

    1. Rollers: each slides into its fork from the rotor side; its pin goes
       in from the front (rotor, crank, hood absent).
    2. Rotor: with the crank, hood and pin absent, the assembled rotor is
       lowered in its own plane onto the rollers, coming from the upper
       side away from the crank tower (``stand.rotor_path_dir``).
    3. Crank approach: it comes in level from behind.
    4. Crank into mesh: it slides up the tower ramp along the rotor axis
       (the only direction in which a bevel pair can engage) over
       ``stand.CRANK_SLOT_TRAVEL``; the rotor rests on the notch until the
       bearer cone meets its lip and lifts it onto the pinion.
    5. Hood: slides in level from behind over the seated crank.
    6. Hood key: drops in from above through the hood into the stand.
    A path is clear when no pose along it shows a collision."""
    from . import frames as F
    from . import stand as S
    out = {}
    steps = np.arange(step, reach + 1e-9, step)
    y_hat, z_hat = np.array([0.0, 1.0, 0.0]), np.array([0.0, 0.0, 1.0])
    RW = F.rotor_to_world(cfg)
    up = S.rotor_path_dir(cfg)
    later = ("rotor", "crank", "CAP-01", "HKY-01")

    def entry(r, **kw):
        e = dict(clear=r["clear"], min_clearance_mm=r["min_clearance_mm"], **kw)
        if not r["clear"]:
            e["first_hit"] = r["first_hit"]
        return e

    for k in range(len(cfg.roller.angles_deg)):
        inward = RW[:3, :3] @ (-F.e_r(S.roller_polar(k, cfg)))
        r = _walk(fc, cfg, (f"ROL-{k + 1:02d}",), [s_ * inward for s_ in np.arange(step, 16.0 + 1e-9, step)],
                  absent=later + (f"PIN-R{k + 1}",))
        out[f"roller_{k + 1}_into_fork"] = entry(r, travel_mm=16.0)
        fwd = RW[:3, :3] @ F.E_Z                  # the pin enters from the front
        lpin = S.roller_pin_len(cfg) + 3.0
        r = _walk(fc, cfg, (f"PIN-R{k + 1}",), [s_ * fwd for s_ in np.arange(step, lpin + 1e-9, step)],
                  absent=later)
        out[f"roller_{k + 1}_pin"] = entry(r, travel_mm=lpin)
    r = _walk(fc, cfg, "rotor", [s_ * up for s_ in steps], absent=("crank", "CAP-01", "HKY-01"))
    out["rotor_lowering"] = entry(r, travel_mm=reach)
    d_load, slot = S.load_dir(cfg), S.CRANK_SLOT_TRAVEL
    r = _walk(fc, cfg, "crank", [s_ * d_load for s_ in np.arange(step, slot + 1e-9, step)],
              absent=("CAP-01", "HKY-01"), ring_follows=True)
    out["crank_insertion"] = entry(r, travel_mm=slot)
    back = 80.0
    r = _walk(fc, cfg, "crank", [slot * d_load + t * y_hat for t in np.arange(0.0, back + 1e-9, step)],
              absent=("CAP-01", "HKY-01"), ring_follows=True)
    out["crank_approach"] = entry(r, slot_travel_mm=slot, straight_back_mm=back,
                                  lowest_point_above_desk_mm=r["lowest_point_mm"])
    r = _walk(fc, cfg, ("CAP-01",), [s_ * y_hat for s_ in steps], absent=("HKY-01",))
    out["hood_insertion"] = entry(r, travel_mm=reach, lowest_point_above_desk_mm=r["lowest_point_mm"])
    lift = S.key_geom(cfg)["length"] + 5.0
    r = _walk(fc, cfg, ("HKY-01",), [s_ * z_hat for s_ in np.arange(step, lift + 1e-9, step)])
    out["key_insertion"] = entry(r, travel_mm=lift)
    return out
