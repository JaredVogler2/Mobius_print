"""The knot: a slatted Mobius band printed as ``n_seg`` rigid segments.

Reference surface (rotor frame RT):
    P(theta, s, t) = R e_r(theta) + s u(theta) + t n(theta)
    u = cos(alpha) e_r + sin(alpha) e_z,  n = -sin(alpha) e_r + cos(alpha) e_z
    alpha(theta) = theta/2 + alpha0
After one turn alpha has advanced by pi: the symmetric section closes on
itself with a half twist (one-sided band).

The band is built from ``n_slats`` FLAT slats: each slat is a straight bar
of the band section, oriented exactly as the reference surface at its mid
angle and bounded by two radial planes.  Neighbouring slats therefore step
by pi/n_slats (3 degrees) -- rigid discrete vanes approximating the Mobius
surface.  ``slats_per_seg`` slats are fused into one printed segment; its
first ``plate_t`` millimetres carry a web and a tusk tenon that fix it to
the hidden track ring.  A segment prints standing on that end face.
"""
from __future__ import annotations

import math
from functools import lru_cache

import cadquery as cq
import numpy as np
from scipy.spatial import ConvexHull

from . import frames as F
from .config import CFG, Config
from .labels import seven_seg

V = cq.Vector


def seg_bounds(k: int, cfg: Config = CFG) -> tuple[float, float]:
    """Exact angular boundaries of segment k (the joints lie on either side)."""
    return k * cfg.seg_angle, (k + 1) * cfg.seg_angle


def seg_range(k: int, cfg: Config = CFG) -> tuple[float, float]:
    """(theta0, theta1) of segment k at the centreline radius: where its
    joint faces cross the centreline circle."""
    j = 0.5 * cfg.band.joint_gap / cfg.band.r
    a, b = seg_bounds(k, cfg)
    return a + j, b - j


def joint_frame(k: int, cfg: Config = CFG) -> np.ndarray:
    """Frame of segment k's start joint face: the radial plane at the exact
    boundary moved by half the joint gap towards the segment, so that the
    gap between neighbours is ``joint_gap`` everywhere (not only on the
    centreline).  X = e_r, Y = e_z, local Z = -e_t (out of the segment)."""
    th = seg_bounds(k, cfg)[0]
    return F.trans(0.5 * cfg.band.joint_gap * F.e_t(th)) @ _radial_plane_frame(th)


def _joint_slab(k: int, cfg: Config) -> cq.Shape:
    """Region between segment k's two joint faces (offset half planes)."""
    a, b = seg_bounds(k, cfg)
    g = 0.5 * cfg.band.joint_gap
    R = 2.4 * cfg.sweep_r_max
    H = 4 * cfg.band.tip_radius
    half = []
    for th, sgn in ((a, +1), (b, -1)):
        box = (cq.Workplane("XY").box(2 * R, R, H).translate((0, 0.5 * R, 0)).val())
        m = F.frame(sgn * g * F.e_t(th), F.e_r(th), sgn * F.e_t(th))
        half.append(box.moved(F.to_location(m)))
    return half[0].intersect(half[1])


def slat_angles(k: int, cfg: Config = CFG) -> list[tuple[float, float]]:
    """(theta_a, theta_b) of every slat of segment k.  Slats are separated
    by ``groove_w``; the two outer limits leave half a joint gap."""
    b = cfg.band
    m = cfg.slats_per_seg
    t0, t1 = seg_bounds(k, cfg)
    hg = 0.5 * b.groove_w / b.r
    edges = [k * cfg.seg_angle + i * cfg.seg_angle / m for i in range(m + 1)]
    out = []
    for i in range(m):
        ta = t0 if i == 0 else edges[i] + hg
        tb = t1 if i == m - 1 else edges[i + 1] - hg
        out.append((ta, tb))
    return out


def groove_angles(k: int, cfg: Config = CFG) -> list[float]:
    """Slat seams inside segment k (the joints provide the other seams)."""
    m = cfg.slats_per_seg
    return [k * cfg.seg_angle + i * cfg.seg_angle / m for i in range(1, m)]


def _section_prism(th: float, half_len: float, cfg: Config, offset: float = 0.0) -> cq.Shape:
    """Straight prism of the (offset) band section oriented as the
    reference surface at ``th``, extruded +/- half_len along the tangent."""
    b = cfg.band
    hs, ht = b.half_w + offset, 0.5 * b.t + offset
    r = max(b.corner_r + offset, 0.3)
    wp = (cq.Workplane("XY").rect(2 * hs, 2 * ht).extrude(2 * half_len)
          .translate((0, 0, -half_len)).edges("|Z").fillet(r))
    m = F.frame(b.r * F.e_r(th), F.band_u(th, 0.0, cfg), F.band_n(th, 0.0, cfg))
    return wp.val().moved(F.to_location(m))


