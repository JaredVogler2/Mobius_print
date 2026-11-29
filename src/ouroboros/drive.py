"""Crank stage.  Parts are modelled in the CRANK frame CK: origin at the
bevel apex, +X along the crank axis (world +X), +Z = crank-arm direction at
crank angle 0.

The shaft runs in TWO bearings that straddle the pinion: a spigot on the
pinion's small end in the tower cheek, and the journal sleeve in the tower
wall.  Axially the pinion is held by its own end face against the cheek
(inwards) and by its collar against the sleeve flange and the tower
(outwards), so a push or pull on the knob cannot drive the teeth into
mesh.  Beyond the heel of the teeth the pinion carries a smooth bearer cone
on its pitch cone: the ring rests on it (see ``config.Bearer``)."""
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
    c, f, br = cfg.crank, cfg.fits, cfg.bearer
    g = G.pinion_geom(cfg)
    p0 = g.a_inner * math.cos(g.gamma_a) - 0.3            # pinion end face (inward stop)
    b0 = br.pinion_a0 * math.cos(g.gamma)                  # bearer cone starts (pitch line)
    b1 = br.pinion_a1 * math.cos(g.gamma)                  # ... and ends
    rb1 = br.pinion_a1 * math.sin(g.gamma)
    c0 = b1 + (rb1 - br.collar_r)                          # 45 deg cone meets the collar
    hub1 = c0 + br.collar_len                              # collar end = thrust face
    cheek1 = p0 - f.axial_play                             # cheek face towards the pinion
    cheek0 = cheek1 - c.cheek_t
    spig0 = cheek0 - c.spigot_ext                          # spigot / hex bar front end
    t0 = hub1 + f.axial_play + c.flange_t + f.axial_play   # tower inner face
    t1 = t0 + c.tower_t
    cone = 0.5 * (c.flange_d - c.journal_d)
    s1 = t1 + f.axial_play + cone + 0.6                    # sleeve outer end
    a0 = s1 + c.arm_gap
    return dict(spig0=spig0, cheek0=cheek0, cheek1=cheek1, pin0=p0, bearer0=b0, bearer1=b1,
                collar0=c0, hub1=hub1, xpin=spig0 + 0.5 * c.spigot_ext,
                tower0=t0, tower1=t1, sleeve0=t0 - f.axial_play - c.flange_t, sleeve1=s1,
                arm0=a0, arm1=a0 + c.arm_t, knob1=a0 + c.arm_t + c.knob_len)


def _hex_prism(af: float, x0: float, x1: float, grow: float = 0.0) -> cq.Workplane:
    return (cq.Workplane("YZ", origin=(x0, 0, 0)).polyline(hexagon(af, grow))
            .close().extrude(x1 - x0))


def _hex_chamfer(af: float, grow: float, x_bed: float, inward: float, c: float) -> cq.Shape:
    """Countersink of a hex bore at its bed end ``x_bed``: the hex grown by
    ``c`` at the bed, shrinking to the bore over ``c`` towards ``inward``
    (+1 or -1 along X).  Takes up the elephant's foot of the first layers."""
    def wire(g, x):
        return cq.Wire.makePolygon([V(x, y, z) for y, z in hexagon(af, g)]
                                   + [V(x, *hexagon(af, g)[0])])
    return cq.Solid.makeLoft([wire(grow + c + 0.01, x_bed - 0.01 * inward),
                              wire(grow, x_bed + c * inward)], ruled=True)


def pinion_tip_radius(cfg: Config = CFG) -> float:
    g = G.pinion_geom(cfg)
    return cfg.bearer.pinion_a0 * math.sin(g.gamma_a)


def pinion_max_radius(cfg: Config = CFG) -> float:
    """Largest radius of the pinion: where the tip cone meets the 45 deg
    tip relief at the heel."""
    g = G.pinion_geom(cfg)
    br = cfg.bearer
    rb, xb = br.pinion_a0 * math.sin(g.gamma), br.pinion_a0 * math.cos(g.gamma)
    x = (rb + xb) / (1.0 + math.tan(g.gamma_a))
    return min(x * math.tan(g.gamma_a), pinion_tip_radius(cfg))


BEARER_STEP = 0.5         # the pinion drops this far radially behind the bearer's end, so the
                          # ring lip's outer edge never meets the cone behind it (a 0.5 mm ledge
                          # in print: well inside what a perimeter bridges)


def pinion_profile(cfg: Config = CFG) -> list[tuple[float, float]]:
    """(r, x) outline of the pinion body (teeth excluded), apex at x = 0."""
    c, br = cfg.crank, cfg.bearer
    g = G.pinion_geom(cfg)
    st = stations(cfg)
    tf = math.tan(g.gamma_f)
    rs, ch = c.spigot_r, 0.4
    a0 = br.pinion_a0
    return [(0.0, st["spig0"]), (rs - ch, st["spig0"]), (rs, st["spig0"] + ch),
            (rs, st["pin0"]), (st["pin0"] * tf, st["pin0"]),                       # end face
            (a0 * math.sin(g.gamma_f), a0 * math.cos(g.gamma_f)),                 # root cone
            (a0 * math.sin(g.gamma), st["bearer0"]),                              # bearer start
            (br.pinion_a1 * math.sin(g.gamma), st["bearer1"]),                    # bearer cone
            (br.pinion_a1 * math.sin(g.gamma) - BEARER_STEP, st["bearer1"]),      # step behind it
            (br.collar_r, st["collar0"]),                                         # cone to the collar
            (br.collar_r, st["hub1"] - 0.5), (br.collar_r - 0.5, st["hub1"]),     # bed chamfer
            (0.0, st["hub1"])]


