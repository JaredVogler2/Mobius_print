"""Numerical reports: envelope, mass/centre of mass, stability, torque
estimate, orientation fidelity measured on the CAD, minimum features."""
from __future__ import annotations

import math

import numpy as np

from . import assembly as A
from . import frames as F
from . import gears as G
from . import kinematics as K
from . import printplan as PP
from . import stand as S
from . import track as T
from .config import CFG, Config

_VERTS: dict = {}


def part_vertices(name: str, cfg: Config = CFG, tol: float = 0.05) -> np.ndarray:
    key = (name, id(cfg))
    if key not in _VERTS:
        v, _ = A.part_shape(name, cfg).tessellate(tol, 0.15)
        _VERTS[key] = np.array([p.toTuple() for p in v], dtype=float)
    return _VERTS[key]


def envelope(cfg: Config = CFG, step_deg: float = 6.0) -> dict:
    """World bounding box of every part over one crank turn of the handle
    and a full rotor turn (static parts once)."""
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    period = K.repeat_period(cfg)
    for phi in np.arange(0.0, period, math.radians(step_deg)):
        for p in A.build(float(phi), cfg):
            if not p.moving and phi > 0:
                continue
            w = F.apply(p.pose, part_vertices(p.part, cfg))
            lo, hi = np.minimum(lo, w.min(axis=0)), np.maximum(hi, w.max(axis=0))
    size = hi - lo
    return dict(min=lo.tolist(), max=hi.tolist(), size=size.tolist(),
                within_target=bool(size.max() <= cfg.envelope_target),
                within_limit=bool(size.max() <= cfg.envelope_limit),
                target=cfg.envelope_target, limit=cfg.envelope_limit)


def mass_properties(cfg: Config = CFG) -> dict:
    """Mass estimate per part (solid volume x density x print solidity) and
    assembly centre of mass at phi = 0."""
    rows, m_tot, c_tot = [], 0.0, np.zeros(3)
    groups: dict = {}
    for p in A.build(0.0, cfg):
        shape = A.part_shape(p.part, cfg)
        m = PP.mass_g(p.part, float(shape.Volume()), cfg)
        c = F.apply(p.pose, np.array(shape.Center().toTuple()))
        rows.append(dict(pid=p.pid, part=p.part, mass_g=m, com=c.tolist()))
        m_tot += m
        c_tot += m * c
        groups[p.group] = groups.get(p.group, 0.0) + m
    return dict(total_g=m_tot, com=(c_tot / m_tot).tolist(), by_group_g=groups, parts=rows,
                method="solid volume x density x per-part solidity (estimate, not sliced)")


def stability(cfg: Config = CFG) -> dict:
    """Static tipping margins on the round plinth.  Reports the horizontal
    push at the top of the band and the downward crank-handle force needed
    to start tipping (rigid body, no slip, feet at the plinth rim)."""
    mp = mass_properties(cfg)
    env = envelope(cfg, step_deg=30.0)
    w = mp["total_g"] * 9.81e-3                                  # N
    com = np.array(mp["com"])
    lay = cfg.layout
    centre = np.array([0.0, lay.plinth_y])
    r = 0.5 * lay.plinth_d - 2.0
    d = com[:2] - centre
    h_top = env["max"][2]
    worst = None
    for a in np.radians(np.arange(0, 360, 5)):
        u = np.array([math.cos(a), math.sin(a)])
        lever = r - float(d @ u)                 # CoM to tipping edge along u
        f = w * lever / h_top
        if worst is None or f < worst[0]:
            worst = (f, math.degrees(a), lever)
    # downward force on the crank knob (outside the plinth?) tips about the rim
    ck = F.crank_axis_world(cfg)
    from . import drive as D
    x_knob = D.stations(cfg)["knob1"]
    knob = np.array([x_knob, ck[1]])
    dist_out = float(np.linalg.norm(knob - centre)) - r
    f_knob = None
    if dist_out > 0:
        u = (knob - centre) / np.linalg.norm(knob - centre)
        f_knob = w * (r - float(d @ u)) / dist_out
    return dict(weight_N=w, com=com.tolist(), com_offset_from_plinth_centre_mm=d.tolist(),
                com_inside_footprint=bool(np.linalg.norm(d) < r),
                min_edge_margin_mm=float(r - np.linalg.norm(d)),
                tip_push_at_top_N=worst[0], tip_push_direction_deg=worst[1],
                knob_overhang_mm=dist_out, tip_force_down_on_knob_N=f_knob)


