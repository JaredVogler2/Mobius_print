"""Stage-02 proof-of-mechanism sector rig.

A 150-degree sector of the real track ring carrying three real band
segments, on the right V roller and the pinion's bearer cone, driven by the
real crank stage.  Ring and stand are CROPS of the production solids; all
other parts are the production parts.  The rig exercises every fit and
mesh of the design:

  crank -> spigot + journal -> pinion -> bevel ring teeth, bearer on lip
  ring rim on a V roller, in the tower notch
  ring slots -> tusk tenons -> band segments (joint gaps, numbering)

The free end of the sector is steadied by hand, so the rig shows fits,
mesh and bearer, not the rotor's seating (that is commissioning stage 3).

The sector can be cranked through about +/- 25 degrees of rotor travel
(about 0.7 crank turn each way) before a tooth-less end reaches the pinion.
"""
from __future__ import annotations

import math
from functools import lru_cache

import cadquery as cq

from . import assembly as A
from . import band as B
from . import stand as S
from . import track as T
from .config import CFG, Config

SECTOR_POLAR_DEG = (-118.0, 32.0)   # ring sector kept (rotor polar angle)
STAND_X_MIN = -24.0                 # stand crop: keeps catcher post + right roller fork + tower
TRAVEL_DEG = 25.0                   # usable rotor travel each way


def rig_segments(cfg: Config = CFG) -> tuple:
    """Indices of the band segments whose tenon slot lies in the sector,
    limited to three neighbours."""
    a0, a1 = SECTOR_POLAR_DEG
    ks = []
    for k in range(cfg.band.n_seg):
        th = math.degrees(B.seg_range(k, cfg)[0])
        th = (th + 180.0) % 360.0 - 180.0
        if a0 + 6.0 < th < a1 - 6.0:
            ks.append((th, k))
    return tuple(k for _, k in sorted(ks)[-3:])       # the three nearest the pinion


@lru_cache(maxsize=None)
def rig_ring(cfg: Config = CFG) -> cq.Shape:
    R = cfg.track.r_out + 20.0
    a0, a1 = SECTOR_POLAR_DEG
    pts = [(0.0, 0.0)] + [(R * math.cos(math.radians(a)), R * math.sin(math.radians(a)))
                          for a in [a0 + (a1 - a0) * i / 10.0 for i in range(11)]]
    wedge = (cq.Workplane("XY").polyline(pts).close().extrude(80).translate((0, 0, -90)).val())
    return T.track_ring(cfg).intersect(wedge)


@lru_cache(maxsize=None)
def rig_stand(cfg: Config = CFG) -> cq.Shape:
    box = (cq.Workplane("XY").box(400, 600, 600).translate((STAND_X_MIN + 200, 0, 0)).val())
    crop = S.stand(cfg).intersect(box)
    return max(crop.Solids(), key=lambda q: q.Volume())


A.EXTRA_BUILDERS.update({"rig_ring": rig_ring, "rig_stand": rig_stand})


def build(phi: float = 0.0, cfg: Config = CFG, explode: float = 0.0) -> list:
    """Rig part instances (same poses as in the full assembly)."""
    ks = rig_segments(cfg)
    keep = {f"BND-{k + 1:02d}" for k in ks} | {f"KEY-{k + 1:02d}" for k in ks}
    out = []
    for p in A.build(phi, cfg, explode=explode):
        if p.pid.startswith(("BND-", "KEY-")) and p.pid not in keep:
            continue
        if p.pid in ("ROL-01", "PIN-R1"):              # the left fork is cropped away
            continue
        if p.part == "track_ring":
            p = A.PartInst(p.pid, "rig_ring", p.pose, p.color, p.moving, p.group)
        elif p.part == "stand":
            p = A.PartInst(p.pid, "rig_stand", p.pose, p.color, p.moving, p.group)
        out.append(p)
    return out


def part_counts(cfg: Config = CFG) -> dict:
    counts: dict = {}
    for p in build(0.0, cfg):
        counts[p.part] = counts.get(p.part, 0) + 1
    return counts