def _wedge(ta: float, tb: float, cfg: Config) -> cq.Shape:
    """Region between the radial half planes at ta and tb."""
    R = 2.2 * cfg.sweep_r_max
    pa, pb = R * F.e_r(ta), R * F.e_r(tb)
    return (cq.Workplane("XY").polyline([(0, 0), (pa[0], pa[1]), (pb[0], pb[1])]).close()
            .extrude(4 * cfg.band.tip_radius).translate((0, 0, -2 * cfg.band.tip_radius)).val())


def slat(ta: float, tb: float, cfg: Config = CFG) -> cq.Shape:
    """One flat slat: the band section at the slat's mid angle, bounded by
    two radial planes.  All faces are planes or corner cylinders."""
    tm = 0.5 * (ta + tb)
    half = cfg.band.r * (tb - ta) + 6.0
    return _section_prism(tm, half, cfg).intersect(_wedge(ta, tb, cfg))


STEP_BEVEL = 2.6      # depth of the 45 deg bevel under each slat step (mm)


STEP_DROP = 1.45      # vertical drop per mm of shrink: keeps <= 45 deg on a face tilted up to 27 deg


def _step_support(ta: float, tm: float, th0: float, cfg: Config) -> cq.Shape:
    """Bevel under the lower face of a slat (the face at ``ta``, the side a
    segment is printed from), at <= 45 deg to the PRINT vertical.

    Each slat is turned 3 deg against the one below it and separated from
    it by the seam groove, so its lower face would start in mid-air by up
    to 1.8 mm at the band's edges.  The support is that face shrunk by
    ``STEP_BEVEL`` and moved down by STEP_DROP * STEP_BEVEL along the print
    vertical (the segment prints standing on its first joint face, so the
    print vertical is e_t at the segment start, and a slat face is tilted
    up to 24 deg against the bed).  The extra drop keeps every side face
    within 45 deg of vertical in print.  Planar faces only; trimmed to the
    slat's own (extended) prism and to the segment."""
    b = cfg.band
    a = F.alpha(tm, 0.0, cfg)
    u = np.array([math.cos(a), math.sin(a)])
    n = np.array([-math.sin(a), math.cos(a)])
    c0 = np.array([b.r, 0.0])
    m = _radial_plane_frame(ta)
    down = -F.e_t(th0)                            # print "down" (world, rotor frame)
    dl = np.linalg.inv(m)[:3, :3] @ down          # ... in the slat-face frame

    def rect(grow: float, shift: np.ndarray) -> cq.Wire:
        hs, ht = b.half_w + grow, 0.5 * b.t + grow
        pts = [c0 + s_ * u + t_ * n for s_, t_ in ((-hs, -ht), (hs, -ht), (hs, ht), (-hs, ht))]
        vs = [V(float(q[0] + shift[0]), float(q[1] + shift[1]), float(shift[2])) for q in pts]
        return cq.Wire.makePolygon(vs + [vs[0]])

    over = 0.3                                    # overlap into the slat for a clean fuse
    top = rect(over, -over * dl)
    bottom = rect(-STEP_BEVEL, STEP_DROP * STEP_BEVEL * dl)
    frustum = cq.Solid.makeLoft([top, bottom], ruled=True).moved(F.to_location(m))
    return (frustum.intersect(_section_prism(tm, 12.0, cfg))
            .intersect(_wedge(th0, ta + (over + 0.2) / b.r, cfg)))


def _radial_plane_frame(th: float) -> np.ndarray:
    """Frame whose XY plane is the radial plane at ``th``: X = e_r,
    Y = e_z, Z = -e_t (so +local Z points to DEcreasing theta)."""
    return F.frame([0, 0, 0], F.e_r(th), F.E_Z)


def first_slat_angle(k: int, cfg: Config = CFG) -> float:
    ta, tb = slat_angles(k, cfg)[0]
    return 0.5 * (ta + tb)


