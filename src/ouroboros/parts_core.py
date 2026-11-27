"""Moving ring parts: vane and gear insert (CadQuery solids).

Vane frame:   X = shaft axis, Y = width, Z = thickness; centred on origin.
Insert frame: gear-local GL (apex at origin, +Z into the body, +X = fork
slot / vane width direction).
"""
from __future__ import annotations

import math
from functools import lru_cache

import cadquery as cq

from . import gears as G
from .config import CFG, Config

V = cq.Vector


# ---- vane cross section ------------------------------------------------
def lens_params(cfg: Config = CFG, offset: float = 0.0):
    """(w/2, t_c/2, r_edge, R_face, x_edge_centre) of the biconvex section,
    optionally offset outwards by ``offset`` (exact parallel offset)."""
    v = cfg.vane
    hw, ht, re = 0.5 * v.width, 0.5 * v.t_center, 0.5 * v.t_edge
    rc = 0.5 * ((hw - re) ** 2 / (ht - re) + re + ht)
    xe = hw - re
    return hw + offset, ht + offset, re + offset, rc + offset, xe


def lens_half_thickness(x: float, cfg: Config = CFG, offset: float = 0.0) -> float:
    """Half thickness of the (offset) section at width coordinate x."""
    hw, ht, re, rc, xe = lens_params(cfg, offset)
    x = abs(x)
    cy = -(rc - ht)                       # centre of the upper face arc
    # tangent point between face arc and edge roll
    k = rc / (rc - re)
    xt = k * xe
    if x <= xt:
        return cy + math.sqrt(rc * rc - x * x)
    if x >= hw:
        return 0.0
    return math.sqrt(max(re * re - (x - xe) ** 2, 0.0))


def lens_wire(cfg: Config = CFG, offset: float = 0.0, plane: str = "YZ",
              at: float = 0.0) -> cq.Wire:
    """Closed biconvex outline.  plane 'YZ': width->Y, thickness->Z at X=at;
    plane 'XY': width->X, thickness->Y at Z=at."""
    hw, ht, re, rc, xe = lens_params(cfg, offset)
    k = rc / (rc - re)
    xt, yt = k * xe, -(rc - ht) + k * (rc - ht)

    def P(u, w):
        return V(at, u, w) if plane == "YZ" else V(u, w, at)

    e = [cq.Edge.makeThreePointArc(P(-xt, yt), P(0, ht), P(xt, yt)),
         cq.Edge.makeThreePointArc(P(xt, yt), P(hw, 0), P(xt, -yt)),
         cq.Edge.makeThreePointArc(P(xt, -yt), P(0, -ht), P(-xt, -yt)),
         cq.Edge.makeThreePointArc(P(-xt, -yt), P(-hw, 0), P(-xt, yt))]
    return cq.Wire.assembleEdges(e)


# ---- vane ---------------------------------------------------------------
def drive_notch_len(cfg: Config = CFG) -> float:
    """Axial length of the corner notches on the + end of the drive vane:
    clears the spur ring and the pinion face."""
    h = 0.5 * cfg.ring.edge
    x_ring0 = h - cfg.insert_back_z                 # spur ring / insert back
    x_pin0 = x_ring0 + 0.5 * cfg.drive.face_ring - 0.5 * cfg.drive.face_pinion
    return 0.5 * cfg.vane_length - (min(x_ring0, x_pin0) - 0.8)


@lru_cache(maxsize=None)
def vane(cfg: Config = CFG, length: float | None = None,
         drive: bool = False) -> cq.Shape:
    """Rigid symmetric vane: biconvex prism with chamfered ends and a
    centred key notch in each end face.  Prints standing on one end.
    ``drive=True``: station-0 vane whose + end corners are notched so the
    end fits inside the spur ring of the drive insert."""
    v = cfg.vane
    L = cfg.vane_length if length is None else length
    face = cq.Face.makeFromWires(lens_wire(cfg, 0.0, "YZ", -0.5 * L))
    body = cq.Workplane("XY").add(cq.Solid.extrudeLinear(face, V(L, 0, 0)))
    body = body.faces(">X").edges().chamfer(v.end_chamfer)
    body = body.faces("<X").edges().chamfer(v.end_chamfer)
    for s in (+1, -1):
        cut = (cq.Workplane("XY")
               .box(v.notch_d, v.notch_w, v.t_center + 2.0)
               .translate((s * (0.5 * L - 0.5 * v.notch_d), 0, 0)))
        body = body.cut(cut)
    if drive:
        n = drive_notch_len(cfg)
        half_w = cfg.insert.r_body - cfg.fits.snug - 0.05
        for sgn in (+1, -1):
            cut = (cq.Workplane("XY").box(n, 6.0, v.t_center + 2.0)
                   .translate((0.5 * L - 0.5 * n, sgn * (half_w + 3.0), 0)))
            body = body.cut(cut)
    return body.val()


