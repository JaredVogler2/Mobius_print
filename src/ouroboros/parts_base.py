"""Pedestal, drive cover (guard) and pins.  Modelled in WORLD coordinates."""
from __future__ import annotations

import math
from functools import lru_cache

import cadquery as cq
import numpy as np

from . import frames as F
from . import gears as G
from . import layout as L
from . import parts_drive as D
from . import parts_frame as PF
from .config import CFG, Config

V = cq.Vector


def to_world(shape: cq.Shape, cfg: Config = CFG) -> cq.Shape:
    """Ring coordinates -> world."""
    return shape.moved(F.to_location(F.ring_to_world(cfg)))


def _cyl_along(p0, p1, r: float) -> cq.Shape:
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    return cq.Solid.makeCylinder(r, float(np.linalg.norm(d)), V(*p0), V(*d))


@lru_cache(maxsize=None)
def sweep_keepout(cfg: Config = CFG) -> cq.Shape:
    """Union of swept volumes (plus ``layout.keepout`` margin) of the moving
    ring parts near the pedestal: stations -2..+2, in RING coordinates."""
    k = cfg.layout.keepout
    h = 0.5 * cfg.ring.edge
    r_vane = math.hypot(cfg.ribbon_half_width, 0.5 * cfg.vane.t_center + cfg.insert.cuff_wall) + k
    r_ins = cfg.insert.r_body + k
    r_ring = G.drive_pair(cfg)[1].r_tip + k
    out = []
    for i in (-2, -1, 0, 1, 2):
        m = F.station_frame(i, cfg)
        pt = lambda x: F.apply(m, [x, 0, 0])
        out.append(_cyl_along(pt(-h), pt(h), r_ins))           # gear bodies
        # wings + blade: everything behind the wing start plane
        x_plus = h - cfg.insert.wing_z0 + k
        x_minus = -x_plus
        if i == 0:                       # drive insert: spur ring, no wing
            x_plus = h - cfg.insert_back_z + k
        out.append(_cyl_along(pt(x_minus), pt(x_plus), r_vane))
    m0 = F.station_frame(0, cfg)
    z0 = h - cfg.insert_back_z - k
    out.append(_cyl_along(F.apply(m0, [z0, 0, 0]),
                          F.apply(m0, [h - cfg.insert.land_z, 0, 0]), r_ring))
    return out[0].fuse(*out[1:]).clean()


def crank_frame_world(cfg: Config = CFG) -> np.ndarray:
    """CK -> W at crank angle 0 (arm pointing +Z world... see kinematics)."""
    c = L.crank_axis_world(cfg)
    return F.frame([0.0, c[1], c[2]], [1, 0, 0], [0, 1, 0])


def _base_slab(cfg: Config) -> cq.Workplane:
    lay = cfg.layout
    return (cq.Workplane("XY").box(lay.ped_x, lay.ped_y, lay.ped_deck,
                                   centered=(True, True, False))
            .translate((0, lay.ped_y_center, 0))
            .edges("|Z").fillet(lay.ped_corner_r)
            .faces(">Z").edges().chamfer(1.6)
            .faces("<Z").edges().chamfer(0.8))


def _saddle_ring(cfg: Config) -> tuple[cq.Shape, cq.Shape]:
    """(block, cut) of the hoop saddle in RING coordinates."""
    lay, h, f = cfg.layout, cfg.hoop, cfg.fits
    ro = cfg.hoop_r_out
    zt = h.half_t + f.sliding + lay.saddle_wall
    block = (cq.Workplane("XY").box(2 * lay.saddle_half_x, 60.0, 2 * zt)
             .translate((0, -(lay.saddle_r_top + 30.0), 0))
             .edges("|Z and >Y").fillet(5.0).val())
    keep = (cq.Workplane("XY").circle(ro + 60).circle(lay.saddle_r_top)
            .extrude(40).translate((0, 0, -20)).val())
    block = block.intersect(keep)
    zs = h.half_t + f.sliding
    slot = (cq.Workplane("XY").circle(ro + f.sliding).circle(cfg.hoop_r_in - 3)
            .extrude(2 * zs).translate((0, 0, -zs)).val())
    lugp = (cq.Workplane("XY").box(h.lug_w + 2 * f.sliding, h.lug_h + 6.0, 2 * zs)
            .translate((0, -(ro + 0.5 * h.lug_h - 2.0 + 0.3), 0)).val())
    pin = (cq.Workplane("XY").circle(0.5 * h.lug_pin_d + f.snug)
           .extrude(60).translate((0, -PF.lug_pin_y(cfg), -30)).val())
    return block, slot.fuse(lugp).fuse(pin)


def bearing_blocks_world(cfg: Config = CFG) -> dict:
    """World boxes (x0, x1, y0, y1, z_top) of bearing 1 pillar and towers."""
    st = D.stations_x(cfg)
    c = L.crank_axis_world(cfg)
    rj = 0.5 * cfg.drive.journal_d
    zt = c[2] + rj + 3.2
    return dict(
        b1=(st["b1_0"], st["b1_1"], c[1] - rj - 2.2, c[1] + rj + 3.5, zt),
        tower=(st["wall0"], st["wall1"], c[1] - rj - 3.5, c[1] + rj + 3.5, zt))