def web_polygon(k: int, cfg: Config = CFG) -> list[tuple[float, float]]:
    """(r, z) outline of the web joining the first slat to the tenon
    shoulder: convex hull of the nearest stretch of slat and the shoulder."""
    b, st = cfg.band, cfg.strut
    a = F.alpha(first_slat_angle(k, cfg), 0.0, cfg)
    u = np.array([math.cos(a), math.sin(a)])
    n = np.array([-math.sin(a), math.cos(a)])
    c0 = np.array([b.r, 0.0])
    zf = cfg.ring_front_z
    sc = float(np.dot(np.array([st.tenon_r, zf]) - c0, u))
    half = 0.5 * st.web_span
    lim = b.half_w - b.corner_r
    lo, hi = -lim + half, lim - half
    # keep the whole web inside the ring's outer radius (the stand is only
    # guaranteed clear of that cylinder): limit the radius of the stretch
    d_rho = (cfg.track.r_out - 4.5) - b.r
    ca = math.cos(a)
    if ca > 1e-6:
        hi = min(hi, d_rho / ca - half)
    elif ca < -1e-6:
        lo = max(lo, d_rho / ca + half)
    sc = min(max(sc, lo), hi)
    pts = [c0 + (sc + ds) * u + dt * n
           for ds in (-half, half) for dt in (-0.5 * b.t + 0.6, 0.5 * b.t - 0.6)]
    for dr in (-0.5, 0.5):                       # the shoulder stands FOOT_LIFT off the ring
        pts.append(np.array([st.tenon_r + dr * st.shoulder_w, zf + FOOT_LIFT]))
        pts.append(np.array([st.tenon_r + dr * st.shoulder_w, zf + 2.0]))
    pts = np.array(pts)
    hull = ConvexHull(pts)
    return [tuple(pts[i]) for i in hull.vertices]


def tenon_polygon(cfg: Config = CFG) -> list[tuple[float, float]]:
    st = cfg.strut
    z0 = cfg.ring_land_z - st.tenon_out
    r0, r1 = st.tenon_r - 0.5 * st.tenon_w, st.tenon_r + 0.5 * st.tenon_w
    return [(r0, cfg.ring_front_z + 0.5), (r1, cfg.ring_front_z + 0.5),
            (r1, z0 + 0.8), (r1 - 0.8, z0), (r0 + 0.8, z0), (r0, z0 + 0.8)]


def key_hole(cfg: Config = CFG) -> tuple[float, float, float, float]:
    """(r0, r1, z0, z1) of the tusk-key window in the tenon.  It starts
    0.4 mm inside the ring so the wedge always bears on the ring land."""
    st, f = cfg.strut, cfg.fits
    zl = cfg.ring_land_z
    return (st.tenon_r - 0.5 * st.key_h - f.snug, st.tenon_r + 0.5 * st.key_h + f.snug,
            zl - 0.5 * (st.key_w0 + st.key_w1), zl + 0.4)


# Segment seat (exact constraint, nothing relies on friction):
#   * a radial V rib under the far end of each foot sits in a V groove in
#     the ring's front face: it fixes the segment along the ring and against
#     turning about its tenon (positive location);
#   * two small pads at the joint end of the foot, inside and outside the
#     tenon slot, rest on the ring face;
#   * the tusk key clamps between the two (its pull acts 0.7 mm beyond the
#     pads, towards the rib), so both stay loaded.
# Pads and rib are ~9.5 mm apart along the ring, so a rib seat printed
# ``VSEAT_ERR`` off tilts the segment by only atan(0.05 / 9.5) = 0.3 deg.
# The rest of the foot stands FOOT_LIFT off the ring face: 0.3 mm, so the
# pads (bumps on a face that is vertical in print, 3-4 layers tall) stand
# well proud of the perimeter's rounding and cannot print flush.
VSEAT_Z = -10.3           # rib centre, joint frame (local Z = -e_t): the far end of the foot
VSEAT_R = (44.6, 55.0)    # radial extent of the rib (its groove ends 0.3 short of it, leaving 0.7 mm
                          # of full face beyond the ring's 0.6 mm inner chamfer: no knife edge)
VSEAT_H = 1.05            # rib height below the foot (tip 0.75 below the ring face)
VSEAT_W = 1.25            # rib half width at the foot; 45 deg flanks, 0.4 flat tip
VSEAT_CLEAR = 0.02        # groove offset in the CAD (zero for printing purposes; no boolean contact)
VSEAT_ERR = 0.05          # mm: assumed print error of a rib end across the groove, or of its seat depth
FOOT_LIFT = 0.30          # foot underside above the ring face (between the pads and the rib)
PAD_Z = (-0.45, -1.15)    # seat pads along the foot (joint frame), above the first layers' squash
PAD_LIFT = VSEAT_CLEAR    # pads touch the ring face (CAD offset only)


