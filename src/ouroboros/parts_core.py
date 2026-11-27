"""Moving ring parts: twisted slatted plank (vane) and cuffed gear insert.

Vane frame:   X = shaft axis, Y = width, Z = thickness; centred on origin.
              The plank is a helicoid of constant rounded-rectangular
              section: the section at x is rotated by
              beta(x) = -twist_rate * x about +X, so the ribbon orientation
              alpha grows with theta exactly like the reference surface.
              The mid-section (x = 0) defines the vane angle.
Insert frame: gear-local GL (apex at origin, +Z into the body, +X = width
              direction of the vane END section / pocket / cuff).
"""
from __future__ import annotations

import math
from functools import lru_cache

import cadquery as cq
import numpy as np

from . import frames as F
from . import gears as G
from .config import CFG, Config

V = cq.Vector
_B2V = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)
# build frame (Z axis, X width, Y thickness) -> vane frame (X axis, Y width)


# ---- constant rounded-rectangular section -----------------------------------
def section_dims(cfg: Config = CFG, offset: float = 0.0):
    """(half width, half thickness, corner radius) of the section offset
    outwards by ``offset`` (negative = inset); exact parallel offset."""
    v = cfg.vane
    return (0.5 * v.width + offset, 0.5 * v.thickness + offset,
            max(v.corner_r + offset, 0.3))


def section_wire(cfg: Config = CFG, offset: float = 0.0, at: float = 0.0,
                 rot_deg: float = 0.0) -> cq.Wire:
    """Closed outline in the plane Z = at: width along X, thickness along Y,
    optionally rotated about Z."""
    hw, ht, r = section_dims(cfg, offset)
    c, s = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
    k = r * (1.0 - math.sqrt(0.5))

    def P(u, w):
        return V(c * u - s * w, s * u + c * w, at)

    e = []
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        # corner arc then the following straight edge (counter-clockwise)
        if sx * sy > 0:
            a0, a1 = (sx * hw, sy * (ht - r)), (sx * (hw - r), sy * ht)
        else:
            a0, a1 = (sx * (hw - r), sy * ht), (sx * hw, sy * (ht - r))
        mid = (sx * (hw - k), sy * (ht - k))
        e.append(cq.Edge.makeThreePointArc(P(*a0), P(*mid), P(*a1)))
    pts = [P(hw, -(ht - r)), P(hw, ht - r), P(hw - r, ht), P(-(hw - r), ht),
           P(-hw, ht - r), P(-hw, -(ht - r)), P(-(hw - r), -ht), P(hw - r, -ht)]
    for i in (0, 2, 4, 6):
        e.append(cq.Edge.makeLine(pts[i], pts[i + 1]))
    return cq.Wire.assembleEdges(e)


def _twisted(cfg: Config, length: float, offset: float = 0.0) -> cq.Shape:
    """Helicoidal prism of the (offset) section, axis +Z, centred on z = 0,
    with section rotation gamma(z) = -twist_rate * z."""
    rate = math.degrees(cfg.twist_rate)
    w = section_wire(cfg, offset, -0.5 * length, rot_deg=+rate * 0.5 * length)
    return cq.Solid.extrudeLinearWithRotation(w, [], V(0, 0, -0.5 * length),
                                              V(0, 0, length), -rate * length)


def tenon_len(cfg: Config = CFG) -> float:
    """Straight tenon length = engagement inside the insert pocket."""
    return cfg.insert_back_z - cfg.vane_end_z


def groove_centres(cfg: Config = CFG) -> list[float]:
    """Axial positions (vane x) of the slat grooves between the shoulders."""
    v = cfg.vane
    vis = cfg.vane_length - 2.0 * (tenon_len(cfg) + v.tenon_inset)
    t = (vis - (v.n_slats - 1) * v.groove_w) / v.n_slats
    return [-0.5 * vis + (j + 1) * t + (j + 0.5) * v.groove_w
            for j in range(v.n_slats - 1)]


def drive_notch_len(cfg: Config = CFG) -> float:
    """Axial length of the corner notches on the + end of the drive vane:
    clears the spur ring and the pinion face."""
    h = 0.5 * cfg.ring.edge
    x_ring0 = h - cfg.insert_back_z                 # spur ring / insert back
    x_pin0 = x_ring0 + 0.5 * cfg.drive.face_ring - 0.5 * cfg.drive.face_pinion
    return 0.5 * cfg.vane_length - (min(x_ring0, x_pin0) - 0.8)