def _u_bore(x0, x1, cfg: Config) -> cq.Shape:
    """Bearing bore + upward slot (world), for a journal of the crank."""
    c = L.crank_axis_world(cfg)
    r = 0.5 * cfg.drive.journal_d + cfg.fits.rotating
    cyl = _cyl_along([x0 - 1, c[1], c[2]], [x1 + 1, c[1], c[2]], r)
    slot = (cq.Workplane("XY").box(x1 - x0 + 2, 2 * r, 40, centered=(True, True, False))
            .translate((0.5 * (x0 + x1), c[1], c[2])).val())
    return cyl.fuse(slot)


def _box(x0, x1, y0, y1, z0, z1) -> cq.Workplane:
    return (cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0)
            .translate((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1))))


def _cradle_ring(cfg: Config) -> cq.Shape:
    """Rear cradle behind the hoop (RING coords): a 4 mm plate following the
    hoop's rear face over +/- rest_angle, opened up with triangular windows
    so it reads as two A-frame trusses.  Lies entirely at ring radius
    >= saddle_r_top + 1 (outside every vane sweep)."""
    lay, h, f = cfg.layout, cfg.hoop, cfg.fits
    z1 = -(h.half_t + f.sliding)
    z0 = z1 - lay.saddle_wall
    a = math.radians(lay.rest_angle_deg)
    R = cfg.hoop_r_out + 70.0
    pts = [(0, 0), (-R * math.sin(a), -R * math.cos(a)), (0, -1.6 * R),
           (R * math.sin(a), -R * math.cos(a))]
    sector = cq.Workplane("XY").polyline(pts).close().extrude(z1 - z0).translate((0, 0, z0))
    hole = cq.Workplane("XY").circle(lay.saddle_r_top + 1.0).extrude(40).translate((0, 0, -30))
    xlim = cq.Workplane("XY").box(2 * lay.cradle_half_x, 400, 40)
    plate = sector.cut(hole).intersect(xlim)
    rim = cfg.hoop_r_out + lay.cradle_rim                     # material under the hoop
    y_deck = -deck_ring_y(cfg) + 2.5
    x0, x1 = lay.window_x0, lay.cradle_half_x - 5.5
    arc = lambda x: -math.sqrt(rim * rim - x * x)
    sag = rim - math.sqrt(rim * rim - (0.5 * (x1 - x0)) ** 2) + 0.5
    for sx in (+1, -1):
        quad = [(sx * x0, y_deck), (sx * x1, y_deck), (sx * x1, arc(x1) - sag),
                (sx * x0, max(arc(x0) - sag, y_deck + 0.8))]
        win = (cq.Workplane("XY").polyline(quad).close()
               .offset2D(-1.6).offset2D(1.6).extrude(40).translate((0, 0, -20)))
        plate = plate.cut(win)
    return plate.val()


def deck_ring_y(cfg: Config = CFG) -> float:
    """Distance below the ring centre (ring -y) at which the cradle plate
    meets the deck plane."""
    t = cfg.ring.tilt
    zc = L.ring_center_world(cfg)[2]
    zr = -(cfg.hoop.half_t + cfg.fits.sliding + 0.5 * cfg.layout.saddle_wall)
    return (zc + zr * math.sin(t) - cfg.layout.ped_deck) / math.cos(t)


@lru_cache(maxsize=None)
def pedestal(cfg: Config = CFG) -> cq.Shape:
    lay = cfg.layout
    c = L.crank_axis_world(cfg)
    above = _box(-200, 200, -200, 200, 0, 300).val()
    foot = _base_slab(cfg).val().BoundingBox()
    plan = (_box(foot.xmin, foot.xmax, foot.ymin, foot.ymax, 0, 300)
            .edges("|Z").fillet(lay.ped_corner_r).val())
    block, cut = _saddle_ring(cfg)
    body = _base_slab(cfg).val()
    for part in (block, _cradle_ring(cfg)):
        body = body.fuse(to_world(part, cfg).intersect(above).intersect(plan))
    bb = bearing_blocks_world(cfg)
    for key, (x0, x1, y0, y1, zt) in bb.items():
        pil = _box(x0, x1, y0, y1, 0.0, zt).edges("|Z").fillet(1.5).val()
        body = body.fuse(pil)
    body = body.clean()
    body = body.cut(to_world(cut, cfg))
    for key in ("b1", "tower"):
        x0, x1 = bb[key][0], bb[key][1]
        body = body.cut(_u_bore(x0, x1, cfg))
        py0, py1 = cover_pin_span(cfg)
        pin = _cyl_along([0.5 * (x0 + x1), py0, cover_pin_z(cfg)],
                         [0.5 * (x0 + x1), py1 + 30, cover_pin_z(cfg)],
                         0.5 * cfg.drive.cover_pin_d + cfg.fits.snug)
        body = body.cut(pin)
    body = body.cut(to_world(sweep_keepout(cfg), cfg))
    for sx in (-1, 1):                                  # bumper recesses
        for sy in (-1, 1):
            rec = (cq.Workplane("XY").circle(6.5).extrude(1.2)
                   .translate((sx * (0.5 * lay.ped_x - 16),
                               lay.ped_y_center + sy * (0.5 * lay.ped_y - 16), 0)).val())
            body = body.cut(rec)
    return body.clean()


