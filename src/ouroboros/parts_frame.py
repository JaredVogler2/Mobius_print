"""Fixed frame: split outer hoop ("crankcase") with fins and knuckles.

The hoop is two half rings meeting on the ring mid-plane z_r = 0, which
contains every vane axis.  At each polygon vertex a thin fin reaches inward
through the open (outer) side of the bevel pair and ends in a split bearing
block (knuckle) that captures the flanged journals of the two inserts.

Vertex frame VF: origin at the vertex, X = tangent, Y = outward radial,
Z = ring axis (front).  Shaft axes leave the vertex along
d1 = (-cos eta, -sin eta, 0) and d2 = (+cos eta, -sin eta, 0).
"""
from __future__ import annotations

import math
from functools import lru_cache

import cadquery as cq

from . import frames as F
from .config import CFG, Config

V = cq.Vector


def _axis_dirs(cfg: Config):
    c, s = math.cos(cfg.ring.eta), math.sin(cfg.ring.eta)
    return (-c, -s, 0.0), (c, -s, 0.0)


def _revolved_about(profile, direction) -> cq.Shape:
    """Revolve a (rho, z) polygon about the gear-local Z axis and place it
    so that gear-local +Z maps onto ``direction`` (through the origin)."""
    solid = (cq.Workplane("XZ").polyline(profile).close()
             .revolve(360, (0, 0, 0), (0, 1, 0)).val())
    dx, dy, _ = direction
    ang = math.degrees(math.atan2(dy, dx))
    # gear Z -> +X (rotate +90 about Y), then spin about Z to the direction
    return (solid.rotate(V(0, 0, 0), V(0, 1, 0), 90.0)
            .rotate(V(0, 0, 0), V(0, 0, 1), ang))


def knuckle_end_z(cfg: Config = CFG) -> float:
    return cfg.thrust_z - cfg.fits.axial_play


def knuckle_cavity_profile(cfg: Config = CFG):
    """(rho, z) outline of the journal cavity for one shaft (gear-local)."""
    ins, f = cfg.insert, cfg.fits
    rj, rf = 0.5 * ins.journal_d, 0.5 * ins.flange_d
    c, a = f.rotating, f.axial_play
    z_cyl = cfg.flange_tip_z + ins.flange_cyl
    return [(0.0, -3.0), (rf + c, -3.0), (rf + c, z_cyl + a - c),
            (rj + c, z_cyl + (rf - rj) + a - c), (rj + c, 8.0), (0.0, 8.0)]


def _half_space(side: int, size: float = 40.0) -> cq.Shape:
    """Box covering X <= 0 (side=-1) or X >= 0 (side=+1) in the VF."""
    return (cq.Workplane("XY").box(size, 2 * size, 2 * size)
            .translate((side * 0.5 * size, 0, 0)).val())


@lru_cache(maxsize=None)
def knuckle_solid(cfg: Config = CFG) -> cq.Shape:
    """Full (unsplit) knuckle outer body: mitred bend of two cylinders."""
    r, ze = cfg.hoop.knuckle_r, knuckle_end_z(cfg)
    prof = [(0.0, -3.0), (r, -3.0), (r, ze - 0.4), (r - 0.4, ze), (0.0, ze)]
    d1, d2 = _axis_dirs(cfg)
    a = _revolved_about(prof, d1).intersect(_half_space(-1))
    b = _revolved_about(prof, d2).intersect(_half_space(+1))
    return a.fuse(b).clean()


@lru_cache(maxsize=None)
def knuckle_cavity(cfg: Config = CFG) -> cq.Shape:
    prof = knuckle_cavity_profile(cfg)
    d1, d2 = _axis_dirs(cfg)
    a = _revolved_about(prof, d1).intersect(_half_space(-1))
    b = _revolved_about(prof, d2).intersect(_half_space(+1))
    return a.fuse(b).clean()


def fin_stations(cfg: Config = CFG):
    """Fin plan/height control points along the outward radial (VF +Y):
    list of (y, thickness, half_height)."""
    h = cfg.hoop
    y_hoop = cfg.hoop_r_in - cfg.ring.r_vertex + 1.5      # buried in the hoop
    return [(2.0, cfg.fin_t_neck, cfg.fin_neck_half_h),
            (6.2, cfg.fin_t_neck, cfg.fin_neck_half_h),
            (9.6, cfg.fin_t_neck, 3.3),
            (10.8, h.fin_t_root, h.half_t),
            (y_hoop, h.fin_t_root, h.half_t)]


@lru_cache(maxsize=None)
def fin_solid(cfg: Config = CFG) -> cq.Shape:
    """Full-height fin (both halves) in the vertex frame."""
    st = fin_stations(cfg)
    plan = [(0.5 * t, y) for y, t, _ in st] + [(-0.5 * t, y) for y, t, _ in st[::-1]]
    side = [(y, hh) for y, _, hh in st] + [(y, -hh) for y, _, hh in st[::-1]]
    a = cq.Workplane("XY").polyline(plan).close().extrude(12.0).translate((0, 0, -6.0))
    b = (cq.Workplane("YZ").polyline(side).close().extrude(8.0)
         .translate((-4.0, 0, 0)))
    return a.intersect(b).val()


@lru_cache(maxsize=None)
def vertex_unit(cfg: Config = CFG) -> cq.Shape:
    """Fin + knuckle with the journal cavity removed (vertex frame, unsplit)."""
    body = knuckle_solid(cfg).fuse(fin_solid(cfg)).clean()
    ht = cfg.hoop.half_t                       # flush, flat faces (bed side)
    slab = cq.Workplane("XY").box(40, 60, 2 * ht).val()
    return body.intersect(slab).cut(knuckle_cavity(cfg)).clean()