def pad_spans(cfg: Config = CFG) -> list[tuple[float, float]]:
    """Radial spans of the two seat pads: on the flat of the ring face
    inside the tenon slot (clear of the face's inner chamfer) and outside
    it (clear of the slot's mouth chamfer), each 0.15 mm off the edges."""
    st, f, t = cfg.strut, cfg.fits, cfg.track
    mouth = 0.5 * st.tenon_w + f.snug + f.elephant_foot
    r_lo = t.r_in + 0.6 + 0.15
    return [(r_lo, st.tenon_r - mouth - 0.15),
            (st.tenon_r + mouth + 0.15, st.tenon_r + 0.5 * st.shoulder_w - 0.1)]


def vseat_tilt_lever() -> float:
    """Distance along the ring between the seat pads and the V rib."""
    return abs(VSEAT_Z - 0.5 * (PAD_Z[0] + PAD_Z[1]))


def vseat_rib(cfg: Config = CFG) -> cq.Shape:
    """The V rib of a foot, in the joint frame."""
    y0 = cfg.ring_front_z + FOOT_LIFT
    zr, w, h = VSEAT_Z, VSEAT_W, VSEAT_H
    pts = [(y0 + 0.3, zr - w - 0.3), (y0, zr - w), (y0 - h, zr - (w - h)), (y0 - h, zr + (w - h)),
           (y0, zr + w), (y0 + 0.3, zr + w + 0.3)]
    return (cq.Workplane("YZ", origin=(VSEAT_R[0], 0, 0)).polyline(pts).close()
            .extrude(VSEAT_R[1] - VSEAT_R[0]).val())


def vseat_groove(cfg: Config = CFG) -> cq.Shape:
    """The matching groove in the ring's front face (joint frame), with a
    0.2 mm relief at its mouth for the first layer's squash (the ring
    prints face down, the groove on the bed)."""
    zf = cfg.ring_front_z
    zr = VSEAT_Z
    wg = (VSEAT_W - FOOT_LIFT) + VSEAT_CLEAR * math.sqrt(2.0)     # half width at the face
    v = [(zf + 1.0, zr - wg - 1.0), (zf, zr - wg), (zf - wg, zr), (zf, zr + wg), (zf + 1.0, zr + wg + 1.0)]
    r0, r1 = VSEAT_R[0] - 0.3, VSEAT_R[1] + 0.6
    groove = (cq.Workplane("YZ", origin=(r0, 0, 0)).polyline(v).close().extrude(r1 - r0).val())
    relief = (cq.Workplane("XY").box(r1 - r0, 1.2, 2.3)
              .translate((0.5 * (r0 + r1), zf + 0.4, zr)).val())
    return groove.fuse(relief)


def vseat_yaw_tol(cfg: Config = CFG) -> float:
    """Yaw (rad) of a clamped segment when one end of its rib is printed
    ``VSEAT_ERR`` off across the groove."""
    return math.atan(VSEAT_ERR / (VSEAT_R[1] - VSEAT_R[0]))


def vseat_tilt_tol(cfg: Config = CFG) -> float:
    """Tilt (rad) of a clamped segment about a radial axis through its pads
    when the rib's seat is printed ``VSEAT_ERR`` deeper or shallower."""
    return math.atan(VSEAT_ERR / vseat_tilt_lever())


def seat_pads(cfg: Config = CFG) -> cq.Shape:
    """The two seat pads of a foot (joint frame), fused into the foot."""
    zf = cfg.ring_front_z
    y0, y1 = zf + PAD_LIFT, zf + FOOT_LIFT + 0.05
    pads = []
    for r0, r1 in pad_spans(cfg):
        pads.append(cq.Workplane("XY").box(r1 - r0, y1 - y0, PAD_Z[0] - PAD_Z[1])
                    .translate((0.5 * (r0 + r1), 0.5 * (y0 + y1), 0.5 * (PAD_Z[0] + PAD_Z[1]))).val())
    return pads[0].fuse(pads[1])


