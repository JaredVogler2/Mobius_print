"""Crank stage.  Parts are modelled in the CRANK frame CK: origin at the
bevel apex, +X along the crank axis (world +X), +Z = crank-arm direction at
crank angle 0."""
from __future__ import annotations

import math
from functools import lru_cache

import cadquery as cq

from . import gears as G
from .config import CFG, Config

V = cq.Vector


def hexagon(af: float, grow: float = 0.0):
    r = (0.5 * af + grow) / math.cos(math.pi / 6)
    return [(r * math.cos(math.pi / 6 + k * math.pi / 3),
             r * math.sin(math.pi / 6 + k * math.pi / 3)) for k in range(6)]


def stations(cfg: Config = CFG) -> dict:
    """Axial stations (x from the apex) of the crank train."""
    c, f = cfg.crank, cfg.fits
    g = G.pinion_geom(cfg)
    p0 = g.a_inner * math.cos(g.gamma_a) - 0.3            # pinion front face
    p1 = g.a_outer * math.cos(g.gamma_f) + 0.3            # end of the toothed cone
    hub1 = p1 + 3.2                                       # thrust collar end
    t0 = hub1 + f.axial_play + c.flange_t + f.axial_play  # tower inner face
    t1 = t0 + c.tower_t
    cone = 0.5 * (c.flange_d - c.journal_d)
    s1 = t1 + f.axial_play + cone + 0.6                   # sleeve outer end
    a0 = s1 + c.arm_gap
    return dict(pin0=p0, pin1=p1, hub1=hub1, xpin=p1 + 1.6, tower0=t0, tower1=t1,
                sleeve0=t0 - f.axial_play - c.flange_t, sleeve1=s1,
                arm0=a0, arm1=a0 + c.arm_t, knob1=a0 + c.arm_t + c.knob_len)


def _hex_prism(af: float, x0: float, x1: float, grow: float = 0.0) -> cq.Workplane:
    return (cq.Workplane("YZ", origin=(x0, 0, 0)).polyline(hexagon(af, grow))
            .close().extrude(x1 - x0))


def pinion_tip_radius(cfg: Config = CFG) -> float:
    g = G.pinion_geom(cfg)
    return g.a_outer * math.sin(g.gamma_a)


@lru_cache(maxsize=None)
def pinion(cfg: Config = CFG) -> cq.Shape:
    """Bevel pinion + thrust collar, hex bore, cross-pin hole (CK frame)."""
    c, f = cfg.crank, cfg.fits
    st = stations(cfg)
    g = G.pinion_geom(cfg)
    tg = math.tan(g.gamma_f)
    r_hub = st["pin1"] * tg - 0.6
    prof = [(0, st["pin0"]), (st["pin0"] * tg, st["pin0"]), (st["pin1"] * tg, st["pin1"]),
            (r_hub, st["pin1"]), (r_hub, st["hub1"] - 0.5), (r_hub - 0.5, st["hub1"]),
            (0, st["hub1"])]
    body = (cq.Workplane("XZ").polyline(prof).close()
            .revolve(360, (0, 0, 0), (0, 1, 0)).val())
    solid = body.fuse(*G.bevel_teeth(g, math.pi / g.z), glue=False).clean()
    solid = solid.rotate(V(0, 0, 0), V(0, 1, 0), 90.0)          # gear Z -> +X
    bore = _hex_prism(c.shaft_af, st["pin0"] - 1, st["hub1"] + 1, f.snug).val()
    xpin = (cq.Workplane("XY", origin=(st["xpin"], 0, -15))
            .circle(0.5 * c.xpin_d + f.snug).extrude(30).val())
    return solid.cut(bore).cut(xpin)