@lru_cache(maxsize=None)
def pinion(cfg: Config = CFG) -> cq.Shape:
    """Bevel pinion with spigot, bearer cone and collar (CK frame).

    Printed collar down: the collar, the 45 deg cone and the bearer carry
    the teeth from below.  The tips of the teeth are relieved at 45 deg
    where they run past the bearer's edge (a tip relief over the outer
    0.7 mm of the active face), so nothing overhangs more than 45 deg."""
    c, f, br = cfg.crank, cfg.fits, cfg.bearer
    st = stations(cfg)
    g = G.pinion_geom(cfg)
    body = (cq.Workplane("XZ").polyline(pinion_profile(cfg)).close()
            .revolve(360, (0, 0, 0), (0, 1, 0)).val())
    solid = body.fuse(*G.pinion_teeth(cfg), glue=False).clean()
    rb, xb = br.pinion_a0 * math.sin(g.gamma), st["bearer0"]
    relief = (cq.Workplane("XZ").polyline([(rb, xb), (rb + 6.0, xb - 6.0), (25.0, xb - 6.0),
                                          (25.0, xb)]).close()
              .revolve(360, (0, 0, 0), (0, 1, 0)).val())
    solid = solid.cut(relief).clean()
    solid = solid.rotate(V(0, 0, 0), V(0, 1, 0), 90.0)          # gear Z -> +X
    bore = _hex_prism(c.shaft_af, st["spig0"] - 1, st["hub1"] + 1, f.hex).val()
    xpin = (cq.Workplane("XY", origin=(st["xpin"], 0, -15))
            .circle(0.5 * c.xpin_d + f.press).extrude(30).val())
    sink = _hex_chamfer(c.shaft_af, f.hex, st["hub1"], -1.0, f.elephant_foot)    # collar = bed
    return solid.cut(bore).cut(xpin).cut(sink).clean()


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
    bore = _hex_prism(c.shaft_af, st["sleeve0"] - 1, st["sleeve1"] + 1, f.hex)
    sink = _hex_chamfer(c.shaft_af, f.hex, st["sleeve0"], +1.0, f.elephant_foot)   # flat flange = bed
    return body.cut(bore).val().cut(sink)


@lru_cache(maxsize=None)
def crankshaft(cfg: Config = CFG, arm_x: float | None = None) -> cq.Shape:
    """Hex bar + crank arm + knob post, one flat-printable piece."""
    c, f = cfg.crank, cfg.fits
    st = stations(cfg)
    a0 = st["arm0"] if arm_x is None else arm_x
    af = c.shaft_af
    bar = _hex_prism(af, st["spig0"], a0)
    arm = (cq.Workplane("XY").box(c.arm_t, af, c.crank_r + 12.0)
           .translate((a0 + 0.5 * c.arm_t, 0, 0.5 * c.crank_r)).edges("|X").fillet(2.4))
    post = _hex_prism(af, a0 + c.arm_t - 0.5, a0 + c.arm_t + c.knob_len).translate(
        (0, 0, c.crank_r))
    xpin = (cq.Workplane("XY", origin=(st["xpin"], 0, -15))
            .circle(0.5 * c.xpin_d + f.press).extrude(30))
    shaft = bar.union(arm).union(post).cut(xpin)
    # it prints lying on its -Y flat: take the elephant's foot off the two
    # long bed edges of the bar and the post (they slide in snug hex bores)
    ch = 0.3
    y0, zc = -0.5 * af, 0.5 * af / math.cos(math.pi / 6) * 0.5
    for zoff in (0.0, c.crank_r):
        for sz in (-1.0, 1.0):
            tri = (cq.Workplane("YZ", origin=(st["spig0"] - 1.0, 0, 0))
                   .polyline([(y0 - 0.01, zoff + sz * (zc + 0.01)), (y0 + ch, zoff + sz * (zc + 0.01)),
                              (y0 - 0.01, zoff + sz * (zc - ch))]).close()
                   .extrude(st["knob1"] - st["spig0"] + 2.0))
            shaft = shaft.cut(tri)
    return shaft.val()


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
    bore = bore.fuse(_hex_chamfer(c.shaft_af, f.press, x0, +1.0, f.elephant_foot))  # open end = bed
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
    """Shaft cross pin: through the spigot beyond the cheek, 0.2 mm under
    its surface at both ends (light press fit, it cannot walk)."""
    return 2.0 * cfg.crank.spigot_r - 0.4
