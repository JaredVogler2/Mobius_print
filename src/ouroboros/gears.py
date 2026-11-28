"""Gear geometry: spherical-involute straight bevels and involute spur gears.

Bevel teeth are exact spherical involutes: every flank is a conical ruled
surface through the common pitch-cone apex, so two gears built from the same
``BevelGeom`` are conjugate with constant velocity ratio (verified
numerically in ``analysis/mesh.py`` and ``tests``).

Gear-local frame GL: apex at the origin, +Z along the shaft from the apex
into the gear body.  A crown-type gear (gamma close to 90 deg) therefore has
its teeth pointing towards -Z / the apex plane.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import cadquery as cq
import numpy as np

from .config import CFG, Config

V = cq.Vector


# --------------------------------------------------------------------------
# Spherical involute bevel
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class BevelGeom:
    z: int
    gamma: float          # pitch cone half angle
    alpha: float          # pressure angle
    a_outer: float        # outer cone distance
    a_inner: float
    m_outer: float
    ha: float
    hf: float
    backlash: float       # circular backlash at outer pitch circle (pair)

    @property
    def r_pitch(self) -> float:
        return self.a_outer * math.sin(self.gamma)

    @property
    def theta_a(self) -> float:
        return math.atan(self.ha * self.m_outer / self.a_outer)

    @property
    def theta_f(self) -> float:
        return math.atan(self.hf * self.m_outer / self.a_outer)

    @property
    def gamma_a(self) -> float:      # face (tip) cone
        return self.gamma + self.theta_a

    @property
    def gamma_f(self) -> float:      # root cone
        return self.gamma - self.theta_f

    @property
    def gamma_b(self) -> float:      # base cone
        return math.asin(math.sin(self.gamma) * math.cos(self.alpha))

    @property
    def pitch_angle(self) -> float:
        return 2.0 * math.pi / self.z

    @property
    def half_thick(self) -> float:
        """Angular half thickness of a tooth on the pitch cone."""
        return math.pi / (2 * self.z) - self.backlash / (4.0 * self.r_pitch)

    @property
    def z_virtual(self) -> float:
        return self.z / math.cos(self.gamma)


def ring_teeth(cfg: Config = CFG, phase: float = 0.0) -> list[cq.Shape]:
    """The ring's teeth (gear-local frame), trimmed at both ends of the face
    (``Gear.ring_trim_heel`` / ``ring_trim_toe``)."""
    g = cfg.gear
    return bevel_teeth(ring_geom(cfg), phase, a_out=g.ring_a_out, a_in=g.ring_a_in,
                       tip_relief=g.toe_tip_relief)


def pinion_teeth(cfg: Config = CFG) -> list[cq.Shape]:
    """The pinion's teeth (gear-local frame), as fused into the part: they
    run on to the bearer, are crowned (thinned towards both ends of the
    ring's face) and lowered towards the toe."""
    g = cfg.gear
    gp = pinion_geom(cfg)
    return bevel_teeth(gp, math.pi / gp.z, a_out=cfg.bearer.pinion_a0, toe_relief=g.toe_relief,
                       tip_relief=g.toe_tip_relief, heel_relief=g.heel_relief,
                       crown_at=0.5 * (g.ring_a_in + g.ring_a_out))


def ring_geom(cfg: Config = CFG) -> BevelGeom:
    """Rotor ring gear (crown-like, gamma ~ 78.7 deg)."""
    g = cfg.gear
    return BevelGeom(z=g.z_ring, gamma=g.gamma_ring, alpha=g.pressure,
                     a_outer=g.cone_dist, a_inner=g.cone_dist_inner, m_outer=g.m_outer,
                     ha=g.ha_ring, hf=g.ha_pinion + g.clearance, backlash=g.backlash)


def pinion_geom(cfg: Config = CFG) -> BevelGeom:
    """Crank pinion (gamma ~ 11.3 deg); shares apex and cone distance."""
    g = cfg.gear
    return BevelGeom(z=g.z_pinion, gamma=g.gamma_pinion, alpha=g.pressure,
                     a_outer=g.cone_dist, a_inner=g.cone_dist_inner, m_outer=g.m_outer,
                     ha=g.ha_pinion, hf=g.ha_ring + g.clearance, backlash=g.backlash)


def sph_inv(theta, gamma_b: float):
    """Azimuth advance of the spherical involute at polar angle ``theta``.

    Spherical analogue of inv(a) = tan(a) - a.  Zero on the base cone; for
    theta below the base cone the flank is continued radially (returns 0).
    """
    theta = np.asarray(theta, dtype=float)
    c = np.clip(np.cos(theta) / math.cos(gamma_b), -1.0, 1.0)
    s = np.arccos(c)                       # unwrapped great-circle arc
    s = np.where(theta < gamma_b, 0.0, s)
    phi = s / math.sin(gamma_b)            # roll angle
    return phi - np.arctan2(np.sin(s), math.sin(gamma_b) * np.cos(s))


def flank_azimuth(g: BevelGeom, theta, side: int = +1):
    """Azimuth of the +/- flank of the tooth centred on azimuth 0."""
    return side * (g.half_thick + sph_inv(g.gamma, g.gamma_b)
                   - sph_inv(theta, g.gamma_b))


def flank_dirs(g: BevelGeom, thetas, side: int = +1) -> np.ndarray:
    """Unit vectors (from the apex) along one flank, one per polar angle."""
    thetas = np.asarray(thetas, dtype=float)
    psi = flank_azimuth(g, thetas, side)
    return np.stack([np.sin(thetas) * np.cos(psi),
                     np.sin(thetas) * np.sin(psi),
                     np.cos(thetas)], axis=-1)


def top_land(g: BevelGeom) -> float:
    """Tooth tip (top land) width at the outer end, mm."""
    psi = float(flank_azimuth(g, g.gamma_a, +1))
    return 2.0 * psi * g.a_outer * math.sin(g.gamma_a)


def _tooth_section(g: BevelGeom, lam: float, n: int = 14,
                   m_root: float = 0.07, m_tip: float = 0.05) -> cq.Wire:
    """Planar (gnomonic) section of one tooth at distance ``lam`` along the
    pitch generator of the tooth centre.  Sections at different ``lam`` are
    homothetic about the apex, so a ruled loft is exactly conical."""
    c = np.array([math.sin(g.gamma), 0.0, math.cos(g.gamma)])
    th = np.linspace(g.gamma_f - m_root, g.gamma_a + m_tip, n)
    plus = flank_dirs(g, th, +1)
    minus = flank_dirs(g, th, -1)

    def proj(p):
        return [V(*(lam * q / float(q @ c))) for q in p]

    pp, pm = proj(plus), proj(minus[::-1])
    edges = [cq.Edge.makeSpline(pp),
             cq.Edge.makeLine(pp[-1], pm[0]),
             cq.Edge.makeSpline(pm),
             cq.Edge.makeLine(pm[-1], pp[0])]
    return cq.Wire.assembleEdges(edges)


def _polar_pt(a: float, theta: float) -> tuple[float, float]:
    return (a * math.sin(theta), a * math.cos(theta))


def bevel_envelope(g: BevelGeom, m_root: float = 0.04, a_out: float | None = None,
                   a_in: float | None = None, tip_relief: float = 0.0) -> cq.Solid:
    """Solid of revolution bounding the toothed zone: between the inner and
    outer spheres, from just below the root cone up to the face cone.
    ``a_out`` / ``a_in`` trim the teeth at other spheres (the pinion's
    teeth run on past the ring's heel into its bearer cone; the ring's
    teeth are trimmed short of both ends of the pinion's).  ``tip_relief``
    (mm) lowers the tips at the toe, tapering to nothing at mid-face: a
    shaft tilted towards the toe keeps its tip clearance there."""
    a_out = g.a_outer if a_out is None else a_out
    a_in = g.a_inner if a_in is None else a_in
    t0, t1 = g.gamma_f - m_root, g.gamma_a
    tm = 0.5 * (t0 + t1)
    a_mid = 0.5 * (a_in + a_out)
    t_toe = t1 - tip_relief / a_in               # the tip cone at the toe, lowered
    wp = (cq.Workplane("XZ")
          .moveTo(*_polar_pt(a_in, t_toe))
          .lineTo(*_polar_pt(a_mid, t1))
          .lineTo(*_polar_pt(a_out, t1))
          .threePointArc(_polar_pt(a_out, tm), _polar_pt(a_out, t0))
          .lineTo(*_polar_pt(a_in, t0))
          .threePointArc(_polar_pt(a_in, 0.5 * (t0 + t_toe)), _polar_pt(a_in, t_toe))
          .close())
    return wp.revolve(360, (0, 0, 0), (0, 1, 0)).val()


def _relief_mm(g: BevelGeom, lam: float, toe: float, heel: float, a_c: float) -> float:
    """Circular thickness taken off at cone distance ``lam``: nothing at
    ``a_c``, ``toe`` mm at the inner end of the face, ``heel`` mm at its
    outer end, linear in between (and on beyond)."""
    if lam <= a_c:
        return toe * (a_c - lam) / (a_c - g.a_inner) if toe > 0.0 else 0.0
    return heel * (lam - a_c) / (g.a_outer - a_c) if heel > 0.0 else 0.0


def _relieved(g: BevelGeom, lam: float, toe_relief: float, heel_relief: float = 0.0,
              a_c: float | None = None) -> BevelGeom:
    """Geometry of the section at cone distance ``lam`` of a tooth thinned
    lengthwise (``_relief_mm``; by default only towards the toe, from
    nothing at the outer end)."""
    a_c = g.a_outer if a_c is None else a_c
    r = _relief_mm(g, lam, toe_relief, heel_relief, a_c)
    if r <= 0.0:
        return g
    from dataclasses import replace
    e = r / (2.0 * lam * math.sin(g.gamma))                 # angular half-thickness taken off
    return replace(g, backlash=g.backlash + 4.0 * g.r_pitch * e)


def bevel_tooth(g: BevelGeom, a_out: float | None = None, toe_relief: float = 0.0,
                a_in: float | None = None, tip_relief: float = 0.0, heel_relief: float = 0.0,
                crown_at: float | None = None) -> cq.Shape:
    """One tooth (centred on azimuth 0) trimmed to the toothed zone.  With
    ``toe_relief`` the tooth is thinned linearly towards its small end
    (lengthwise relief): a shaft that tilts in its bearings then loads the
    heel of the face instead of jamming at the toe.  With ``heel_relief``
    it is crowned: full thickness at ``crown_at``, thinned towards both
    ends, so a shaft that also yaws (skews the teeth) keeps its backlash."""
    lam1, lam2 = 0.80 * g.a_inner, 1.12 * g.a_outer
    if heel_relief > 0.0 or crown_at is not None:
        a_c = 0.5 * (g.a_inner + g.a_outer) if crown_at is None else crown_at
        wires = [_tooth_section(_relieved(g, lam, toe_relief, heel_relief, a_c), lam)
                 for lam in (lam1, a_c, lam2)]
    else:
        wires = [_tooth_section(_relieved(g, lam, toe_relief), lam) for lam in (lam1, lam2)]
    raw = cq.Solid.makeLoft(wires, ruled=True)
    return raw.intersect(bevel_envelope(g, a_out=a_out, a_in=a_in, tip_relief=tip_relief))


def bevel_teeth(g: BevelGeom, phase: float = 0.0, a_out: float | None = None,
                toe_relief: float = 0.0, a_in: float | None = None,
                tip_relief: float = 0.0, heel_relief: float = 0.0,
                crown_at: float | None = None) -> list[cq.Shape]:
    """All ``z`` teeth; a tooth centre sits at azimuth ``phase`` (about +Z)."""
    tooth = bevel_tooth(g, a_out, toe_relief, a_in, tip_relief, heel_relief, crown_at)
    out = []
    for k in range(g.z):
        ang = math.degrees(phase + k * g.pitch_angle)
        out.append(tooth.rotate(V(0, 0, 0), V(0, 0, 1), ang))
    return out


# --------------------------------------------------------------------------
# Involute spur gears (external)
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class SpurGeom:
    z: int
    m: float
    x: float = 0.0            # profile shift coefficient
    alpha: float = 20.0 * math.pi / 180.0
    backlash: float = 0.0     # thinning of THIS gear (circular, at pitch)
    ha: float = 1.0
    hf: float = 1.25
    tip_short: float = 0.0    # tip shortening (mm) for shifted pairs

    @property
    def r_pitch(self) -> float:
        return 0.5 * self.m * self.z

    @property
    def r_base(self) -> float:
        return self.r_pitch * math.cos(self.alpha)

    @property
    def r_tip(self) -> float:
        return self.r_pitch + self.m * (self.ha + self.x) - self.tip_short

    @property
    def r_root(self) -> float:
        return self.r_pitch + self.m * (self.x - self.hf)

    @property
    def s_pitch(self) -> float:
        """Circular tooth thickness on the reference pitch circle."""
        return self.m * (0.5 * math.pi + 2.0 * self.x * math.tan(self.alpha)) \
            - self.backlash

    def half_angle(self, r):
        """Angular half thickness of the tooth at radius r (>= base)."""
        r = np.asarray(r, dtype=float)
        ar = np.arccos(np.clip(self.r_base / r, -1.0, 1.0))
        inv = lambda a: np.tan(a) - a
        return self.s_pitch / (2 * self.r_pitch) + inv(self.alpha) - inv(ar)


def working_center_distance(g1: SpurGeom, g2: SpurGeom) -> tuple[float, float]:
    """Zero-backlash centre distance and working pressure angle of a pair
    (ignoring the per-gear ``backlash`` thinning)."""
    inv = lambda a: math.tan(a) - a
    inv_w = inv(g1.alpha) + 2 * math.tan(g1.alpha) * (g1.x + g2.x) / (g1.z + g2.z)
    a = g1.alpha                         # Newton solve inv(aw) = inv_w
    for _ in range(50):
        a -= (inv(a) - inv_w) / (math.tan(a) ** 2)
    cd = 0.5 * g1.m * (g1.z + g2.z) * math.cos(g1.alpha) / math.cos(a)
    return cd, a


def spur_outline(g: SpurGeom, n: int = 9) -> cq.Wire:
    """Closed 2D outline (XY plane) of an external involute gear.  A tooth
    is centred on +X.  Flanks are splines through exact involute points."""
    r0 = max(g.r_base, g.r_root)
    rs = np.linspace(r0, g.r_tip, n)
    ha = g.half_angle(rs)
    pitch = 2 * math.pi / g.z
    edges = []
    for k in range(g.z):
        c = k * pitch

        def P(r, a):
            return V(r * math.cos(c + a), r * math.sin(c + a), 0)

        lo = [P(r, -h) for r, h in zip(rs, ha)]          # lower flank
        up = [P(r, h) for r, h in zip(rs[::-1], ha[::-1])]
        root_a = float(ha[0])
        pts_lo = ([P(g.r_root, -root_a)] if r0 > g.r_root + 1e-9 else [])
        if pts_lo:
            edges.append(cq.Edge.makeLine(pts_lo[0], lo[0]))
        edges.append(cq.Edge.makeSpline(lo))
        edges.append(cq.Edge.makeThreePointArc(lo[-1], P(g.r_tip, 0.0), up[0]))
        edges.append(cq.Edge.makeSpline(up))
        end = up[-1]
        if r0 > g.r_root + 1e-9:
            e2 = P(g.r_root, root_a)
            edges.append(cq.Edge.makeLine(end, e2))
            end = e2
        nxt_a = pitch - root_a                              # next tooth root
        mid = P(g.r_root, 0.5 * pitch)
        edges.append(cq.Edge.makeThreePointArc(end, mid, P(g.r_root, nxt_a)))
    return cq.Wire.assembleEdges(edges)


def spur_gear(g: SpurGeom, width: float, n: int = 9) -> cq.Solid:
    """Extruded external spur gear, bottom face on z = 0."""
    face = cq.Face.makeFromWires(spur_outline(g, n))
    return cq.Solid.extrudeLinear(face, V(0, 0, width))