@lru_cache(maxsize=None)
def crank_sleeve(cfg: Config = CFG) -> cq.Shape:
    """Journal spool running in the tower (hex bore): flat flange towards
    the pinion, conical flange outside."""
    c, f = cfg.crank, cfg.fits
    st = stations(cfg)
    rj, rf = 0.5 * c.journal_d, 0.5 * c.flange_d
    x0, x1 = st["tower0"] - f.axial_play, st["tower1"] + f.axial_play
    prof = [(st["sleeve0"], 0), (st["sleeve0"], rf), (x0, rf), (x0, rj), (x1, rj),
            (x1 + (rf - rj), rf), (st["sleeve1"], rf), (st["sleeve1"], 0)]
    body = (cq.Workplane("XY").polyline(prof).close()
            .revolve(360, (0, 0, 0), (1, 0, 0)))
    bore = _hex_prism(c.shaft_af, st["sleeve0"] - 1, st["sleeve1"] + 1, f.snug)
    return body.cut(bore).val()


@lru_cache(maxsize=None)
def crankshaft(cfg: Config = CFG, arm_x: float | None = None) -> cq.Shape:
    """Hex bar + crank arm + knob post, one flat-printable piece."""
    c, f = cfg.crank, cfg.fits
    st = stations(cfg)
    a0 = st["arm0"] if arm_x is None else arm_x
    af = c.shaft_af
    bar = _hex_prism(af, st["pin0"], a0)
    arm = (cq.Workplane("XY").box(c.arm_t, af, c.crank_r + 12.0)
           .translate((a0 + 0.5 * c.arm_t, 0, 0.5 * c.crank_r)).edges("|X").fillet(2.4))
    post = _hex_prism(af, a0 + c.arm_t - 0.5, a0 + c.arm_t + c.knob_len).translate(
        (0, 0, c.crank_r))
    xpin = (cq.Workplane("XY", origin=(st["xpin"], 0, -15))
            .circle(0.5 * c.xpin_d + f.snug).extrude(30))
    return bar.union(arm).union(post).cut(xpin).val()


@lru_cache(maxsize=None)
def knob(cfg: Config = CFG, arm_x: float | None = None) -> cq.Shape:
    """Fixed finger knob pressed on the hex post (closed outer end)."""
    c, f = cfg.crank, cfg.fits
    st = stations(cfg)
    a1 = (st["arm0"] if arm_x is None else arm_x) + c.arm_t
    xb = a1 + c.knob_len + 0.3                     # end of the hex bore
    roof = 2.5                                     # 45 deg roof over the bore (prints open end down)
    x0, x1 = a1 + 0.4, xb + roof + 1.3
    body = (cq.Workplane("YZ", origin=(x0, 0, 0)).circle(0.5 * c.knob_d)
            .extrude(x1 - x0).faces(">X").edges().fillet(2.0)
            .faces("<X").edges().chamfer(0.5))
    bore = _hex_prism(c.shaft_af, x0 - 1, xb, f.press).val()
    r0 = 0.5 * c.shaft_af / math.cos(math.radians(30.0)) + f.press
    cone = cq.Solid.makeCone(r0, r0 - roof, roof, V(xb, 0, 0), V(1, 0, 0))
    return body.cut(bore).cut(cone).val().translate(V(0, 0, c.crank_r))


def pin(d: float, length: float, flat: float = 0.25) -> cq.Shape:
    """Printed pin, axis along X, small print flat on -Z, chamfered ends."""
    body = (cq.Workplane("YZ").circle(0.5 * d).extrude(length)
            .faces(">X or <X").chamfer(min(0.5, 0.2 * d)))
    cut = cq.Workplane("XY").box(length + 2, d + 2, d).translate(
        (0.5 * length, 0, -d + flat))
    return body.cut(cut).val()


def xpin_len(cfg: Config = CFG) -> float:
    """Shaft cross pin: flush inside the pinion collar."""
    g = G.pinion_geom(cfg)
    st = stations(cfg)
    return 2.0 * (st["pin1"] * math.tan(g.gamma_f) - 0.6) - 0.4
