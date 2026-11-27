"""Calibration coupons (stage 02).  Every coupon reuses the production
geometry functions so that a fit chosen on a coupon transfers to the parts.
Labels are engraved 7-segment numbers = clearance per side in 0.01 mm."""
from __future__ import annotations

import math

import cadquery as cq

from . import gears as G
from . import parts_core as PC
from . import parts_drive as PD
from . import parts_frame as PF
from .config import CFG, Config

V = cq.Vector
SEG = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc",
       "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abfgcd"}
LADDER = (0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45)
FIT_STEPS = (0.05, 0.10, 0.15, 0.20)


def seven_seg(text: str, h: float = 5.0, depth: float = 0.6) -> cq.Workplane:
    """Engraving cutter for a number: origin at lower-left, top face z = 0."""
    w, t = 0.5 * h, 0.14 * h
    segs = dict(a=(0.5 * w, h, w, t), d=(0.5 * w, 0, w, t), g=(0.5 * w, 0.5 * h, w, t),
                f=(0, 0.75 * h, t, 0.5 * h), b=(w, 0.75 * h, t, 0.5 * h),
                e=(0, 0.25 * h, t, 0.5 * h), c=(w, 0.25 * h, t, 0.5 * h))
    out = None
    for k, ch in enumerate(text):
        for sname in SEG[ch]:
            cx, cy, sx, sy = segs[sname]
            b = (cq.Workplane("XY").box(max(sx, t), max(sy, t), depth,
                                        centered=(True, True, False))
                 .translate((cx + k * (w + 2 * t + 0.6), cy, -depth)))
            out = b if out is None else out.union(b)
    return out


def _label(body: cq.Workplane, value: float, x: float, y: float, top: float) -> cq.Workplane:
    """Engrave ``value`` (mm) as a two-digit number of 0.01 mm."""
    txt = f"{int(round(value * 100)):02d}"
    return body.cut(seven_seg(txt).translate((x, y, top)))


def _plate(w: float, d: float, th: float, cfg: Config, z0: float = 0.0) -> cq.Workplane:
    """Rounded plate with an elephant-foot chamfer on the bed side."""
    return (cq.Workplane("XY").box(w, d, th, centered=(False, False, False))
            .translate((0, 0, z0)).edges("|Z").fillet(1.5)
            .faces("<Z").edges().chamfer(cfg.fits.elephant_foot))


def hole_ladder(cfg: Config = CFG, d: float = 5.0) -> cq.Shape:
    """Vertical-axis holes d + 2c for the clearance ladder; use with the
    gauge pin."""
    n, pitch, th = len(LADDER), 13.0, 5.0
    body = _plate(n * pitch + 4, 22.0, th, cfg)
    for k, c in enumerate(LADDER):
        x = 2 + pitch * (k + 0.5)
        body = body.cut(cq.Workplane("XY").circle(0.5 * d + c).extrude(th + 1)
                        .translate((x, 7.0, -0.5)))
        body = _label(body, c, x - 3.4, 13.5, th)
    return body.val()


def hole_ladder_horizontal(cfg: Config = CFG, d: float = 5.0) -> cq.Shape:
    """Horizontal-axis holes (print as modelled: hole axis along Y)."""
    steps = (0.10, 0.20, 0.30, 0.40)
    pitch, hgt, dep = 13.0, 12.0, 8.0
    body = cq.Workplane("XY").box(len(steps) * pitch + 4, dep, hgt, centered=(False, False, False))
    for k, c in enumerate(steps):
        x = 2 + pitch * (k + 0.5)
        body = body.cut(cq.Workplane("XZ").circle(0.5 * d + c).extrude(-(dep + 1))
                        .translate((x, -0.5, 0.5 * hgt - 1.5)))
        body = _label(body, c, x - 3.4, 1.5, hgt)
    return body.val()


def gauge_pin(cfg: Config = CFG, d: float = 5.0) -> cq.Shape:
    """Gauge pin d x 14 with a grip flange (prints vertical: true roundness)."""
    return (cq.Workplane("XY").circle(0.5 * d + 3).extrude(2.0)
            .faces(">Z").workplane().circle(0.5 * d).extrude(14.0)
            .faces(">Z").chamfer(0.4).val())