# ---- vane -----------------------------------------------------------------
@lru_cache(maxsize=None)
def vane(cfg: Config = CFG, drive: bool = False) -> cq.Shape:
    """Rigid, 180-degree symmetric, helically twisted plank with slat
    grooves, 45-degree shoulders and end tenons (section inset by
    ``tenon_inset``).  Prints standing on one end with no support.
    ``drive=True``: station-0 plank whose + end is narrowed to fit inside
    the spur ring of the drive insert."""
    v = cfg.vane
    L = cfg.vane_length
    rate = math.degrees(cfg.twist_rate)
    Lb = L - 2.0 * tenon_len(cfg)
    body = cq.Workplane("XY").add(_twisted(cfg, Lb))
    body = body.faces(">Z").edges().chamfer(v.tenon_inset - 0.01)
    body = body.faces("<Z").edges().chamfer(v.tenon_inset - 0.01)
    tenon = cq.Workplane("XY").add(_twisted(cfg, L, -v.tenon_inset))
    tenon = tenon.faces(">Z").edges().chamfer(0.4).faces("<Z").edges().chamfer(0.4)
    solid = body.val().fuse(tenon.val()).clean()
    core = _twisted(cfg, L + 2.0, offset=-v.groove_d)
    slabs = [cq.Workplane("XY").box(3 * v.width, 3 * v.width, v.groove_w)
             .translate((0, 0, z)).val() for z in groove_centres(cfg)]
    if slabs:
        solid = solid.cut(*[s.cut(core) for s in slabs])
    for sgn in (+1, -1):                      # +Z end / -Z end
        end_ang = -sgn * rate * 0.5 * L       # section rotation at that end
        cuts = [cq.Workplane("XY").box(v.notch_w, v.thickness + 4.0, v.notch_d)
                .translate((0, 0, 0.5 * L - 0.5 * v.notch_d)).val()]
        if drive and sgn > 0:
            n = drive_notch_len(cfg)
            half_w = cfg.insert.r_body - cfg.fits.snug - 0.4
            for side in (+1, -1):
                cuts.append(cq.Workplane("XY").box(20.0, v.thickness + 4.0, n)
                            .translate((side * (half_w + 10.0), 0, 0.5 * L - 0.5 * n)).val())
        for c in cuts:
            if sgn < 0:
                c = c.mirror("XY")
            solid = solid.cut(c.rotate(V(0, 0, 0), V(0, 0, 1), end_ang))
    return solid.clean().moved(F.to_location(_B2V))


# ---- gear insert -------------------------------------------------------------
def insert_profile(cfg: Config = CFG, r_body: float | None = None,
                   back_chamfer: float | None = None):
    """(rho, z) polygon of the revolved insert body (no teeth, no pocket)."""
    ins = cfg.insert
    g = G.bevel_geom(cfg)
    rb = ins.r_body if r_body is None else r_body
    rj, rf = 0.5 * ins.journal_d, 0.5 * ins.flange_d
    tg = math.tan(g.gamma_f)
    ch, back = ins.edge_chamfer, cfg.insert_back_z
    bc = ins.back_chamfer if back_chamfer is None else back_chamfer
    z_cyl = cfg.flange_tip_z + ins.flange_cyl
    return [(0.0, cfg.flange_tip_z),
            (rf - 0.2, cfg.flange_tip_z), (rf, cfg.flange_tip_z + 0.2),
            (rf, z_cyl), (rj, z_cyl + (rf - rj)),
            (rj, cfg.thrust_z), (ins.recess_r, cfg.thrust_z),
            (ins.recess_r, ins.recess_r / tg),
            (cfg.land_z * tg, cfg.land_z),
            (rb - ch, cfg.land_z), (rb, cfg.land_z + ch),
            (rb, back - bc), (rb - bc, back), (0.0, back)]


def pocket_offset(cfg: Config = CFG, snug: float | None = None) -> float:
    """Section offset of the pocket wall (tenon section + snug fit)."""
    c = cfg.fits.snug if snug is None else snug
    return -(cfg.vane.tenon_inset - c)