def torque_estimate(cfg: Config = CFG, mu=(0.2, 0.3, 0.45)) -> dict:
    """Hand torque ESTIMATE (not measured), from the seating model
    (``statics``): the tooth force that turns the rotor on its two V
    rollers and the bearer (worst of both directions), a mesh efficiency of
    0.9, and the two plain crank bearings (spigot, journal) carrying the
    tooth and bearer forces."""
    from . import statics as ST
    m, com = ST.rotor_mass(cfg)
    w = m * 9.81e-3
    cons = ST.contacts(cfg)
    g, c = cfg.gear, cfg.crank
    gp = G.pinion_geom(cfg)
    r_mean = 0.5 * (gp.a_inner + gp.a_outer) * math.sin(gp.gamma)
    r_bear = 0.5 * (c.spigot_r + 0.5 * c.journal_d)
    out = []
    for m_ in mu:
        worst = None
        for sense in (+1, -1):
            r = ST.solve(cons, w, com, m_, sense, 0.0, cfg)
            if r is None:
                continue
            fg, fb = r["gear_N"], r["forces"].get("bearer", 0.0)
            tc = fg * math.cos(g.pressure) * r_mean / 0.9 + m_ * (fg + fb) * r_bear
            worst = tc if worst is None else max(worst, tc)
        out.append(dict(mu=m_, crank_torque_Nmm=worst,
                        handle_force_N=None if worst is None else worst / c.crank_r))
    return dict(rotor_weight_N=w, roller_drag_factor=ST.roller_drag(cfg), cases=out,
                note="estimate from assumed friction coefficients; measure on the rig")


def tooth_strength(cfg: Config = CFG, sigma_allow: float = 20.0) -> dict:
    """Lewis-type ESTIMATE of the tooth load that reaches an assumed
    allowable bending stress (spool dependent; not a rating)."""
    g = cfg.gear
    m_mean = g.m_outer * (g.r_ring - 0.5 * g.face) / g.r_ring
    y_pinion, y_ring = 0.30, 0.45                      # form factors (virtual teeth 16 / ~400)
    f_p = sigma_allow * g.face_eff * m_mean * y_pinion  # the ring's trimmed teeth set the face
    return dict(m_mean=m_mean, face_mm=g.face_eff, tooth_force_limit_N=f_p,
                crank_torque_limit_Nmm=f_p * (g.r_pinion - 0.5 * g.face * math.sin(g.gamma_pinion)),
                assumed_allowable_MPa=sigma_allow,
                note="the 16T pinion is the designated replaceable weak link")


