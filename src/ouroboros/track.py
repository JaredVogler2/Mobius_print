"""Hidden rear track ring: bevel ring gear, V rim, bearer lip and tenon
slots (rotor frame).  The band segments plug into it; two V rollers and the
pinion's bearer cone carry it."""
from __future__ import annotations

import math
from functools import lru_cache

import cadquery as cq

from . import band as B
from . import frames as F
from . import gears as G
from .config import CFG, Config
from .labels import seven_seg

V = cq.Vector


RIM_TIP_FLAT = 0.2      # mm taken off the V tip: clears the roller groove bottom


def rim_profile(cfg: Config = CFG, grow: float = 0.0):
    """(rho, z) outline of the V rim (base, rear flank, flattened tip, front
    flank), or with ``grow`` the cavity that stands ``grow`` off every face
    (``rim_offset_profile``)."""
    if grow > 0.0:
        return rim_offset_profile(cfg, grow, grow, grow)
    t = cfg.track
    hw, h = 0.5 * t.rim_w, t.rim_h
    wf = RIM_TIP_FLAT * hw / h                   # the sharp tip is flattened (it prints blunt)
    return [(t.r_out - 0.01, cfg.rim_z - hw), (t.r_out + h - RIM_TIP_FLAT, cfg.rim_z - wf),
            (t.r_out + h - RIM_TIP_FLAT, cfg.rim_z + wf), (t.r_out - 0.01, cfg.rim_z + hw)]


def rim_offset_profile(cfg: Config = CFG, rear: float = 0.0, front: float = 0.0,
                       tip: float | None = None, rho_lo: float | None = None):
    """(rho, z) cavity round the V rim whose rear flank (towards the apex),
    front flank and flattened tip stand ``rear``, ``front`` and ``tip`` mm
    off the rim, measured normal to each face (offset lines, sharp
    corners), reaching in to ``rho_lo``: the groove of a notch or catcher."""
    t = cfg.track
    hw, h = 0.5 * t.rim_w, t.rim_h
    nn = math.hypot(hw, h)
    tip = max(rear, front) if tip is None else tip
    rho_lo = t.r_out - 1.0 if rho_lo is None else rho_lo
    r_tip = t.r_out + h - RIM_TIP_FLAT + tip

    def z_rear(rho):                              # rear flank line, offset by ``rear``
        return cfg.rim_z - hw + (hw * (rho - t.r_out) - rear * nn) / h

    def z_front(rho):
        return cfg.rim_z + hw - (hw * (rho - t.r_out) - front * nn) / h
    return [(rho_lo, z_rear(rho_lo)), (r_tip, z_rear(r_tip)), (r_tip, z_front(r_tip)),
            (rho_lo, z_front(rho_lo))]


def ring_profile(cfg: Config = CFG):
    """(rho, z) outline of the ring body (rotor frame), teeth excluded."""
    t = cfg.track
    g = G.ring_geom(cfg)
    zl, zf = cfg.ring_land_z, cfg.ring_front_z
    tg = math.tan(g.gamma_f)
    rho_i = g.a_inner * math.sin(g.gamma_f) - 0.8          # inner end of root cone
    rho_o = (zl - cfg.apex_z) * tg                         # root cone meets the land
    rim = rim_profile(cfg)
    return [(t.r_in, zl), (rho_i, zl), (rho_i, cfg.apex_z + rho_i / tg), (rho_o, zl),
            (t.r_out, zl), rim[0], rim[1], rim[2], rim[3],
            (t.r_out, zf - 0.6), (t.r_out - 0.6, zf), (t.r_in + 0.6, zf), (t.r_in, zf - 0.6)]


def slot_frame(k: int, cfg: Config = CFG):
    """Frame of tenon k on the ring: X radial, Y = +theta tangent, origin on
    the tenon centre line at the ring front face."""
    th0, _ = B.seg_bounds(k, cfg)
    o = (cfg.strut.tenon_r * F.e_r(th0)
         + (0.5 * cfg.band.joint_gap + 0.5 * cfg.strut.plate_t) * F.e_t(th0)
         + cfg.ring_front_z * F.E_Z)
    return F.frame(o, F.e_r(th0), F.e_t(th0))


def _chamfer_frustum(w: float, h: float, c: float) -> cq.Shape:
    """Rectangular frustum: w x h opening at z = 0 grown by c, shrinking to
    w x h at z = -c (a 45 deg elephant-foot chamfer on a bed face)."""
    def rect(dw, z):
        a, b = 0.5 * w + dw, 0.5 * h + dw
        pts = [V(-a, -b, z), V(a, -b, z), V(a, b, z), V(-a, b, z)]
        return cq.Wire.makePolygon(pts + [pts[0]])
    return cq.Solid.makeLoft([rect(c + 0.01, 0.01), rect(0.0, -c)], ruled=True)


