"""Stage-02 proof-of-mechanism sector rig.

Three full-scale stations (0, 1, 2) with the real crank stage.  Frame, base
and cover are CROPS of the production solids, and every moving part is the
production part, so each fit, bearing, mesh and phase relation exercised on
the rig is the one used in the full assembly:

  crank -> pinion -> spur ring (drive insert 0+) -> bevel mesh at vertex 0
        -> vane 1 -> bevel mesh at vertex 1 -> vane 2

It includes the tightest region of the design (pinion / drive insert /
bearing pillar / cover next to stations 0 and 1).
"""
from __future__ import annotations

import math
from dataclasses import replace
from functools import lru_cache

import cadquery as cq

from . import assembly as A
from . import parts_base as PB
from . import parts_drive as PD
from . import parts_frame as PF
from .config import CFG, Config

STATIONS = (0, 1, 2)
SECTOR_DEG = (-26.0, 97.0)        # ring angle range of the frame crop
BASE_X = (-40.0, 31.5)            # world x range of the base crop
COVER_X_MAX = 31.0
CRANK_ARM_X = 35.0


def rig_cfg(cfg: Config = CFG) -> Config:
    """Same design with the crank arm moved inboard (short rig shaft)."""
    return replace(cfg, layout=replace(cfg.layout, crank_arm_x=CRANK_ARM_X))


def _wedge(cfg: Config) -> cq.Shape:
    R = cfg.hoop_r_out + 40.0
    a0, a1 = SECTOR_DEG
    pts = [(0.0, 0.0)]
    for k in range(9):
        a = math.radians(a0 + (a1 - a0) * k / 8.0)
        pts.append((R * math.sin(a), -R * math.cos(a)))
    return (cq.Workplane("XY").polyline(pts).close().extrude(40).translate((0, 0, -20)).val())


def _xbox(x0: float, x1: float) -> cq.Shape:
    return (cq.Workplane("XY").box(x1 - x0, 600, 600)
            .translate((0.5 * (x0 + x1), 0, 0)).val())


@lru_cache(maxsize=None)
def rig_hoop(cfg: Config = CFG, side: int = +1) -> cq.Shape:
    return PF.hoop_half(cfg, side).intersect(_wedge(cfg))


@lru_cache(maxsize=None)
def rig_base(cfg: Config = CFG) -> cq.Shape:
    return PB.pedestal(cfg).intersect(_xbox(*BASE_X))


@lru_cache(maxsize=None)
def rig_cover(cfg: Config = CFG) -> cq.Shape:
    crop = PB.drive_cover(cfg).intersect(_xbox(-100.0, COVER_X_MAX))
    return max(crop.Solids(), key=lambda q: q.Volume())


A.EXTRA_BUILDERS.update({
    "rig_hoop_front": lambda c: rig_hoop(c, +1),
    "rig_hoop_rear": lambda c: rig_hoop(c, -1),
    "rig_base": rig_base,
    "rig_cover": rig_cover,
    "rig_crank": lambda c: PD.crankshaft(rig_cfg(c)),
    "rig_knob": lambda c: PD.knob(rig_cfg(c)),
})

_SWAP = {"hoop_front": "rig_hoop_front", "hoop_rear": "rig_hoop_rear",
         "pedestal": "rig_base", "drive_cover": "rig_cover",
         "crankshaft": "rig_crank", "knob": "rig_knob"}


def build(phi: float = 0.0, cfg: Config = CFG, explode: float = 0.0) -> list:
    """Rig part instances (same poses as in the full assembly)."""
    keep_ring = {f"{i:02d}" for i in STATIONS}
    a0, a1 = SECTOR_DEG
    key_ok = {f"KEY-{k + 1:02d}" for k, a in enumerate(cfg.key_angles_deg) if a0 < a < a1}
    out = []
    for p in A.build(phi, cfg, explode=explode):
        if p.part in ("vane", "vane_drive", "insert", "insert_drive"):
            if p.pid[4:6] not in keep_ring:
                continue
        elif p.part == "bowtie_key":
            if p.pid not in key_ok:
                continue
        elif p.pid in ("SLV-01", "PIN-C2"):
            continue
        if p.part in _SWAP:
            p = A.PartInst(p.pid, _SWAP[p.part], p.pose, p.color, p.moving, p.group)
        out.append(p)
    return out


def part_counts(cfg: Config = CFG) -> dict:
    counts: dict = {}
    for p in build(0.0, cfg):
        counts[p.part] = counts.get(p.part, 0) + 1
    return counts