def hoop_annulus(cfg: Config = CFG) -> cq.Shape:
    h = cfg.hoop
    return (cq.Workplane("XY").circle(cfg.hoop_r_out).circle(cfg.hoop_r_in)
            .extrude(2 * h.half_t).translate((0, 0, -h.half_t))
            .edges().chamfer(0.6).val())


@lru_cache(maxsize=None)
def frame_core(cfg: Config = CFG) -> cq.Shape:
    """Unsplit frame (annulus + all vertex units) in ring coordinates."""
    units = []
    for j in range(cfg.ring.n):
        units.append(vertex_unit(cfg).moved(F.to_location(F.vertex_frame(j, cfg))))
    return hoop_annulus(cfg).fuse(*units).clean()


def split(shape: cq.Shape, side: int, cfg: Config = CFG) -> cq.Shape:
    """Keep the front (side=+1, z >= 0) or rear (side=-1) half."""
    r = cfg.hoop_r_out + 5.0
    box = (cq.Workplane("XY").box(2 * r, 2 * r, 20.0)
           .translate((0, 0, side * 10.0)).val())
    return shape.intersect(box)


# ---- hoop halves: keys, pegs, lug, index ticks ---------------------------
def _polar(shape: cq.Shape, ang_deg: float) -> cq.Shape:
    """Rotate a shape modelled at the bottom (ring -y) to station angle."""
    return shape.rotate(V(0, 0, 0), V(0, 0, 1), ang_deg)


def bowtie_polygon(cfg: Config = CFG, grow: float = 0.0):
    h = cfg.hoop
    a, b, hh = 0.5 * h.key_neck + grow, 0.5 * h.key_wide + grow, h.key_half_h + grow
    return [(-b, -hh), (b, -hh), (a, 0.0), (b, hh), (-b, hh), (-a, 0.0)]


def key_socket(cfg: Config = CFG) -> cq.Shape:
    """Bow-tie socket (both halves) at the bottom position, open outward."""
    h = cfg.hoop
    poly = bowtie_polygon(cfg, cfg.fits.snug)
    y0 = -(cfg.hoop_r_out + 1.0)
    return (cq.Workplane("XZ", origin=(0, y0, 0)).polyline(poly).close()
            .extrude(-(h.key_depth + 1.0)).val())


def lug(cfg: Config = CFG) -> cq.Shape:
    h = cfg.hoop
    ro = cfg.hoop_r_out
    body = (cq.Workplane("XY").box(h.lug_w, h.lug_h + 4.0, 2 * h.half_t)
            .translate((0, -(ro + 0.5 * h.lug_h - 2.0), 0))
            .edges("|Z and <Y").fillet(3.0))
    pin = (cq.Workplane("XY").circle(0.5 * h.lug_pin_d + cfg.fits.sliding)
           .extrude(20).translate((0, -lug_pin_y(cfg), -10)))
    return body.cut(pin).val()


def lug_pin_y(cfg: Config = CFG) -> float:
    """Radial distance of the lug cross-pin axis from the ring centre."""
    return cfg.hoop_r_out + 0.5 * cfg.hoop.lug_h


@lru_cache(maxsize=None)
def hoop_half(cfg: Config = CFG, side: int = +1) -> cq.Shape:
    """Front (side=+1) or rear (side=-1) half of the frame, ring coords."""
    h = cfg.hoop
    core = frame_core(cfg).fuse(lug(cfg)).clean()
    half = split(core, side, cfg)
    cuts = [_polar(key_socket(cfg), a) for a in cfg.key_angles_deg]
    rm = 0.5 * (cfg.hoop_r_in + cfg.hoop_r_out)
    if side > 0:
        pegs = []
        for a in cfg.peg_angles_deg:
            peg = (cq.Workplane("XY").circle(0.5 * h.peg_d).extrude(-h.peg_h)
                   .faces("<Z").chamfer(0.4).translate((0, -rm, 0)).val())
            pegs.append(_polar(peg, a))
        half = half.fuse(*pegs).clean()
        for i in range(cfg.ring.n):                      # index ticks
            ln = 3.4 if i % 4 == 0 else 2.0
            tick = (cq.Workplane("XY").box(0.9, ln, 1.0)
                    .translate((0, -(cfg.hoop_r_in + 0.9 + 0.5 * ln), h.half_t)).val())
            cuts.append(_polar(tick, 360.0 * i / cfg.ring.n))
    else:
        for a in cfg.peg_angles_deg:
            hole = (cq.Workplane("XY").circle(0.5 * h.peg_d + cfg.fits.snug)
                    .extrude(-(h.peg_h + 0.5)).translate((0, -rm, 0)).val())
            cuts.append(_polar(hole, a))
    return half.cut(*cuts).clean()


@lru_cache(maxsize=None)
def bowtie_key(cfg: Config = CFG) -> cq.Shape:
    """Bow-tie key, modelled lying down: outline in XY, radial length +Z.
    A small pry groove sits near the outer (head) end."""
    h = cfg.hoop
    L = h.key_depth - 0.3
    body = cq.Workplane("XY").polyline(bowtie_polygon(cfg)).close().extrude(L)
    groove = (cq.Workplane("XY").box(h.key_wide + 2, 1.0, 0.8)
              .translate((0, h.key_half_h, L - 1.3)))
    return body.cut(groove).val()
