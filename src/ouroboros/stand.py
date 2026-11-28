"""Fixed parts (world frame): plinth, A-frame legs with three guide shoes,
crank tower / pinion guard, cap and cap pin."""
from __future__ import annotations

import math
from functools import lru_cache

import cadquery as cq
import numpy as np

from . import drive as D
from . import frames as F
from . import track as T
from .config import CFG, Config

V = cq.Vector


def to_world(shape: cq.Shape, cfg: Config = CFG) -> cq.Shape:
    return shape.moved(F.to_location(F.rotor_to_world(cfg)))


def _box(x0, x1, y0, y1, z0, z1) -> cq.Workplane:
    return (cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0)
            .translate((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1))))


def _xcyl(x0, x1, y, z, r) -> cq.Shape:
    return cq.Solid.makeCylinder(r, x1 - x0, V(x0, y, z), V(1, 0, 0))


@lru_cache(maxsize=None)
def rotor_keepout(cfg: Config = CFG, margin: float = 1.6) -> cq.Shape:
    """Solid of revolution (rotor frame) enclosing everything that turns
    with the band, grown by ``margin``.  Tower, legs and plinth are cut by
    it; the three shoes (the only parts meant to run close to the ring) are
    added afterwards with their own running clearance."""
    b, t, s = cfg.band, cfg.track, cfg.strut
    z_back = cfg.ring_land_z - s.tenon_out - margin
    core = (cq.Workplane("XZ")
            .polyline([(0.0, z_back), (t.r_out + margin, z_back),
                       (t.r_out + margin, 0.0), (0.0, 0.0)]).close()
            .revolve(360, (0, 0, 0), (0, 1, 0)).val())
    torus = cq.Solid.makeTorus(b.r, b.tip_radius + margin)
    return core.fuse(torus)


@lru_cache(maxsize=None)
def rim_keepout(cfg: Config = CFG, margin: float = 1.2) -> cq.Shape:
    """The V rim grown by ``margin`` (everything except the shoes stays
    clear of it)."""
    t = cfg.track
    hw, h = 0.5 * t.rim_w + margin, t.rim_h + margin
    return (cq.Workplane("XZ")
            .polyline([(t.r_out - 1.0, cfg.rim_z - hw), (t.r_out + h, cfg.rim_z - hw),
                       (t.r_out + h, cfg.rim_z + hw), (t.r_out - 1.0, cfg.rim_z + hw)]).close()
            .revolve(360, (0, 0, 0), (0, 1, 0)).val())


def shoe_polar(k: int, cfg: Config = CFG) -> float:
    """Polar angle (rotor frame) of shoe k; angles are given from the bottom."""
    return F.bottom_angle() + math.radians(cfg.track.shoe_angles_deg[k])


def shoe_center_world(k: int, cfg: Config = CFG) -> np.ndarray:
    t = cfg.track
    rho = t.r_out + t.rim_h + 0.5 * t.shoe_wall
    p = rho * F.e_r(shoe_polar(k, cfg)) + cfg.rim_z * F.E_Z
    return F.apply(F.rotor_to_world(cfg), p)


@lru_cache(maxsize=None)
def shoe(k: int, cfg: Config = CFG) -> cq.Shape:
    """V-groove guide shoe k in the rotor frame (fixed part)."""
    t, f = cfg.track, cfg.fits
    hz = 0.5 * t.rim_w + 2.4
    r0, r1 = t.r_out + f.sliding, t.r_out + t.rim_h + t.shoe_wall
    block = (cq.Workplane("XZ")
             .polyline([(r0, cfg.rim_z - hz), (r1, cfg.rim_z - hz),
                        (r1, cfg.rim_z + hz), (r0, cfg.rim_z + hz)]).close()
             .revolve(t.shoe_arc_deg, (0, 0, 0), (0, 1, 0)).val())
    groove = (cq.Workplane("XZ").polyline(T.rim_profile(cfg, f.sliding)).close()
              .revolve(360, (0, 0, 0), (0, 1, 0)).val())
    ang = math.degrees(shoe_polar(k, cfg)) - 0.5 * t.shoe_arc_deg
    # cq revolves towards -theta for this workplane: place by rotation
    s = block.cut(groove)
    bb_mid = s.Center()
    a_now = math.degrees(math.atan2(bb_mid.y, bb_mid.x))
    return s.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(shoe_polar(k, cfg)) - a_now)