def orientation_fidelity(cfg: Config = CFG, fracs=(0.15, 0.5, 0.85)) -> dict:
    """Band orientation measured on the CAD solids against the reference
    field alpha = theta/2 + alpha0 (modulo pi: the section is symmetric).

    Every slat is cut by exact radial planes (OpenCascade section) at the
    given fractions of its width; the long side of the minimum-area
    rectangle around the section outline is the measured orientation.  Flat slats are exact at mid width and deviate by
    up to half a slat step (pi / (2 n_slats)) towards their edges."""
    import cadquery as cq
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
    from OCP.gp import gp_Dir, gp_Pln, gp_Pnt
    from . import band as B
    b = cfg.band
    errs, rows = [], []
    for k in range(b.n_seg):
        shape = A.part_shape(A.band_name(k), cfg)
        for j, (ta, tb) in enumerate(B.slat_angles(k, cfg)):
            for fr in fracs:
                th = ta + fr * (tb - ta)
                if j == 0 and b.r * (th - ta) < cfg.strut.plate_t + 0.4:
                    continue                                  # inside the web plate
                er, et = F.e_r(th), F.e_t(th)
                c = b.r * er
                sec = BRepAlgoAPI_Section(shape.wrapped, gp_Pln(gp_Pnt(*c), gp_Dir(*et)))
                sec.Build()
                pts = []
                for e in cq.Shape.cast(sec.Shape()).Edges():
                    for t in np.linspace(0.0, 1.0, 25):
                        q = np.array(e.positionAt(float(t)).toTuple()) - c
                        pts.append((q @ er, q[2]))
                pts = np.array(pts)
                u_t, n_t = F.band_u(th, 0.0, cfg), F.band_n(th, 0.0, cfg)
                u2, n2 = np.array([u_t @ er, u_t[2]]), np.array([n_t @ er, n_t[2]])
                keep = (np.abs(pts @ n2) < 0.5 * b.t + 1.2) & (np.abs(pts @ u2) < b.half_w + 0.5)
                pts = pts[keep]
                if len(pts) < 40:
                    continue
                # orientation = long side of the minimum-area rectangle around
                # the convex hull of the outline.  The hull ignores the recessed
                # seam bridges, which lie inside the slat outline.
                from scipy.spatial import ConvexHull
                hp = pts[ConvexHull(pts).vertices]
                best = None
                for i in range(len(hp)):
                    d = hp[(i + 1) % len(hp)] - hp[i]
                    ln = float(np.hypot(*d))
                    if ln < 1e-6:
                        continue
                    ux = d / ln
                    uy = np.array([-ux[1], ux[0]])
                    px, py = hp @ ux, hp @ uy
                    w_, h_ = np.ptp(px), np.ptp(py)
                    if best is None or w_ * h_ < best[0]:
                        long_dir = ux if w_ >= h_ else uy
                        best = (w_ * h_, math.atan2(long_dir[1], long_dir[0]))
                ang = best[1]
                e_ = (ang - F.alpha(th, 0.0, cfg) + 0.5 * math.pi) % math.pi - 0.5 * math.pi
                errs.append(e_)
                rows.append(dict(segment=k + 1, slat=j + 1, frac=fr,
                                 theta_deg=math.degrees(th), error_deg=math.degrees(e_)))
    errs = np.degrees(np.array(errs))
    return dict(samples=len(errs), max_abs_error_deg=float(np.abs(errs).max()),
                rms_error_deg=float(np.sqrt((errs ** 2).mean())),
                facet_limit_deg=90.0 / b.n_slats,
                backlash_error_deg=K.backlash(cfg)["orientation_error_deg"],
                rows=rows, method="long side of the minimum-area rectangle around exact radial-plane "
                                  "sections of the solids, "
                                  f"{len(fracs)} per slat")


def min_features(cfg: Config = CFG) -> dict:
    """Analytic minimum feature sizes (automated wall-thickness analysis of
    arbitrary solids is not attempted; see docs/VALIDATION.md)."""
    b, st, t, c, g = cfg.band, cfg.strut, cfg.track, cfg.crank, cfg.gear
    ro = cfg.roller
    gr, gp = G.ring_geom(cfg), G.pinion_geom(cfg)
    return dict(
        ring_top_land_mm=G.top_land(gr), pinion_top_land_mm=G.top_land(gp),
        tooth_inner_module_mm=g.m_outer * (g.r_ring - g.face) / g.r_ring,
        band_thickness_mm=b.t, groove_floor_thickness_mm=b.t - 2 * b.groove_d,
        web_plate_mm=st.plate_t,
        tenon_wall_beside_key_mm=0.5 * (st.tenon_w - st.key_h) - cfg.fits.snug,
        ring_wall_inside_slot_mm=(st.tenon_r - 0.5 * st.tenon_w - cfg.fits.snug) - t.r_in,
        roller_flange_at_groove_mouth_mm=0.5 * ro.width - (
            0.5 * t.rim_w - (ro.flange_clear) * t.rim_w / (2 * t.rim_h)),
        fork_cheek_mm=ro.cheek_t, catcher_and_notch_wall_mm=t.shoe_wall,
        sleeve_wall_at_hex_corner_mm=0.5 * c.journal_d
        - (0.5 * c.shaft_af + cfg.fits.snug) / math.cos(math.pi / 6),
        spigot_wall_at_hex_corner_mm=c.spigot_r
        - (0.5 * c.shaft_af + cfg.fits.snug) / math.cos(math.pi / 6),
        hood_key_bearing_band_mm=S.KEY_BAND,
        ring_lip_contact_print_z_mm=list(T.lip_contact_print_z(cfg)),
        nozzle_mm=cfg.prn.nozzle)