def pocket_ladder(cfg: Config = CFG) -> cq.Shape:
    """Vane tenon pockets with graded snug clearance and the production
    crush ribs; find the first pocket the plank presses into by hand."""
    v, ins = cfg.vane, cfg.insert
    pitch, th = v.thickness + 5.0, 6.0
    xc = 3.0 + 0.5 * v.width + 0.5
    body = _plate(v.width + 18.0, len(FIT_STEPS) * pitch + 4, th, cfg)
    depth = ins.slot_depth
    for k, c in enumerate(FIT_STEPS):
        y = 2 + pitch * (k + 0.5)
        off = PC.pocket_offset(cfg, c)
        face = cq.Face.makeFromWires(PC.section_wire(cfg, off, th - depth))
        cut = cq.Solid.extrudeLinear(face, V(0, 0, depth + 1)).translate(V(xc, y, 0))
        body = body.cut(cq.Workplane("XY").add(cut))
        hh = PC.section_dims(cfg, off)[1]
        for x in (-7.3, 7.3):
            for sg in (+1, -1):
                rib = (cq.Workplane("XY").box(ins.rib_w, ins.rib_h + 0.4, depth - 0.9)
                       .translate((xc + x, y + sg * (hh - 0.5 * ins.rib_h + 0.2),
                                   th - 0.5 * (depth - 0.9) - 0.7)))
                body = body.union(rib)
        body = _label(body, c, v.width + 9.0, y - 2.5, th)
    return body.val()


def test_blade(cfg: Config = CFG) -> cq.Shape:
    """Short twisted lens stub with the production end geometry."""
    return PC.vane(cfg)


def bowtie_ladder(cfg: Config = CFG) -> cq.Shape:
    """Bow-tie sockets (full height, both halves) at graded clearance; try
    the production key in each.  Prints as modelled."""
    h = cfg.hoop
    pitch = 13.0
    body = _plate(len(FIT_STEPS) * pitch + 4, h.key_depth + 10.0, 2 * h.half_t, cfg, -h.half_t)
    for k, c in enumerate(FIT_STEPS):
        x = 2 + pitch * (k + 0.5)
        cut = (cq.Workplane("XZ", origin=(x, -1.0, 0)).polyline(PF.bowtie_polygon(cfg, c))
               .close().extrude(-(h.key_depth + 1.0)))
        body = body.cut(cut)
        body = _label(body, c, x - 3.4, h.key_depth + 2.5, h.half_t)
    return body.val()


def hex_ladder(cfg: Config = CFG) -> cq.Shape:
    """Hex bores for the crank shaft (across flats + 2c)."""
    af = cfg.drive.shaft_af
    pitch, th = 14.0, 6.0
    body = _plate(len(FIT_STEPS) * pitch + 4, 22.0, th, cfg)
    for k, c in enumerate(FIT_STEPS):
        x = 2 + pitch * (k + 0.5)
        body = body.cut(cq.Workplane("XY").polyline(PD.hexagon(af, c)).close().extrude(th + 1)
                        .translate((x, 7.5, -0.5)))
        body = _label(body, c, x - 3.4, 14.5, th)
    return body.val()


def hex_stub(cfg: Config = CFG) -> cq.Shape:
    """30 mm of crank shaft section, printed lying on a flat like the part."""
    return (cq.Workplane("YZ").polyline(PD.hexagon(cfg.drive.shaft_af)).close()
            .extrude(30.0).val())


def spur_mesh_plate(cfg: Config = CFG) -> cq.Shape:
    """Two posts at the working centre distance of the crank stage."""
    pin, ring, cd, _ = G.drive_pair(cfg)
    body = (cq.Workplane("XY").box(cd + 2 * ring.r_tip + 6, 2 * ring.r_tip + 6, 3.0,
                                   centered=(False, True, False))
            .edges("|Z").fillet(4.0))
    x0 = ring.r_tip + 3
    for x in (x0, x0 + cd):
        body = body.union(cq.Workplane("XY").circle(2.5 - cfg.fits.rotating).extrude(3.0 + 5.0)
                          .translate((x, 0, 0)))
    return body.val()


def spur_test_gear(cfg: Config = CFG, which: str = "pinion") -> cq.Shape:
    pin, ring, _, _ = G.drive_pair(cfg)
    g = pin if which == "pinion" else ring
    gear = cq.Workplane("XY").add(G.spur_gear(g, cfg.drive.face_ring))
    return gear.cut(cq.Workplane("XY").circle(2.5).extrude(10)).val()


COUPONS = {
    "coupon_hole_ladder": hole_ladder,
    "coupon_hole_ladder_horizontal": hole_ladder_horizontal,
    "coupon_gauge_pin_d5": gauge_pin,
    "coupon_pocket_ladder": pocket_ladder,
    "coupon_bowtie_ladder": bowtie_ladder,
    "coupon_hex_ladder": hex_ladder,
    "coupon_hex_stub": hex_stub,
    "coupon_spur_plate": spur_mesh_plate,
    "coupon_spur_pinion": lambda c=CFG: spur_test_gear(c, "pinion"),
    "coupon_spur_gear24": lambda c=CFG: spur_test_gear(c, "ring"),
}