def _leg(foot, top, foot_size, top_size) -> cq.Shape:
    """Ruled loft between two horizontal rectangles (world frame)."""
    def rect(c, size):
        hx, hy = 0.5 * size[0], 0.5 * size[1]
        pts = [V(c[0] - hx, c[1] - hy, c[2]), V(c[0] + hx, c[1] - hy, c[2]),
               V(c[0] + hx, c[1] + hy, c[2]), V(c[0] - hx, c[1] + hy, c[2])]
        return cq.Wire.makePolygon(pts + [pts[0]])
    return cq.Solid.makeLoft([rect(foot, foot_size), rect(top, top_size)], ruled=True)


def load_dir(cfg: Config = CFG) -> np.ndarray:
    """World direction in which the crank assembly is WITHDRAWN from mesh:
    along the rotor axis, away from the ring (rear and down).  A bevel pair
    can only be engaged along the ring gear's axis."""
    return -F.rotor_to_world(cfg)[:3, 2]


def tower_box(cfg: Config = CFG) -> dict:
    """World extents of the crank tower / pinion guard block."""
    c, f = cfg.crank, cfg.fits
    st = D.stations(cfg)
    ax = F.crank_axis_world(cfg)
    rj = 0.5 * c.journal_d + f.rotating
    rp = D.pinion_tip_radius(cfg) + 1.6
    d = load_dir(cfg)
    # vertical pin axis: far enough behind the journal that the pin passes
    # the sleeve with >= 1.5 mm to spare
    pin_s = (rj + 0.5 * c.cap_pin_d + 1.8) / d[1]
    return dict(x0=st["pin0"] - 3.2, x1=st["tower1"], xt=st["tower0"],
                y0=ax[1] - rp - 3.0, y1=ax[1] + rp + 3.0, yc=ax[1], zc=ax[2],
                z_top=ax[2] + rp + 3.0, rj=rj, rp=rp,       # roof closes the pinion pocket
                pin_y=ax[1] + pin_s * d[1], pin_z=ax[2] + pin_s * d[2])


def _slot(x0, x1, half_w, cfg: Config, length: float = 70.0) -> cq.Shape:
    """Loading slot: from the crank axis along ``load_dir``, width 2*half_w."""
    ax = F.crank_axis_world(cfg)
    m = F.frame([0.5 * (x0 + x1), ax[1], ax[2]], [1, 0, 0], load_dir(cfg))
    return (cq.Workplane("XY").box(x1 - x0, length, 2 * half_w)
            .translate((0, 0.5 * length, 0)).val().moved(F.to_location(m)))


PIN_BELOW = 14.5          # pin reach below its plug crossing (through the lower wall)


def _cap_pin_hole(cfg: Config) -> cq.Shape:
    """Vertical hole for the cap pin: tower roof -> plug -> blind below."""
    tb = tower_box(cfg)
    r = 0.5 * cfg.crank.cap_pin_d + cfg.fits.snug
    return cq.Solid.makeCylinder(r, tb["z_top"] - tb["pin_z"] + PIN_BELOW + 5.0,
                                 V(0.5 * (tb["xt"] + tb["x1"]), tb["pin_y"],
                                   tb["pin_z"] - PIN_BELOW), V(0, 0, 1))


