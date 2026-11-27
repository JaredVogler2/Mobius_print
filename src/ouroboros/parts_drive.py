"""Crank stage parts.  All are modelled in the CRANK frame CK:
origin on the crank axis at world/ring x = 0, +X along the axis towards the
crank handle (= ring +x), +Z = crank-arm direction at crank angle 0."""
from __future__ import annotations

import math
from functools import lru_cache

import cadquery as cq

from . import gears as G
from . import layout as L
from .config import CFG, Config

V = cq.Vector


def hexagon(af: float, grow: float = 0.0):
    """Hexagon points with flats on +/-Y (i.e. flat faces top/bottom when
    the YZ outline is laid with Z up... see usage)."""
    r = (0.5 * af + grow) / math.cos(math.pi / 6)
    return [(r * math.cos(math.pi / 6 + k * math.pi / 3),
             r * math.sin(math.pi / 6 + k * math.pi / 3)) for k in range(6)]


def stations_x(cfg: Config = CFG) -> dict:
    """Axial stations (x) of the crank train."""
    d, lay = cfg.drive, cfg.layout
    xp = L.pinion_x(cfg)
    p0, p1 = xp - 0.5 * d.face_pinion, xp + 0.5 * d.face_pinion
    b0 = p1 + d.bearing1_gap
    b1 = b0 + d.bearing1_len
    return dict(pin0=p0, pin1=p1, b1_0=b0, b1_1=b1, sleeve_end=b1 + d.sleeve_tail,
                xpin=b1 + 0.55 * d.sleeve_tail,
                wall0=lay.wall_x, wall1=lay.wall_x + lay.wall_t,
                arm0=lay.crank_arm_x, arm1=lay.crank_arm_x + lay.crank_arm_t,
                knob1=lay.crank_arm_x + lay.crank_arm_t + d.knob_len)


def _hex_prism(af: float, x0: float, x1: float, grow: float = 0.0) -> cq.Workplane:
    return (cq.Workplane("YZ", origin=(x0, 0, 0)).polyline(hexagon(af, grow))
            .close().extrude(x1 - x0))


@lru_cache(maxsize=None)
def pinion_sleeve(cfg: Config = CFG) -> cq.Shape:
    """Pinion + thrust collar + journal sleeve, hex bore, cross-pin hole."""
    d, f = cfg.drive, cfg.fits
    st = stations_x(cfg)
    pin, _, _, _ = G.drive_pair(cfg)
    gear = (G.spur_gear(pin, d.face_pinion)
            .rotate(V(0, 0, 0), V(0, 1, 0), 90).translate(V(st["pin0"], 0, 0)))
    collar = (cq.Workplane("YZ", origin=(st["pin1"], 0, 0))
              .circle(0.5 * d.journal_d + 1.6).extrude(d.bearing1_gap - f.axial_play))
    sleeve = (cq.Workplane("YZ", origin=(st["pin1"], 0, 0))
              .circle(0.5 * d.journal_d).extrude(st["sleeve_end"] - st["pin1"])
              .faces(">X").chamfer(0.5))
    body = cq.Workplane("XY").add(gear).union(collar).union(sleeve)
    bore = _hex_prism(d.shaft_af, st["pin0"] - 1, st["sleeve_end"] + 1, f.snug)
    xpin = (cq.Workplane("XY", origin=(st["xpin"], 0, -10))
            .circle(0.5 * d.xpin_d + f.snug).extrude(20))
    return body.cut(bore).cut(xpin).val()


@lru_cache(maxsize=None)
def crankshaft(cfg: Config = CFG) -> cq.Shape:
    """Hex bar + crank arm + knob post, one flat-printable piece."""
    d, f = cfg.drive, cfg.fits
    st = stations_x(cfg)
    af = d.shaft_af
    bar = _hex_prism(af, st["pin0"], st["arm0"])
    arm = (cq.Workplane("XY")
           .box(st["arm1"] - st["arm0"], af, d.crank_r + 12.0)
           .translate((0.5 * (st["arm0"] + st["arm1"]), 0, 0.5 * d.crank_r))
           .edges("|X").fillet(2.4))
    post = _hex_prism(af, st["arm1"] - 0.5, st["knob1"]).translate((0, 0, d.crank_r))
    body = bar.union(arm).union(post)
    xpin = (cq.Workplane("XY", origin=(st["xpin"], 0, -10))
            .circle(0.5 * d.xpin_d + f.snug).extrude(20))
    return body.cut(xpin).val()


@lru_cache(maxsize=None)
def side_sleeve(cfg: Config = CFG) -> cq.Shape:
    """Journal spool for the crank-side bearing wall (hex bore)."""
    d, f = cfg.drive, cfg.fits
    st = stations_x(cfg)
    rj, rf, tf = 0.5 * d.journal_d, 0.5 * d.flange_d, d.flange_t
    x0, x1 = st["wall0"] - f.axial_play, st["wall1"] + f.axial_play
    prof = [(x0 - tf, 0), (x0 - tf, rf), (x0, rf), (x0, rj), (x1, rj),
            (x1 + (rf - rj), rf), (x1 + (rf - rj) + 0.6, rf), (x1 + (rf - rj) + 0.6, 0)]
    body = (cq.Workplane("XY").polyline(prof).close()
            .revolve(360, (0, 0, 0), (1, 0, 0)))
    bore = _hex_prism(d.shaft_af, x0 - tf - 1, x1 + 10, f.snug)
    return body.cut(bore).val()


@lru_cache(maxsize=None)
def knob(cfg: Config = CFG) -> cq.Shape:
    """Fixed finger knob pressed on the hex post (closed outer end)."""
    d, f = cfg.drive, cfg.fits
    st = stations_x(cfg)
    x0, x1 = st["arm1"] + 0.4, st["knob1"] + 1.6
    body = (cq.Workplane("YZ", origin=(x0, 0, 0)).circle(0.5 * d.knob_d)
            .extrude(x1 - x0).faces(">X").edges().fillet(2.0)
            .faces("<X").edges().chamfer(0.5))
    bore = _hex_prism(d.shaft_af, x0 - 1, st["knob1"] + 0.3, f.press)
    return body.cut(bore).val().translate(V(0, 0, d.crank_r))


def pin(d: float, length: float, flat: float = 0.25) -> cq.Shape:
    """Printed pin, axis along X, with a small print flat on -Z and
    chamfered ends.  Prints lying on the flat."""
    body = (cq.Workplane("YZ").circle(0.5 * d).extrude(length)
            .faces(">X or <X").chamfer(min(0.5, 0.2 * d)))
    cut = cq.Workplane("XY").box(length + 2, d + 2, d).translate(
        (0.5 * length, 0, -0.5 * d - 0.5 * d + flat))
    return body.cut(cut).val()
