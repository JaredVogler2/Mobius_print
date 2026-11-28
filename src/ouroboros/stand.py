"""Fixed parts (world frame): plinth, A-frame legs with three guide shoes,
crank tower, crank hood (rear bearing half + pinion guard) and cap pin."""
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


# Assembly paths (checked on the meshes by ``fastcheck.assembly_paths``)
ROTOR_PATH_DEG = 30.0        # rotor lift direction, off the in-plane vertical
CRANK_SLOT_TRAVEL = 12.0     # travel down the tower ramp that takes the bevel teeth out of mesh


def rotor_path_dir(cfg: Config = CFG) -> np.ndarray:
    """World direction in which the assembled rotor is LIFTED out of the
    shoes: in its own plane, upwards and ``ROTOR_PATH_DEG`` away from the
    crank tower (the tower wraps round the ring on the +x side)."""
    a = math.radians(ROTOR_PATH_DEG)
    RW = F.rotor_to_world(cfg)
    return -math.sin(a) * RW[:3, 0] + math.cos(a) * RW[:3, 1]


def crank_explode_offset(cfg: Config = CFG) -> np.ndarray:
    """Where the crank assembly sits once withdrawn: down the ramp, then
    straight back (the real approach path, used for exploded views)."""
    return CRANK_SLOT_TRAVEL * load_dir(cfg) + np.array([0.0, 48.0, 0.0])


def tower_box(cfg: Config = CFG) -> dict:
    """World extents of the crank tower (stand part + hood) and the cap pin."""
    c, f = cfg.crank, cfg.fits
    st = D.stations(cfg)
    ax = F.crank_axis_world(cfg)
    rj = 0.5 * c.journal_d + f.rotating
    rp = D.pinion_tip_radius(cfg) + 1.6
    z_top = ax[2] + rp + 3.0                      # 3 mm roof over the pinion
    # The upper jaw (plane s = -rj) leaves the roof at y_jaw; the vertical
    # cap pin sits just behind it, through hood and ramp.
    y_jaw = ax[1] + (z_top - ax[2]) - rj * math.sqrt(2.0)
    pin_y = y_jaw + 0.5 * c.cap_pin_d + 1.8
    pin_z = ax[2] - (pin_y - ax[1]) - rj * math.sqrt(2.0)        # ramp height under the pin
    return dict(x0=st["pin0"] - 3.2, x1=st["tower1"], xt=st["tower0"],
                y0=ax[1] - rp - 3.0, y1=ax[1] + rp + 3.0, yc=ax[1], zc=ax[2],
                z_top=z_top, rj=rj, rp=rp, cheek=1.8,
                pin_x=0.5 * (st["tower0"] + st["tower1"]), pin_y=pin_y, pin_z=pin_z)


PIN_BELOW = 12.0          # depth of the cap-pin hole in the stand, below the ramp
HOOD_FIT = 0.15           # hood to jaw / ramp, per face


def _sn_box(xa, xb, s0, s1, n0, n1, cfg: Config) -> cq.Shape:
    """Box in the crank frame: x in [xa, xb]; s (along ``load_dir``, rear and
    down) in [s0, s1]; n (rear and up, normal to the ramp) in [n0, n1]."""
    ax = F.crank_axis_world(cfg)
    m = F.frame([0.0, ax[1], ax[2]], [1, 0, 0], load_dir(cfg))
    return (cq.Workplane("XY").box(xb - xa, s1 - s0, n1 - n0)
            .translate((0.5 * (xa + xb), 0.5 * (s0 + s1), 0.5 * (n0 + n1)))
            .val().moved(F.to_location(m)))


def _tower_block(cfg: Config) -> cq.Shape:
    tb, lay = tower_box(cfg), cfg.layout
    return (_box(tb["x0"], tb["x1"], tb["y0"], tb["y1"], lay.plinth_h - 1.0, tb["z_top"])
            .edges("|Z").fillet(2.0).val())


def _sections(cfg: Config):
    """(x_from, x_to, seat radius): pinion tray, then journal wall."""
    tb = tower_box(cfg)
    return [(tb["x0"], tb["xt"], tb["rp"]), (tb["xt"], tb["x1"], tb["rj"])]


def _cap_pin_hole(cfg: Config, clearance: float) -> cq.Shape:
    """Vertical hole for the cap pin: hood roof -> hood -> blind in the stand."""
    tb = tower_box(cfg)
    r = 0.5 * cfg.crank.cap_pin_d + clearance
    z0 = tb["pin_z"] - PIN_BELOW
    return cq.Solid.makeCylinder(r, tb["z_top"] - z0 + 5.0, V(tb["pin_x"], tb["pin_y"], z0),
                                 V(0, 0, 1))


def _tower_stand(cfg: Config) -> cq.Shape:
    """Stand part of the crank tower.

    Seen along the crank axis the tower is split by a 90 deg V-mouth that
    opens straight to the rear, its corner on the crank axis:
      * lower jaw  n <= -r : a 45 deg ramp (the crank slides up it into mesh),
      * upper jaw  s <= -r : a 45 deg overhang that grows out of the front
        wall (printable without support),
      * the seat: the quarter round between them.
    Everything behind the mouth belongs to the removable hood.  Nothing in
    the stand hangs over the mouth, so it prints without support."""
    tb = tower_box(cfg)
    L = 150.0
    keep = []
    for xa, xb, r in _sections(cfg):
        keep += [_sn_box(xa, xb, -L, -r, -L, L, cfg),            # upper jaw / front wall
                 _sn_box(xa, xb, -L, L, -L, -r, cfg),            # lower jaw (ramp)
                 _sn_box(xa, xb, -r, 0.0, -r, 0.0, cfg)]         # seat corner
    body = _tower_block(cfg).intersect(keep[0].fuse(*keep[1:]))
    return body.cut(_xcyl(tb["x0"] + tb["cheek"], tb["xt"], tb["yc"], tb["zc"], tb["rp"]),
                    _xcyl(tb["xt"] - 1, tb["x1"] + 1, tb["yc"], tb["zc"], tb["rj"]))