@lru_cache(maxsize=None)
def stand(cfg: Config = CFG) -> cq.Shape:
    lay, t = cfg.layout, cfg.track
    plinth = (cq.Workplane("XY").circle(0.5 * lay.plinth_d).extrude(lay.plinth_h)
              .translate((0, lay.plinth_y, 0))
              .faces(">Z").edges().chamfer(1.8).faces("<Z").edges().chamfer(0.8).val())
    parts, shoes = [], []
    for k in range(len(t.shoe_angles_deg)):
        shoes.append(to_world(shoe(k, cfg), cfg))
        p = shoe_center_world(k, cfg)
        top = (p[0], p[1], p[2] - 1.0)
        zf = lay.plinth_h - 1.0
        if abs(t.shoe_angles_deg[k]) < 1e-6:                     # bottom post
            parts.append(_leg((p[0], p[1] + 2.0, zf), top, (22.0, 12.0), (13.0, 8.0)))
        else:                                                    # A-frame
            for dx in (-19.0, 19.0):
                parts.append(_leg((p[0] + dx, p[1] + 5.0, zf), top,
                                  (lay.leg_w + 2.0, lay.leg_w + 3.0), (lay.leg_w - 1.0, 8.0)))
    tb = tower_box(cfg)
    block = (_box(tb["x0"], tb["x1"], tb["y0"], tb["y1"], lay.plinth_h - 1.0, tb["z_top"])
             .edges("|Z").fillet(2.0).val())
    body = plinth.fuse(*parts, block).clean()
    # pinion pocket and journal bore, both opened by loading slots that run
    # along the rotor axis to the rear face (the crank goes in from behind)
    cuts = [_xcyl(tb["x0"] + 1.8, tb["xt"], tb["yc"], tb["zc"], tb["rp"]),
            _slot(tb["x0"] + 1.8, tb["xt"], tb["rp"], cfg),
            _xcyl(tb["xt"] - 1, tb["x1"] + 1, tb["yc"], tb["zc"], tb["rj"]),
            _slot(tb["xt"] - 1, tb["x1"] + 1, tb["rj"], cfg),
            _cap_pin_hole(cfg)]
    body = body.cut(*cuts).cut(to_world(rotor_keepout(cfg), cfg))
    body = body.cut(to_world(rim_keepout(cfg), cfg)).fuse(*shoes)
    for a in (45, 135, 225, 315):                               # bumper recesses
        r = 0.5 * lay.plinth_d - 16.0
        rec = (cq.Workplane("XY").circle(6.5).extrude(1.2)
               .translate((r * math.cos(math.radians(a)),
                           lay.plinth_y + r * math.sin(math.radians(a)), 0)).val())
        body = body.cut(rec)
    solids = sorted(body.clean().Solids(), key=lambda q: -q.Volume())
    if len(solids) > 1 and sum(q.Volume() for q in solids[1:]) > 0.01 * solids[0].Volume():
        raise ValueError("stand is split by the rotor keep-out")
    return solids[0]


@lru_cache(maxsize=None)
def crank_cap(cfg: Config = CFG) -> cq.Shape:
    """Removable rear plug: fills the journal loading slot behind the
    sleeve (it is the rear half of the bearing), carries a guard plate over
    the pinion slot, and is locked by the vertical cap pin."""
    tb = tower_box(cfg)
    lay = cfg.layout
    block = _box(tb["x0"], tb["x1"], tb["y0"], tb["y1"] + 1.0, lay.plinth_h - 1.0,
                 tb["z_top"]).val()
    plug = _slot(tb["xt"] + 0.25, tb["x1"] - 0.25, tb["rj"] - 0.15, cfg).intersect(block)
    plug = plug.cut(_xcyl(tb["xt"] - 1, tb["x1"] + 1, tb["yc"], tb["zc"], tb["rj"]))
    # guard plate on the rear face, covering both slot mouths
    d = load_dir(cfg)
    s_exit = (tb["y1"] - tb["yc"]) / d[1]
    z_mid = tb["zc"] + s_exit * d[2]
    half = (tb["rp"] + 2.0) / d[1]
    plate = (_box(tb["x0"], tb["x1"], tb["y1"] + 0.05, tb["y1"] + 2.6,
                  max(z_mid - half, lay.plinth_h + 0.6), min(z_mid + half, tb["z_top"]))
             .edges("|Y").fillet(1.5).val())
    solid = plug.fuse(plate).cut(_cap_pin_hole(cfg))
    solid = solid.cut(to_world(rotor_keepout(cfg), cfg))
    solid = solid.cut(to_world(rim_keepout(cfg), cfg)).clean()
    return max(solid.Solids(), key=lambda q: q.Volume())


def cap_pin_len(cfg: Config = CFG) -> float:
    tb = tower_box(cfg)
    return (tb["z_top"] - tb["pin_z"]) + PIN_BELOW + 2.0    # 2 mm proud of the roof
