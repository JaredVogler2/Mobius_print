"""Full assembly: every physical part with its world transform at a given
crank angle.  The same list feeds CAD export, collision analysis and
rendering, so what is rendered is exactly what is checked.

Rigid groups (parts of one group never move relative to each other):
  base   stand, hood, hood key, the two V rollers and their pins (a roller
         spins about its pin, but it is a solid of revolution: its shape in
         space never changes, so for every geometric check it is fixed)
  rotor  track ring, 12 band segments, 12 tusk keys
  crank  crankshaft, pinion, sleeve, knob, cross pin
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

import cadquery as cq
import numpy as np

from . import band as B
from . import drive as D
from . import frames as F
from . import kinematics as K
from . import stand as S
from . import track as T
from .config import CFG, Config


@dataclass
class PartInst:
    pid: str                      # stable instance id, e.g. "BND-03"
    part: str                     # unique part (design) name, e.g. "band_03"
    pose: np.ndarray              # part-local -> world (4x4)
    color: str                    # colour group name (config.Colors field)
    moving: bool = False
    group: str = ""               # rigid group: base / rotor / crank

    def shape_world(self, cfg: Config = CFG) -> cq.Shape:
        return part_shape(self.part, cfg).moved(F.to_location(self.pose))


def band_name(k: int) -> str:
    return f"band_{k + 1:02d}"


PART_BUILDERS: dict[str, Callable] = {
    "stand": lambda c: S.stand(c),
    "crank_cap": lambda c: S.crank_cap(c),
    "key_hood": lambda c: S.hood_key(c),
    "track_ring": lambda c: T.track_ring(c),
    "tusk_key": lambda c: B.tusk_key(c),
    "pinion": lambda c: D.pinion(c),
    "crank_sleeve": lambda c: D.crank_sleeve(c),
    "crankshaft": lambda c: D.crankshaft(c),
    "knob": lambda c: D.knob(c),
    "pin_shaft": lambda c: D.pin(c.crank.xpin_d, D.xpin_len(c)),
    "roller": lambda c: S.roller(c),
    "pin_roller": lambda c: D.pin(c.roller.pin_d, S.roller_pin_len(c)),
}
for _k in range(CFG.band.n_seg):
    PART_BUILDERS[band_name(_k)] = (lambda c, k=_k: B.segment(k, c))

EXTRA_BUILDERS: dict[str, Callable] = {}      # rig / coupon parts register here
_SHAPE_CACHE: dict = {}


def part_shape(name: str, cfg: Config = CFG) -> cq.Shape:
    key = (name, id(cfg))
    if key not in _SHAPE_CACHE:
        builder = PART_BUILDERS.get(name) or EXTRA_BUILDERS[name]
        _SHAPE_CACHE[key] = builder(cfg)
    return _SHAPE_CACHE[key]


def band_color(k: int, cfg: Config = CFG) -> str:
    g = cfg.colors.band_groups
    return g[k % len(g)]


def rotor_pose(phi: float, cfg: Config = CFG) -> np.ndarray:
    return F.rotor_to_world(cfg) @ F.rot([0, 0, 1], K.rotor_angle(phi, cfg))


def crank_pose(phi: float, cfg: Config = CFG) -> np.ndarray:
    ax = F.crank_axis_world(cfg)
    base = F.frame([0.0, ax[1], ax[2]], [1, 0, 0], [0, 1, 0])
    return base @ F.rot([1, 0, 0], K.crank_shaft_angle(phi, cfg))


KEY_SEAT_SHIFT = 1.8      # nominal seat: the wedge just fills the tenon window


def key_local(k: int, cfg: Config = CFG) -> np.ndarray:
    """Tusk key k in the rotor frame: length along the tangent, flat face
    on the ring land, taper pointing rearwards."""
    st = cfg.strut
    th0, _ = B.seg_bounds(k, cfg)
    o = ((st.tenon_r + 0.5 * st.key_h - 0.1) * F.e_r(th0)
         + (0.5 * cfg.band.joint_gap + 0.5 * st.plate_t - 0.5 * st.key_len + KEY_SEAT_SHIFT)
         * F.e_t(th0)
         + cfg.ring_land_z * F.E_Z)
    return F.frame(o, F.e_t(th0), -F.E_Z)


def tenon_centre(k: int, cfg: Config = CFG) -> np.ndarray:
    """Centre of segment k's tenon in the ring slot (rotor frame, z = 0)."""
    st = cfg.strut
    th0, _ = B.seg_bounds(k, cfg)
    return st.tenon_r * F.e_r(th0) + (0.5 * cfg.band.joint_gap + 0.5 * st.plate_t) * F.e_t(th0)