def _pocket_cutter(cfg: Config, drive: bool = False) -> cq.Shape:
    """Pocket for the vane tenon, minus the centring island."""
    ins, v, f = cfg.insert, cfg.vane, cfg.fits
    z0, z1 = cfg.slot_floor_z, cfg.insert_back_z + 1.0
    face = cq.Face.makeFromWires(section_wire(cfg, pocket_offset(cfg), z0))
    cut = cq.Workplane("XY").add(cq.Solid.extrudeLinear(face, V(0, 0, z1 - z0)))
    if drive:
        cut = cut.intersect(cq.Workplane("XY").circle(ins.r_body - 0.4)
                            .extrude(z1 + 2.0))
    isl_h = v.notch_d - 0.4
    island = (cq.Workplane("XY")
              .box(v.notch_w - 2 * f.snug, v.thickness + 4.0, isl_h)
              .translate((0, 0, z0 + 0.5 * isl_h)))
    return cut.cut(island).val()


def _crush_ribs(cfg: Config) -> list[cq.Shape]:
    ins = cfg.insert
    z0, z1 = cfg.slot_floor_z + 0.2, cfg.insert_back_z - 0.7
    h = section_dims(cfg, pocket_offset(cfg))[1]
    out = []
    for x in (-7.3, 7.3):
        for s in (+1, -1):
            y0, y1 = h - ins.rib_h, h + 0.4
            box = (cq.Workplane("XY")
                   .box(ins.rib_w, y1 - y0, z1 - z0)
                   .translate((x, s * 0.5 * (y0 + y1), 0.5 * (z0 + z1))))
            out.append(box.val())
    return out


def _cuff(cfg: Config) -> cq.Shape:
    """Flush slat cuff: the full plank section around the tenon pocket."""
    z0, z1 = cfg.wing_z0, cfg.insert_back_z
    face = cq.Face.makeFromWires(section_wire(cfg, 0.0, z0))
    return (cq.Workplane("XY").add(cq.Solid.extrudeLinear(face, V(0, 0, z1 - z0)))
            .faces("<Z").edges().chamfer(0.5).val())


def _mark_cutters(cfg: Config, r_out: float) -> list[cq.Shape]:
    """Timing grooves on the rim at mu +/- 90 deg (mirror pairs line up
    across every seam at all times when the phasing is correct)."""
    ins = cfg.insert
    out = []
    h = cfg.insert_back_z - cfg.land_z + 2.0
    for k in (+1, -1):
        ang = math.degrees(cfg.timing_mark_angle) + 90.0 * k
        box = (cq.Workplane("XY")
               .box(2 * ins.mark_depth, ins.mark_w, h)
               .translate((r_out, 0, cfg.land_z - 1.0 + 0.5 * h))
               .rotate((0, 0, 0), (0, 0, 1), ang))
        out.append(box.val())
    return out


@lru_cache(maxsize=None)
def insert(cfg: Config = CFG, drive: bool = False) -> cq.Shape:
    """Gear insert: crown bevel teeth, captured journal, tenon pocket and a
    flush slat cuff.  ``drive=True``: the cuff is replaced by the spur ring
    of the crank stage (station 0, + end)."""
    ins = cfg.insert
    g = G.bevel_geom(cfg)
    pts = insert_profile(cfg, back_chamfer=(ins.edge_chamfer if drive else None))
    body = (cq.Workplane("XZ").polyline(pts).close()
            .revolve(360, (0, 0, 0), (0, 1, 0)))
    r_out = ins.r_body
    if drive:
        body = body.union(cq.Workplane("XY").add(drive_ring(cfg)))
        r_out = G.drive_pair(cfg)[1].r_root
    else:
        body = body.union(cq.Workplane("XY").add(_cuff(cfg)))
    teeth = G.bevel_teeth(g, cfg.insert_tooth_phase)
    solid = body.val().fuse(*teeth, glue=False).clean()
    solid = solid.cut(_pocket_cutter(cfg, drive))
    solid = solid.fuse(*_crush_ribs(cfg)).clean()
    solid = solid.cut(*_mark_cutters(cfg, r_out))
    return solid


def drive_ring_span(cfg: Config = CFG) -> tuple[float, float]:
    """(z0, z1) of the spur ring on the drive insert (gear-local Z)."""
    z1 = cfg.insert_back_z
    return z1 - cfg.drive.face_ring, z1


def drive_ring(cfg: Config = CFG) -> cq.Shape:
    """Spur ring (annulus with external teeth) in the insert frame."""
    _, ring, _, _ = G.drive_pair(cfg)
    z0, z1 = drive_ring_span(cfg)
    gear = G.spur_gear(ring, z1 - z0).translate(V(0, 0, z0))
    bore = cq.Workplane("XY").circle(cfg.insert.r_body - 0.5).extrude(z1 + 1).val()
    return gear.cut(bore)
