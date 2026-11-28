"""Calibration coupons (stage 02).  Every coupon reuses production
dimensions so a fit chosen on a coupon transfers to the parts.  Labels are
engraved 7-segment numbers = clearance per side in 0.01 mm."""
from __future__ import annotations

import cadquery as cq
import numpy as np

from . import band as B
from . import frames as F
from . import drive as D
from . import track as T
from .config import CFG, Config
from .labels import seven_seg

V = cq.Vector
LADDER = (0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45)
FIT_STEPS = (0.05, 0.10, 0.15, 0.20)


def _label(body: cq.Workplane, value: float, x: float, y: float, top: float) -> cq.Workplane:
    """Engrave ``value`` (mm) as a two-digit number of 0.01 mm."""
    return body.cut(seven_seg(f"{int(round(value * 100)):02d}").translate((x, y, top)))


def _plate(w: float, d: float, th: float, cfg: Config) -> cq.Workplane:
    """Rounded plate with an elephant-foot chamfer on the bed side."""
    return (cq.Workplane("XY").box(w, d, th, centered=(False, False, False))
            .edges("|Z").fillet(1.5).faces("<Z").edges().chamfer(cfg.fits.elephant_foot))


def hole_ladder(cfg: Config = CFG) -> cq.Shape:
    """Vertical-axis bores (crank journal diameter + 2c): running-fit ladder
    for the gauge pin."""
    d = cfg.crank.journal_d
    pitch, th = d + 8.0, 5.0
    body = _plate(len(LADDER) * pitch + 4, d + 17.0, th, cfg)
    for k, c in enumerate(LADDER):
        x = 2 + pitch * (k + 0.5)
        body = body.cut(cq.Workplane("XY").circle(0.5 * d + c).extrude(th + 1)
                        .translate((x, 0.5 * d + 3.0, -0.5)))
        body = _label(body, c, x - 3.4, d + 9.0, th)
    return body.val()


def hole_ladder_horizontal(cfg: Config = CFG) -> cq.Shape:
    """Horizontal-axis bores, like the crank bearing in the tower."""
    d = cfg.crank.journal_d
    steps = (0.10, 0.20, 0.30, 0.40)
    pitch, hgt, dep = d + 8.0, d + 9.0, 8.0
    body = cq.Workplane("XY").box(len(steps) * pitch + 4, dep, hgt, centered=(False, False, False))
    for k, c in enumerate(steps):
        x = 2 + pitch * (k + 0.5)
        body = body.cut(cq.Workplane("XZ").circle(0.5 * d + c).extrude(-(dep + 1))
                        .translate((x, -0.5, 0.5 * d + 2.5)))
    for k, c in enumerate(steps):
        body = _label(body, c, 2 + pitch * (k + 0.5) - 3.4, 1.5, hgt)
    return body.val()


def gauge_pin(cfg: Config = CFG) -> cq.Shape:
    """Gauge journal (crank sleeve diameter) with a grip flange; prints
    vertical like the production sleeve."""
    d = cfg.crank.journal_d
    return (cq.Workplane("XY").circle(0.5 * d + 3).extrude(2.0)
            .faces(">Z").workplane().circle(0.5 * d).extrude(14.0)
            .faces(">Z").chamfer(0.5).val())


def tenon_ladder(cfg: Config = CFG) -> cq.Shape:
    """Production tenon slots at graded clearance in a plate as thick as the
    track ring; use with the tenon stub and a tusk key."""
    st = cfg.strut
    pitch, th = st.tenon_w + 9.0, cfg.track.thickness
    body = _plate(len(FIT_STEPS) * pitch + 4, 20.0, th, cfg)
    for k, c in enumerate(FIT_STEPS):
        x = 2 + pitch * (k + 0.5)
        body = body.cut(cq.Workplane("XY").box(st.tenon_w + 2 * c, st.plate_t + 2 * c, th + 2)
                        .translate((x, 6.0, 0.5 * th)))
        body = _label(body, c, x - 3.4, 12.0, th)
    return body.val()