SLOT_T_EXTRA = 0.15       # extra tangential clearance of a tenon slot: the segment's V-seat, not
                          # the slot, locates it along the ring (no double fit)
LIP_ROOT = 0.8            # radial width of the lip's root on the ring's back face (two perimeters)
LIP_RELIEF = 1.45         # slope of the lip's inner relief (axial per radial; v0.4.2: was 1.8, the lip
                          # now starts 0.2 mm further out along the cone): it recedes from
                          # the pinion's tooth heels faster than 45 deg, and still only narrows
                          # upwards in print (no overhang)


def lip_profile(cfg: Config = CFG):
    """(rho, z) outline of the bearer lip behind the heel of the teeth: its
    face towards the pinion lies on the ring pitch cone (cone distance
    ``bearer.ring_a0 .. ring_a1``); inside that it is relieved (slope
    ``LIP_RELIEF``) down to its inner face (``LIP_ROOT`` of it sits on the
    ring's back face), so the pinion's tooth heels never reach it when the
    crank floats out and tilts; the outer side leans out at 45 deg so the
    ring still prints face down without support."""
    br, t = cfg.bearer, cfg.track
    g = G.ring_geom(cfg)
    zl = cfg.ring_land_z
    ra, rb = br.ring_a0 * math.sin(g.gamma), br.ring_a1 * math.sin(g.gamma)
    za, zb = cfg.apex_z + br.ring_a0 * math.cos(g.gamma), cfg.apex_z + br.ring_a1 * math.cos(g.gamma)
    ri = t.r_out - LIP_ROOT                      # inner face of the lip
    ov = 0.4                                     # overlap into the ring body (clean fuse)
    if za + LIP_RELIEF * (ra - ri) > zl - 0.02:
        raise ValueError("lip relief reaches the ring's land: lower LIP_RELIEF or ring_a0")
    return [(ri, zl + ov), (ri, za + LIP_RELIEF * (ra - ri)), (ra, za), (rb, zb), (rb, zl - (rb - t.r_out)),
            (t.r_out, zl), (t.r_out - 0.01, zl + ov)]


def lip_contact_print_z(cfg: Config = CFG) -> tuple[float, float]:
    """Height above the bed of the lip's contact face (cone distance
    ``bearer.ring_a0 .. ring_a1``) when the ring prints face down: the face
    lies on the 11 deg pitch cone, so it spans about one layer.  Print that
    band with fine variable layers (PRINT_GUIDE): the bearer rests on the
    terrace edge, so the layer height quantises the mesh depth."""
    br = cfg.bearer
    g = G.ring_geom(cfg)
    zs = [cfg.apex_z + a * math.cos(g.gamma) for a in (br.ring_a0, br.ring_a1)]
    return tuple(sorted(cfg.ring_front_z - z for z in zs))


def lip_inner_radius(cfg: Config = CFG) -> float:
    return cfg.track.r_out - LIP_ROOT


def lip_outer_radius(cfg: Config = CFG) -> float:
    return max(r for r, _ in lip_profile(cfg))


@lru_cache(maxsize=None)
def track_ring(cfg: Config = CFG) -> cq.Shape:
    st, f = cfg.strut, cfg.fits
    body = (cq.Workplane("XZ").polyline(ring_profile(cfg)).close()
            .revolve(360, (0, 0, 0), (0, 1, 0)).val())
    lip = (cq.Workplane("XZ").polyline(lip_profile(cfg)).close()
           .revolve(360, (0, 0, 0), (0, 1, 0)).val())
    body = body.fuse(lip).clean()
    teeth = [t.translate(V(0, 0, cfg.apex_z)) for t in G.ring_teeth(cfg)]
    solid = body.fuse(*teeth, glue=False).clean()
    cuts = []
    ct = f.snug + SLOT_T_EXTRA                       # the V-seat locates along the ring
    for k in range(cfg.band.n_seg):
        m = slot_frame(k, cfg)
        slot = (cq.Workplane("XY").box(st.tenon_w + 2 * f.snug, st.plate_t + 2 * ct, 40.0)
                .val().moved(F.to_location(m)))
        cuts.append(slot)
        cuts.append(_chamfer_frustum(st.tenon_w + 2 * f.snug, st.plate_t + 2 * ct,
                                     f.elephant_foot).moved(F.to_location(m)))
        cuts.append(B.vseat_groove(cfg).moved(F.to_location(B.joint_frame(k, cfg))))
        lab = seven_seg(f"{k + 1:02d}", h=3.6, depth=0.5).val()
        ml = m @ F.trans([-0.5 * st.tenon_w - 0.3, 3.4, 0.0]) @ F.rot([0, 0, 1], math.pi / 2) \
            @ F.rot([0, 0, 1], math.pi)
        cuts.append(lab.moved(F.to_location(ml)))
    return solid.cut(*cuts).clean()