def segment_yaw_matrix(k: int, yaw: float, cfg: Config = CFG) -> np.ndarray:
    """Rotor-frame 4x4 turning segment k by ``yaw`` about its tenon,
    parallel to the rotor axis."""
    c = tenon_centre(k, cfg)
    return F.trans(c) @ F.rot([0, 0, 1], yaw) @ F.trans(-c)


def segment_tilt_matrix(k: int, tilt: float, cfg: Config = CFG) -> np.ndarray:
    """Rotor-frame 4x4 tilting segment k by ``tilt`` about the radial line
    through its seat pads on the ring face (how a rib seat printed too deep
    or too shallow sets it)."""
    st = cfg.strut
    jf = B.joint_frame(k, cfg)
    c = F.apply(jf, [st.tenon_r, cfg.ring_front_z, 0.5 * (B.PAD_Z[0] + B.PAD_Z[1])])
    th0, _ = B.seg_bounds(k, cfg)
    return F.trans(c) @ F.rot(F.e_r(th0), tilt) @ F.trans(-c)


def segment_fit_tilt(cfg: Config = CFG) -> float:
    """Tilt (rad) a clamped segment can have: a rib seat ``band.VSEAT_ERR``
    deeper or shallower than drawn."""
    return B.vseat_tilt_tol(cfg)


def segment_fit_yaw(cfg: Config = CFG) -> float:
    """Yaw (rad) a clamped segment can have: its V-seat holds it, so this is
    the yaw of a rib printed ``band.VSEAT_ERR`` off at one end."""
    return B.vseat_yaw_tol(cfg)


def segment_loose_yaw(cfg: Config = CFG) -> float:
    """Yaw (rad) the tenon alone allows before the key is driven: the 7 mm
    side turns until its corners meet the slot's radial walls."""
    return 2.0 * cfg.fits.snug / cfg.strut.tenon_w