def cover_pin_z(cfg: Config = CFG) -> float:
    c = L.crank_axis_world(cfg)
    return c[2] + 0.5 * cfg.drive.journal_d + cfg.fits.rotating + 2.2


def cover_pin_span(cfg: Config = CFG) -> tuple[float, float]:
    """(y0, y1) of the cover pins: blind in the front bearing wall, entering
    from the rear face of the pillars."""
    c = L.crank_axis_world(cfg)
    rj = 0.5 * cfg.drive.journal_d + cfg.fits.rotating
    return c[1] - rj - 1.2, c[1] + rj + 3.5


def cover_top_z(cfg: Config = CFG) -> float:
    return bearing_blocks_world(cfg)["b1"][4] + 2.4


@lru_cache(maxsize=None)
def drive_cover(cfg: Config = CFG) -> cq.Shape:
    """Removable guard over pinion and crank shaft; its tongues close the
    two U bearings and are locked by cross pins."""
    d, f = cfg.drive, cfg.fits
    st = D.stations_x(cfg)
    c = L.crank_axis_world(cfg)
    bb = bearing_blocks_world(cfg)
    pin_g = G.drive_pair(cfg)[0]
    zt = cover_top_z(cfg)
    hw, rt = 8.9, 5.5                                   # half width, tunnel r
    x0, x1 = st["pin0"] - 3.0, st["wall1"]
    body = _box(x0, x1, c[1] - hw, c[1] + hw, c[2] - 1.0, zt)
    rb = pin_g.r_tip + 1.3
    bulge = _box(x0, st["b1_0"] - 0.4, c[1] - rb - 1.8, c[1] + rb + 1.8, c[2] - 1.0, zt)
    body = body.union(bulge).edges("|X").fillet(1.2)
    tunnel = _cyl_along([x0 + 1.8, c[1], c[2]], [x1 + 1, c[1], c[2]], rt)
    tslot = _box(x0 + 1.8, x1 + 1, c[1] - rt, c[1] + rt, c[2] - 5, c[2]).val()
    pocket = _cyl_along([x0 + 1.8, c[1], c[2]], [st["b1_0"], c[1], c[2]], rb)
    pslot = _box(x0 + 1.8, st["b1_0"], c[1] - rb, c[1] + rb, c[2] - 5, c[2]).val()
    rfl = 0.5 * d.flange_d + 0.8                         # side sleeve flange
    fpocket = _cyl_along([st["wall0"] - 3.2, c[1], c[2]], [st["wall0"] + 1, c[1], c[2]], rfl)
    fslot = _box(st["wall0"] - 3.2, st["wall0"] + 1, c[1] - rfl, c[1] + rfl, c[2] - 5, c[2]).val()
    solid = body.val().cut(tunnel.fuse(tslot).fuse(pocket).fuse(pslot)
                           .fuse(fpocket).fuse(fslot))
    rj = 0.5 * d.journal_d + f.rotating
    for key in ("b1", "tower"):
        bx0, bx1, by0, by1, bz = bb[key]
        grown = _box(bx0 - 0.3, bx1 + 0.3, by0 - 5, by1 + 5, 0, bz + 0.3).val()
        solid = solid.cut(grown)
        tongue = _box(bx0 + 0.25, bx1 - 0.25, c[1] - rj + 0.15, c[1] + rj - 0.15,
                      c[2], bz + 1.0).val()
        tongue = tongue.cut(_cyl_along([bx0 - 1, c[1], c[2]], [bx1 + 1, c[1], c[2]], rj))
        solid = solid.fuse(tongue)
        py0, py1 = cover_pin_span(cfg)
        pin = _cyl_along([0.5 * (bx0 + bx1), py0, cover_pin_z(cfg)],
                         [0.5 * (bx0 + bx1), py1 + 30, cover_pin_z(cfg)],
                         0.5 * d.cover_pin_d + f.snug)
        solid = solid.cut(pin)
    solid = solid.cut(to_world(sweep_keepout(cfg), cfg)).clean()
    # The sweep keep-out can shave a thin strip of the front wall loose
    # from the body; such chips are not part of the design.
    solids = sorted(solid.Solids(), key=lambda q: -q.Volume())
    if len(solids) > 1:
        lost = sum(q.Volume() for q in solids[1:])
        if lost > 0.02 * solids[0].Volume():
            raise ValueError(f"drive cover split by keep-out ({lost:.0f} mm3 detached)")
    return solids[0]