def tenon_stub(cfg: Config = CFG) -> cq.Shape:
    """A production tenon (with its key window) on a small handle plate.
    Prints flat like the web of a band segment."""
    st = cfg.strut
    zf = cfg.ring_front_z
    poly = [(r, z - zf) for r, z in B.tenon_polygon(cfg)]
    r0, r1, z0, z1 = B.key_hole(cfg)
    body = (cq.Workplane("XY").polyline(poly).close().extrude(st.plate_t)
            .union(cq.Workplane("XY").rect(st.shoulder_w, 12.0).extrude(st.plate_t)
                   .translate((st.tenon_r, 6.4, 0))))
    hole = (cq.Workplane("XY").rect(r1 - r0, z1 - z0).extrude(st.plate_t + 2)
            .translate((0.5 * (r0 + r1), 0.5 * (z0 + z1) - zf, -1)))
    return body.cut(hole).val()


def rim_coupon(cfg: Config = CFG) -> cq.Shape:
    """30 degrees of the production V rim (no teeth) to roll on the roller."""
    t = cfg.track
    prof = [(t.r_out - 6.0, cfg.rim_z - 3.6), (t.r_out, cfg.rim_z - 3.6)] + T.rim_profile(cfg) \
        + [(t.r_out, cfg.rim_z + 3.6), (t.r_out - 6.0, cfg.rim_z + 3.6)]
    return (cq.Workplane("XZ").polyline(prof).close()
            .revolve(30.0, (0, 0, 0), (0, 1, 0)).val())


def fork_coupon(cfg: Config = CFG) -> cq.Shape:
    """One production roller fork (cheeks, thrust bosses, pin hole) on a
    flat foot: try the roller and its pin, roll the rim coupon in it."""
    from . import stand as S
    blk, pocket, bosses = S._fork(0, cfg)
    th = S.roller_polar(0, cfg)
    m = F.frame(S.roller_radius_rt(cfg) * F.e_r(th) + cfg.rim_z * F.E_Z, F.e_r(th), F.e_t(th))
    mi = np.linalg.inv(m)
    loc = F.to_location(mi)
    body = blk.moved(loc).cut(pocket.moved(loc)).fuse(*[b.moved(loc) for b in bosses])
    body = body.cut(S._roller_pin_hole(0, cfg).moved(loc))
    # lay it on the outer face of the bridge (local +X): rotate so +X points down
    body = body.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), 90.0)
    return body.clean()


def hex_ladder(cfg: Config = CFG) -> cq.Shape:
    """Hex bores for the crank shaft (across flats + 2c)."""
    af = cfg.crank.shaft_af
    pitch, th = 14.0, 6.0
    body = _plate(len(FIT_STEPS) * pitch + 4, 22.0, th, cfg)
    for k, c in enumerate(FIT_STEPS):
        x = 2 + pitch * (k + 0.5)
        body = body.cut(cq.Workplane("XY").polyline(D.hexagon(af, c)).close().extrude(th + 1)
                        .translate((x, 7.5, -0.5)))
        body = _label(body, c, x - 3.4, 14.5, th)
    return body.val()


def hex_stub(cfg: Config = CFG) -> cq.Shape:
    """30 mm of crank shaft section, printed lying on a flat like the part."""
    return (cq.Workplane("YZ").polyline(D.hexagon(cfg.crank.shaft_af)).close()
            .extrude(30.0).val())


COUPONS = {
    "coupon_hole_ladder": hole_ladder,
    "coupon_hole_ladder_horizontal": hole_ladder_horizontal,
    "coupon_gauge_pin": gauge_pin,
    "coupon_tenon_ladder": tenon_ladder,
    "coupon_tenon_stub": tenon_stub,
    "coupon_rim": rim_coupon,
    "coupon_fork": fork_coupon,
    "coupon_hex_ladder": hex_ladder,
    "coupon_hex_stub": hex_stub,
}
