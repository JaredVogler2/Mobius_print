"""Hidden rear track ring: bevel ring gear, V rim and tenon slots (rotor
frame).  The band segments plug into it; three fixed shoes carry it."""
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


def rim_profile(cfg: Config = CFG, grow: float = 0.0):
    """(rho, z) triangle of the V rim, optionally grown for the shoes."""
    t = cfg.track
    hw, h = 0.5 * t.rim_w + 1.4 * grow, t.rim_h + 1.4 * grow
    return [(t.r_out - 0.01, cfg.rim_z - hw), (t.r_out + h, cfg.rim_z),
            (t.r_out - 0.01, cfg.rim_z + hw)]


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
            (t.r_out, zl), rim[0], rim[1], rim[2],
            (t.r_out, zf - 0.6), (t.r_out - 0.6, zf), (t.r_in + 0.6, zf), (t.r_in, zf - 0.6)]


def slot_frame(k: int, cfg: Config = CFG):
    """Frame of tenon k on the ring: X radial, Y = +theta tangent, origin on
    the tenon centre line at the ring front face."""
    th0, _ = B.seg_range(k, cfg)
    o = (cfg.strut.tenon_r * F.e_r(th0) + 0.5 * cfg.strut.plate_t * F.e_t(th0)
         + cfg.ring_front_z * F.E_Z)
    return F.frame(o, F.e_r(th0), F.e_t(th0))


@lru_cache(maxsize=None)
def track_ring(cfg: Config = CFG) -> cq.Shape:
    st, f = cfg.strut, cfg.fits
    body = (cq.Workplane("XZ").polyline(ring_profile(cfg)).close()
            .revolve(360, (0, 0, 0), (0, 1, 0)).val())
    teeth = [t.translate(V(0, 0, cfg.apex_z)) for t in G.bevel_teeth(G.ring_geom(cfg), 0.0)]
    solid = body.fuse(*teeth, glue=False).clean()
    cuts = []
    for k in range(cfg.band.n_seg):
        m = slot_frame(k, cfg)
        slot = (cq.Workplane("XY").box(st.tenon_w + 2 * f.snug, st.plate_t + 2 * f.snug, 40.0)
                .val().moved(F.to_location(m)))
        cuts.append(slot)
        lab = seven_seg(f"{k + 1:02d}", h=3.6, depth=0.5).val()
        ml = m @ F.trans([-0.5 * st.tenon_w - 0.3, 3.4, 0.0]) @ F.rot([0, 0, 1], math.pi / 2) \
            @ F.rot([0, 0, 1], math.pi)
        cuts.append(lab.moved(F.to_location(ml)))
    return solid.cut(*cuts).clean()
