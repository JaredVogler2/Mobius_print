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
    """(rho, z) triangle of the V rim, optionally grown (grooves, keep-outs)."""
    t = cfg.track
    hw, h = 0.5 * t.rim_w + 1.4 * grow, t.rim_h + 1.4 * grow
    wf = RIM_TIP_FLAT * hw / h                   # the sharp tip is flattened (it prints blunt)
    return [(t.r_out - 0.01, cfg.rim_z - hw), (t.r_out + h - RIM_TIP_FLAT, cfg.rim_z - wf),
            (t.r_out + h - RIM_TIP_FLAT, cfg.rim_z + wf), (t.r_out - 0.01, cfg.rim_z + hw)]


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


LIP_ROOT = 0.8            # radial width of the lip's root on the ring's back face (two perimeters)


def lip_profile(cfg: Config = CFG):
    """(rho, z) outline of the bearer lip behind the heel of the teeth: its
    face towards the pinion lies on the ring pitch cone (cone distance
    ``bearer.ring_a0 .. ring_a1``); inside that it is relieved at 45 deg up
    to its inner face (``LIP_ROOT`` of it sits on the ring's back face), so
    the pinion's tooth heels never reach it when the crank floats out and
    tilts; the outer side leans out at 45 deg so the ring still prints face
    down without support."""
    br, t = cfg.bearer, cfg.track
    g = G.ring_geom(cfg)
    zl = cfg.ring_land_z
    ra, rb = br.ring_a0 * math.sin(g.gamma), br.ring_a1 * math.sin(g.gamma)
    za, zb = cfg.apex_z + br.ring_a0 * math.cos(g.gamma), cfg.apex_z + br.ring_a1 * math.cos(g.gamma)
    ri = t.r_out - LIP_ROOT                      # inner face of the lip
    ov = 0.4                                     # overlap into the ring body (clean fuse)
    return [(ri, zl + ov), (ri, za + (ra - ri)), (ra, za), (rb, zb), (rb, zl - (rb - t.r_out)),
            (t.r_out, zl), (t.r_out - 0.01, zl + ov)]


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
    teeth = [t.translate(V(0, 0, cfg.apex_z)) for t in G.bevel_teeth(G.ring_geom(cfg), 0.0)]
    solid = body.fuse(*teeth, glue=False).clean()
    cuts = []
    for k in range(cfg.band.n_seg):
        m = slot_frame(k, cfg)
        slot = (cq.Workplane("XY").box(st.tenon_w + 2 * f.snug, st.plate_t + 2 * f.snug, 40.0)
                .val().moved(F.to_location(m)))
        cuts.append(slot)
        cuts.append(_chamfer_frustum(st.tenon_w + 2 * f.snug, st.plate_t + 2 * f.snug,
                                     f.elephant_foot).moved(F.to_location(m)))
        lab = seven_seg(f"{k + 1:02d}", h=3.6, depth=0.5).val()
        ml = m @ F.trans([-0.5 * st.tenon_w - 0.3, 3.4, 0.0]) @ F.rot([0, 0, 1], math.pi / 2) \
            @ F.rot([0, 0, 1], math.pi)
        cuts.append(lab.moved(F.to_location(ml)))
    return solid.cut(*cuts).clean()