def build(phi: float = 0.0, cfg: Config = CFG, lag=None, explode: float = 0.0,
          rotor_shift=None, crank_delta=None, ring_delta=None, hood_delta=None,
          sleeve_delta=None, segment_yaw=None, shaft_delta=None,
          segment_tilt=None, roller_seat=None) -> list[PartInst]:
    """All part instances at crank angle ``phi`` (rad).  ``lag`` (rad) is an
    optional rotor angle error (backlash study); ``rotor_shift`` an optional
    displacement of the rotor in its own frame (negative controls);
    ``crank_delta`` / ``ring_delta`` / ``hood_delta`` / ``sleeve_delta`` /
    ``shaft_delta`` small world motions of the pinion (with the cross pin),
    the rotor, the hood, the sleeve and the hex shaft with its knob
    (tolerance poses, see ``tolerance.py``; the shaft follows the pinion
    and the sleeve the shaft unless given).  ``segment_yaw`` (rad, a number or one per segment)
    turns each band segment and its key about its tenon, parallel to the
    rotor axis (the play its tenon has in the slot); ``segment_tilt`` (rad)
    tilts each about the radial line through its seat pads.  ``roller_seat``
    (``tolerance.roller_seat``) moves each roller and pin back in its fits,
    as the rotor's weight puts them.  ``explode`` > 0 spreads
    the sub-assemblies along their real assembly paths (visualisation)."""
    ex = explode
    out: list[PartInst] = []
    add = out.append
    RP = rotor_pose(phi, cfg)
    if lag is not None:
        RP = RP @ F.rot([0, 0, 1], float(lag))
    if rotor_shift is not None:
        RP = F.rotor_to_world(cfg) @ F.trans(rotor_shift) @ np.linalg.inv(F.rotor_to_world(cfg)) @ RP
    if ring_delta is not None:
        RP = ring_delta @ RP
    n_axis = F.rotor_to_world(cfg)[:3, 2]
    # exploded view: every sub-assembly moves along its real assembly path
    RP = F.trans(50.0 * ex * S.rotor_path_dir(cfg)) @ RP     # rotor lifted off the rollers
    lift = F.trans(50.0 * ex * n_axis)                       # band forward of the ring
    crank_out = ex * S.crank_explode_offset(cfg)             # crank down the slot and back
    add(PartInst("STD-01", "stand", np.eye(4), "charcoal", group="base"))
    HD = np.eye(4) if hood_delta is None else hood_delta    # hood pushed back by the crank load
    add(PartInst("CAP-01", "crank_cap", HD @ F.trans(ex * np.array([0.0, 105.0, 0.0])),
                 "charcoal", group="base"))                  # hood: straight back
    kg = S.key_geom(cfg)
    add(PartInst("HKY-01", "key_hood", F.trans([kg["x"], kg["y_r"], kg["z_key"] + 70.0 * ex]),
                 "accent", group="base"))
    for k in range(len(cfg.roller.angles_deg)):
        th = S.roller_polar(k, cfg)
        inward = F.rotor_to_world(cfg)[:3, :3] @ (-F.e_r(th))
        out_pin = F.rotor_to_world(cfg)[:3, :3] @ F.E_Z           # pins come out to the front
        rp, ps = S.roller_pose(k, cfg), 0.0
        if roller_seat is not None:                               # roller frame: X out, Z front
            rp = rp @ F.trans([roller_seat[0], 0.0, -roller_seat[1]])
            ps = roller_seat[2]
        add(PartInst(f"ROL-{k + 1:02d}", "roller", F.trans(16.0 * ex * inward) @ rp,
                     "gray", group="base"))
        add(PartInst(f"PIN-R{k + 1}", "pin_roller",
                     F.trans(22.0 * ex * out_pin) @ S.roller_pin_pose(k, cfg, ps), "accent", group="base"))
    add(PartInst("RNG-01", "track_ring", RP, "gray", True, "rotor"))
    yaws = (None if segment_yaw is None else
            np.broadcast_to(np.asarray(segment_yaw, dtype=float), (cfg.band.n_seg,)))
    tilts = (None if segment_tilt is None else
             np.broadcast_to(np.asarray(segment_tilt, dtype=float), (cfg.band.n_seg,)))
    for k in range(cfg.band.n_seg):
        th = (k + 0.5) * cfg.seg_angle
        spread = F.trans(18.0 * ex * F.e_r(th))
        Y = np.eye(4) if yaws is None else segment_yaw_matrix(k, float(yaws[k]), cfg)
        if tilts is not None:
            Y = Y @ segment_tilt_matrix(k, float(tilts[k]), cfg)
        add(PartInst(f"BND-{k + 1:02d}", band_name(k), lift @ RP @ Y @ spread,
                     band_color(k, cfg), True, "rotor"))
        back = F.trans(-22.0 * ex * F.E_Z)
        add(PartInst(f"KEY-{k + 1:02d}", "tusk_key", RP @ Y @ back @ key_local(k, cfg),
                     "accent", True, "rotor"))
    CK0 = F.trans(crank_out) @ crank_pose(phi, cfg)
    CK = CK0 if crank_delta is None else crank_delta @ CK0         # pinion
    CS = CK if shaft_delta is None else shaft_delta @ CK0          # hex shaft
    SK = CS if sleeve_delta is None else sleeve_delta @ CK0
    st = D.stations(cfg)
    add(PartInst("CRK-01", "crankshaft", F.trans([58.0 * ex, 0, 0]) @ CS, "gray", True, "crank"))
    add(PartInst("PNN-01", "pinion", F.trans([8.0 * ex, 0, 0]) @ CK, "gray", True, "crank"))
    add(PartInst("SLV-01", "crank_sleeve", F.trans([30.0 * ex, 0, 0]) @ SK, "gray", True, "crank"))
    add(PartInst("KNB-01", "knob", F.trans([84.0 * ex, 0, 0]) @ CS, "accent", True, "crank"))
    pl = D.xpin_len(cfg)
    m = F.frame([st["xpin"], 0, -0.5 * pl + 26.0 * ex], [0, 0, 1], [0, 1, 0])
    add(PartInst("PIN-S1", "pin_shaft", F.trans([8.0 * ex, 0, 0]) @ CK @ m, "accent", True, "crank"))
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