# ---- gear insert ---------------------------------------------------------
def insert_profile(cfg: Config = CFG, r_body: float | None = None):
    """(rho, z) polygon of the revolved insert body (no teeth, no slot)."""
    ins = cfg.insert
    g = G.bevel_geom(cfg)
    rb = ins.r_body if r_body is None else r_body
    rj, rf = 0.5 * ins.journal_d, 0.5 * ins.flange_d
    tg = math.tan(g.gamma_f)
    ch, back = ins.edge_chamfer, cfg.insert_back_z
    z_cyl = ins.flange_tip_z + ins.flange_cyl
    return [(0.0, ins.flange_tip_z),
            (rf - 0.2, ins.flange_tip_z), (rf, ins.flange_tip_z + 0.2),
            (rf, z_cyl), (rj, z_cyl + (rf - rj)),
            (rj, ins.thrust_z), (ins.recess_r, ins.thrust_z),
            (ins.recess_r, ins.recess_r / tg),
            (ins.land_z * tg, ins.land_z),
            (rb - ch, ins.land_z), (rb, ins.land_z + ch),
            (rb, back - ch), (rb - ch, back), (0.0, back)]


def _slot_cutter(cfg: Config) -> cq.Shape:
    """Fork slot: offset vane section, minus the centring island."""
    ins, v, f = cfg.insert, cfg.vane, cfg.fits
    z0, z1 = ins.slot_floor_z, cfg.insert_back_z + 1.0
    face = cq.Face.makeFromWires(lens_wire(cfg, f.snug, "XY", z0))
    cut = cq.Workplane("XY").add(cq.Solid.extrudeLinear(face, V(0, 0, z1 - z0)))
    isl_h = v.notch_d - 0.4
    island = (cq.Workplane("XY")
              .box(v.notch_w - 2 * f.snug, v.t_center + 4.0, isl_h)
              .translate((0, 0, z0 + 0.5 * isl_h)))
    return cut.cut(island).val()


def _crush_ribs(cfg: Config) -> list[cq.Shape]:
    ins, f = cfg.insert, cfg.fits
    z0, z1 = ins.slot_floor_z + 0.2, cfg.insert_back_z - 0.7
    out = []
    for x in (-7.3, 7.3):
        h = lens_half_thickness(x, cfg, f.snug)
        for s in (+1, -1):
            y0, y1 = h - ins.rib_h, h + 0.4
            box = (cq.Workplane("XY")
                   .box(ins.rib_w, y1 - y0, z1 - z0)
                   .translate((x, s * 0.5 * (y0 + y1), 0.5 * (z0 + z1))))
            out.append(box.val())
    return out


def _mark_cutters(cfg: Config, r_out: float) -> list[cq.Shape]:
    """Timing grooves on the rim at mu +/- 90 deg (mirror pairs line up
    across every seam at all times when the phasing is correct)."""
    ins = cfg.insert
    out = []
    h = cfg.insert_back_z - ins.land_z + 2.0
    for k in (+1, -1):
        ang = math.degrees(cfg.timing_mark_angle) + 90.0 * k
        box = (cq.Workplane("XY")
               .box(2 * ins.mark_depth, ins.mark_w, h)
               .translate((r_out, 0, ins.land_z - 1.0 + 0.5 * h))
               .rotate((0, 0, 0), (0, 0, 1), ang))
        out.append(box.val())
    return out


@lru_cache(maxsize=None)
def insert(cfg: Config = CFG, drive: bool = False) -> cq.Shape:
    """Gear insert.  ``drive=True`` adds the spur ring of the crank stage."""
    ins = cfg.insert
    g = G.bevel_geom(cfg)
    pts = insert_profile(cfg)
    body = (cq.Workplane("XZ").polyline(pts).close()
            .revolve(360, (0, 0, 0), (0, 1, 0)))
    r_out = ins.r_body
    if drive:
        ring = drive_ring(cfg)
        body = body.union(cq.Workplane("XY").add(ring))
        r_out = G.drive_pair(cfg)[1].r_root
    teeth = G.bevel_teeth(g, cfg.insert_tooth_phase)
    solid = body.val().fuse(*teeth, glue=False).clean()
    slot = _slot_cutter(cfg)
    if drive:      # pocket closed by the spur ring; drive vane end is notched
        slot = slot.intersect(cq.Workplane("XY").circle(ins.r_body)
                              .extrude(cfg.insert_back_z + 2.0).val())
    solid = solid.cut(slot)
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
