"""Full assembly: every physical part with its world transform at a given
crank angle.  The same list feeds CAD export, collision analysis and
rendering, so what is rendered is exactly what is checked."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable

import cadquery as cq
import numpy as np

from . import frames as F
from . import kinematics as K
from . import layout as L
from . import parts_base as PB
from . import parts_core as PC
from . import parts_drive as PD
from . import parts_frame as PF
from .config import CFG, Config

I4 = np.eye(4)


@dataclass
class PartInst:
    pid: str                      # stable instance id, e.g. "VAN-03"
    part: str                     # unique part (design) name, e.g. "vane"
    pose: np.ndarray              # part-local -> world (4x4)
    color: str                    # colour group name (config.Colors field)
    moving: bool = False
    group: str = ""               # sub-assembly: ring / drive / base

    def shape_world(self, cfg: Config = CFG) -> cq.Shape:
        return part_shape(self.part, cfg).moved(F.to_location(self.pose))


# unique part designs -> builders (local frame documented in each module)
PART_BUILDERS: dict[str, Callable] = {
    "vane": lambda c: PC.vane(c),
    "vane_drive": lambda c: PC.vane(c, drive=True),
    "insert": lambda c: PC.insert(c),
    "insert_drive": lambda c: PC.insert(c, drive=True),
    "hoop_front": lambda c: PF.hoop_half(c, +1),
    "hoop_rear": lambda c: PF.hoop_half(c, -1),
    "bowtie_key": lambda c: PF.bowtie_key(c),
    "pedestal": lambda c: PB.pedestal(c),
    "drive_cover": lambda c: PB.drive_cover(c),
    "pinion_sleeve": lambda c: PD.pinion_sleeve(c),
    "crankshaft": lambda c: PD.crankshaft(c),
    "side_sleeve": lambda c: PD.side_sleeve(c),
    "knob": lambda c: PD.knob(c),
    "pin_lug": lambda c: PD.pin(c.hoop.lug_pin_d, lug_pin_len(c)),
    "pin_cover": lambda c: PD.pin(c.drive.cover_pin_d, cover_pin_len(c)),
    "pin_shaft": lambda c: PD.pin(c.drive.xpin_d, c.drive.journal_d - 0.3),
}

EXTRA_BUILDERS: dict[str, Callable] = {}      # rig / coupon parts register here
_SHAPE_CACHE: dict = {}


def part_shape(name: str, cfg: Config = CFG) -> cq.Shape:
    key = (name, id(cfg))
    if key not in _SHAPE_CACHE:
        builder = PART_BUILDERS.get(name) or EXTRA_BUILDERS[name]
        _SHAPE_CACHE[key] = builder(cfg)
    return _SHAPE_CACHE[key]


def lug_pin_len(cfg: Config = CFG) -> float:
    return 2 * (cfg.hoop.half_t + cfg.fits.sliding + cfg.layout.saddle_wall) + 1.0


def cover_pin_len(cfg: Config = CFG) -> float:
    y0, y1 = PB.cover_pin_span(cfg)
    return (y1 - y0) + 2.0                # 2 mm proud at the rear (pull tab)


def vane_color(i: int, cfg: Config = CFG) -> str:
    return "blue" if (i % cfg.ring.n) < cfg.ring.n // 2 else "purple"


def crank_pose(phi: float, cfg: Config = CFG) -> np.ndarray:
    return PB.crank_frame_world(cfg) @ F.rot([1, 0, 0], K.crank_shaft_angle(phi, cfg))


def build(phi: float = 0.0, cfg: Config = CFG, lag: np.ndarray | None = None,
          explode: float = 0.0) -> list[PartInst]:
    """All part instances at crank angle ``phi`` (rad).

    ``lag``: optional per-vane orientation offsets (rad, added to beta) used
    for backlash / tolerance studies.  ``explode`` > 0 spreads the
    sub-assemblies for the exploded view (visualisation only)."""
    n = cfg.ring.n
    RW = F.ring_to_world(cfg)
    ex = explode
    RWf = F.trans([0, -22.0 * ex, 8.0 * ex]) @ RW          # front half forward
    RWr = F.trans([0, 0.0, 0.0]) @ RW
    RWm = F.trans([0, -11.0 * ex, 4.0 * ex]) @ RW          # moving ring
    up = F.trans([0, 0, 55.0 * ex])
    out: list[PartInst] = []
    add = out.append

    add(PartInst("PED-01", "pedestal", F.trans([0, 0, -40.0 * ex]), "charcoal", group="base"))
    add(PartInst("CVR-01", "drive_cover", F.trans([0, 30.0 * ex, 30.0 * ex]), "gray", group="base"))
    add(PartInst("HOP-F", "hoop_front", up @ RWf, "charcoal", group="ring"))
    add(PartInst("HOP-R", "hoop_rear", up @ RWr, "charcoal", group="ring"))

    for k, a in enumerate(cfg.key_angles_deg):        # bow-tie keys
        th = math.radians(a)
        Lk = cfg.hoop.key_depth - 0.3
        org = (cfg.hoop_r_out - Lk + 14.0 * ex) * F.e_r(th)
        m = F.frame(org, F.e_t(th), F.E_Z)                  # X tangent, Y axis
        add(PartInst(f"KEY-{k + 1:02d}", "bowtie_key", up @ RWm @ m, "accent", group="ring"))

    lp = lug_pin_len(cfg)
    m = F.frame([0, -PF.lug_pin_y(cfg), -0.5 * lp - 40.0 * ex], [0, 0, 1], [1, 0, 0])
    add(PartInst("PIN-L1", "pin_lug", up @ RW @ m, "gray", group="base"))

    for i in range(n):
        al = K.alpha(i, phi, cfg) - (0.0 if lag is None else float(lag[i]))
        vp = up @ RWm @ F.vane_pose(i, al, cfg)
        add(PartInst(K.vane_id(i, cfg), "vane_drive" if i == 0 else "vane", vp,
                     vane_color(i, cfg), moving=True, group="ring"))
        for end in (+1, -1):
            gp = vp @ F.trans([end * 7.0 * ex, 0, 0]) @ F.gear_frame_in_station(end, cfg)
            drive = (i == 0 and end > 0)
            add(PartInst(K.insert_id(i, end, cfg), "insert_drive" if drive else "insert",
                         gp, "gray" if drive else vane_color(i, cfg),
                         moving=True, group="ring"))

    ck = F.trans([0, 45.0 * ex, 12.0 * ex]) @ crank_pose(phi, cfg)
    st = PD.stations_x(cfg)
    add(PartInst("CRK-01", "crankshaft", F.trans([26.0 * ex, 0, 0]) @ ck, "gray", True, "drive"))
    add(PartInst("PNS-01", "pinion_sleeve", F.trans([-14.0 * ex, 0, 0]) @ ck, "gray", True, "drive"))
    add(PartInst("SLV-01", "side_sleeve", F.trans([8.0 * ex, 0, 0]) @ ck, "gray", True, "drive"))
    add(PartInst("KNB-01", "knob", F.trans([48.0 * ex, 0, 0]) @ ck, "accent", True, "drive"))
    pl = cfg.drive.journal_d - 0.3
    m = F.frame([st["xpin"], 0, -0.5 * pl + 22.0 * ex], [0, 0, 1], [0, 1, 0])
    add(PartInst("PIN-S1", "pin_shaft", F.trans([-14.0 * ex, 0, 0]) @ ck @ m, "accent", True, "drive"))

    c = L.crank_axis_world(cfg)
    bb = PB.bearing_blocks_world(cfg)
    cl = cover_pin_len(cfg)
    for k, key in enumerate(("b1", "tower")):
        x0, x1, y0, y1, _ = bb[key]
        m = F.frame([0.5 * (x0 + x1), PB.cover_pin_span(cfg)[0] + 60.0 * ex,
                     PB.cover_pin_z(cfg) + 30.0 * ex], [0, 1, 0], [-1, 0, 0])
        add(PartInst(f"PIN-C{k + 1}", "pin_cover", m, "accent", group="base"))
    return out


def part_counts(cfg: Config = CFG) -> dict[str, int]:
    counts: dict[str, int] = {}
    for p in build(0.0, cfg):
        counts[p.part] = counts.get(p.part, 0) + 1
    return counts


def to_cq_assembly(phi: float = 0.0, cfg: Config = CFG) -> cq.Assembly:
    """CadQuery Assembly with real component locations (for STEP export)."""
    asm = cq.Assembly(name="OUROBOROS")
    for p in build(phi, cfg):
        rgb = getattr(cfg.colors, p.color)
        asm.add(part_shape(p.part, cfg), name=p.pid, loc=F.to_location(p.pose),
                color=cq.Color(*rgb, 1.0))
    return asm