@lru_cache(maxsize=None)
def segment(k: int, cfg: Config = CFG) -> cq.Shape:
    """Band segment k (rotor frame): ``slats_per_seg`` flat slats joined by
    recessed bridges (the seam grooves), a 45 deg bevel under every step so
    it prints without support, plus web, tusk tenon and an engraved index
    on its bed face.  Planar faces and corner cylinders throughout."""
    b, st = cfg.band, cfg.strut
    th0, th1 = seg_bounds(k, cfg)
    pieces = [slat(ta, tb, cfg) for ta, tb in slat_angles(k, cfg)]
    for tg in groove_angles(k, cfg):                  # seam bridges (groove floors)
        pieces.append(_section_prism(tg, 0.5 * b.groove_w + 0.6, cfg, offset=-b.groove_d))
    for ta, tb in slat_angles(k, cfg)[1:]:            # printable underside of every step
        pieces.append(_step_support(ta, 0.5 * (ta + tb), th0, cfg))
    # web + tenon: a plate on the start joint face, growing towards +theta;
    # the foot widens the shoulder that the tusk key clamps on the ring face
    m0 = joint_frame(k, cfg)
    zf = cfg.ring_front_z
    fh = st.foot_h - FOOT_LIFT
    plate = (cq.Workplane("XY").polyline(web_polygon(k, cfg)).close().extrude(-st.plate_t)
             .union(cq.Workplane("XY").polyline(tenon_polygon(cfg)).close().extrude(-st.plate_t))
             .union(cq.Workplane("XY").box(st.shoulder_w, fh, st.foot_t)
                    .translate((st.tenon_r, zf + FOOT_LIFT + 0.5 * fh, -0.5 * st.foot_t)))
             .union(cq.Workplane().add(vseat_rib(cfg)))
             .union(cq.Workplane().add(seat_pads(cfg))))
    r0, r1, z0, z1 = key_hole(cfg)
    hole = (cq.Workplane("XY").rect(r1 - r0, z1 - z0).extrude(-(st.plate_t + 2))
            .translate((0.5 * (r0 + r1), 0.5 * (z0 + z1), 1.0)))
    # 45 deg chamfer on the tenon's two long bed edges (elephant's foot vs
    # the 0.1 mm slot fit)
    ch = cfg.fits.elephant_foot
    z_lo = cfg.ring_land_z - st.tenon_out - 1.0
    for r_e, sgn in ((st.tenon_r - 0.5 * st.tenon_w, +1.0), (st.tenon_r + 0.5 * st.tenon_w, -1.0)):
        tri = (cq.Workplane("XZ", origin=(0, z_lo, 0))
               .polyline([(r_e - sgn * 0.01, 0.01), (r_e + sgn * ch, 0.01), (r_e - sgn * 0.01, -ch)])
               .close().extrude(-(zf + 0.5 - z_lo)))
        plate = plate.cut(tri)
    pieces.append(plate.cut(hole).val().moved(F.to_location(m0)))
    solid = pieces[0].fuse(*pieces[1:]).clean().intersect(_joint_slab(k, cfg)).clean()
    # index label on the bed (joint) face of the first slat, near one end
    tm = first_slat_angle(k, cfg)
    u, n = F.band_u(tm, 0.0, cfg), F.band_n(tm, 0.0, cfg)
    # the bed face is the radial plane theta0: project the label frame onto it
    et0 = F.e_t(th0)
    u0 = u - (u @ et0) * et0
    u0 /= np.linalg.norm(u0)
    n0 = np.cross(et0, u0)
    origin = (b.r * F.e_r(th0) + 0.5 * b.joint_gap * et0 + (0.5 * b.half_w + 3.5) * u0
              - 2.0 * n0)
    # cutter: X along the text, engraving towards -Z_local; -Z_local must be +e_t
    ml = F.frame(origin, -u0, n0)                    # z = -u0 x n0 = -et0
    lab = seven_seg(f"{k + 1:02d}", h=4.0, depth=0.5).val().moved(F.to_location(ml))
    return solid.cut(lab)


@lru_cache(maxsize=None)
def tusk_key(cfg: Config = CFG) -> cq.Shape:
    """Wedge key locking a tenon behind the ring.  Modelled lying on its
    flat (ring-side) face: X = length (driving direction), Y = taper width,
    Z = height."""
    st = cfg.strut
    pts = [(0, 0), (st.key_len, 0), (st.key_len, st.key_w1), (0, st.key_w0)]
    return (cq.Workplane("XY").polyline(pts).close().extrude(st.key_h - 0.2)
            .edges("|Z").chamfer(0.3).val())


def segment_print_matrix(k: int, cfg: Config = CFG) -> np.ndarray:
    """Rotor frame -> print frame for segment k: the start joint face lies on
    the bed, the segment grows along +Z (= +e_t at the segment start)."""
    th0, _ = seg_bounds(k, cfg)
    m = np.eye(4)
    m[0, :3], m[1, :3], m[2, :3] = F.E_Z, F.e_r(th0), F.e_t(th0)
    return m