def _corbel(cfg: Config) -> cq.Shape:
    """45 deg corbel under the tower corner that stands out beyond the
    plinth rim (otherwise a flat unsupported overhang)."""
    tb, lay = tower_box(cfg), cfg.layout
    rp = 0.5 * lay.plinth_d
    z_block = lay.plinth_h - 1.0
    reach = max(math.hypot(x, y - lay.plinth_y) for x in (tb["x0"], tb["x1"])
                for y in (tb["y0"], tb["y1"])) - rp
    if reach <= 0:
        return None
    z0 = z_block - reach - 0.4
    cone = (cq.Workplane("XZ")
            .polyline([(rp - 3.0, z0 - 3.0), (rp + reach + 2.0, z0 + reach + 2.0),
                       (rp - 3.0, z0 + reach + 2.0)]).close()
            .revolve(360, (0, 0, 0), (0, 1, 0)).val().translate(V(0, lay.plinth_y, 0)))
    foot = (_box(tb["x0"], tb["x1"], tb["y0"], tb["y1"], z0 - 4.0, z_block + 0.5)
            .edges("|Z").fillet(2.0).val())
    return foot.intersect(cone)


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
    parts.append(_tower_stand(cfg))
    corbel = _corbel(cfg)
    if corbel is not None:
        parts.append(corbel)
    body = plinth.fuse(*parts).clean()
    body = body.cut(_cap_pin_hole(cfg, cfg.fits.snug))
    body = body.cut(to_world(rotor_keepout(cfg), cfg))
    body = body.cut(to_world(rim_keepout(cfg), cfg)).fuse(*shoes)
    for a in (45, 135, 225, 315):                # bumper locator rings (0.4 mm deep)
        r = 0.5 * lay.plinth_d - 16.0
        ring = (cq.Workplane("XY").circle(6.9).circle(6.1).extrude(0.4)
                .translate((r * math.cos(math.radians(a)),
                            lay.plinth_y + r * math.sin(math.radians(a)), 0)).val())
        body = body.cut(ring)
    solids = sorted(body.clean().Solids(), key=lambda q: -q.Volume())
    if len(solids) > 1 and sum(q.Volume() for q in solids[1:]) > 0.01 * solids[0].Volume():
        raise ValueError("stand is split by the rotor keep-out")
    return solids[0]


@lru_cache(maxsize=None)
def crank_cap(cfg: Config = CFG) -> cq.Shape:
    """Crank hood: the wedge that fills the tower's V-mouth from behind.

    It is the rear half of the crank bearing and the guard over the pinion.
    It slides in level from the rear (the mouth opens that way), is pinched
    between the two jaws and locked by the vertical cap pin.  Its journal
    and pinion cavities are level slots, open to the front, so it passes
    over the seated crank."""
    tb = tower_box(cfg)
    L, c = 150.0, HOOD_FIT
    regions = []
    for i, (xa, xb, r) in enumerate(_sections(cfg)):
        xb_ = xb - c if i == 0 else xb                # clear of the journal-ramp step
        xa_ = xa - c - 0.01 if i == 1 else xa
        regions += [_sn_box(xa_, xb_, c, L, -r + c, L, cfg),          # behind the axis
                    _sn_box(xa_, xb_, -r + c, c, c, L, cfg)]          # above the seat
    body = _tower_block(cfg).intersect(regions[0].fuse(*regions[1:]))
    y_front = tb["y0"] - 5.0
    body = body.cut(
        _xcyl(tb["x0"] + tb["cheek"], tb["xt"], tb["yc"], tb["zc"], tb["rp"]),
        _box(tb["x0"] + tb["cheek"], tb["xt"], y_front, tb["yc"],
             tb["zc"] - tb["rp"], tb["zc"] + tb["rp"]).val(),
        _xcyl(tb["xt"] - 1, tb["x1"] + 1, tb["yc"], tb["zc"], tb["rj"]),
        _box(tb["xt"] - 1, tb["x1"] + 1, y_front, tb["yc"],
             tb["zc"] - tb["rj"], tb["zc"] + tb["rj"]).val(),
        _cap_pin_hole(cfg, cfg.fits.rotating))
    # blunt the 45 deg wedge tips that run forward past the crank axis (they
    # would end in knife edges); the tangent lines on the journal stay
    y_tip = tb["yc"] - 0.8
    body = body.cut(
        _box(tb["xt"] - 0.2, tb["x1"] + 1, y_front, y_tip, 0.0, tb["z_top"] + 1).val(),
        _box(tb["x0"] + tb["cheek"], tb["xt"] - 0.2, y_front, y_tip, 0.0,
             tb["zc"] - tb["rp"] + 0.01).val())
    body = body.cut(to_world(rotor_keepout(cfg), cfg))
    body = body.cut(to_world(rim_keepout(cfg), cfg)).clean()
    solids = sorted(body.Solids(), key=lambda q: -q.Volume())
    if len(solids) > 1 and sum(q.Volume() for q in solids[1:]) > 0.02 * solids[0].Volume():
        raise ValueError("crank hood is split")
    return solids[0]


def cap_pin_len(cfg: Config = CFG) -> float:
    tb = tower_box(cfg)
    return (tb["z_top"] - tb["pin_z"]) + PIN_BELOW - 0.5 + 2.0   # 2 mm proud of the roof
