"""Does the rotor stay seated while it is cranked?  (quasi-static check)

The rotor is a rigid body resting on unilateral contacts: the two flanks of
its V rim in each V roller, the bearer lip on the pinion's bearer cone, and
-- only as a stop -- the flanks of the tower notch.  It is driven by the
bevel tooth force at the mesh and pulled by gravity.  For a steadily turning
rotor every contact force must be >= 0 and the six equilibrium equations
must hold, with the drag of each contact opposing the rim's motion:

  * V roller: rolling, so the drag is the roller's pin and thrust friction
    brought out to the rim:  mu * (r_bore + 0.661 r_thrust) / rho_contact,
    plus the differential slip across the flank contact band;
  * bearer: pure rolling of pitch cones, no drag;
  * notch: sliding, drag mu.

The question "is there a set of non-negative contact forces?" is a linear
programme (scipy ``linprog``).  If not, the rotor cannot turn in that
direction without leaving its seat: it lifts, tips or climbs.  The critical
friction coefficient is the largest mu for which a solution exists.

This is a model, not a test: the threshold depends on the real friction,
which is measured on the rig (G5)."""
from __future__ import annotations

import math

import numpy as np
from scipy.optimize import linprog

from . import assembly as A
from . import frames as F
from . import gears as G
from . import printplan as PP
from . import stand as S
from . import tolerance as TL
from .config import CFG, Config

TOOTH_FRICTION = 0.30          # sliding friction on the tooth flanks (worst sense, +/-)
COM_SHIFT = 2.5                # mm: centre-of-mass uncertainty along the rotor axis
TARGET_MU = 0.50               # required margin: seated up to this friction


def rotor_mass(cfg: Config = CFG, groups=("rotor",), parts=None) -> tuple[float, np.ndarray]:
    """Mass (g) and centre of mass (rotor frame) of the rotating parts."""
    RWi = np.linalg.inv(F.rotor_to_world(cfg))
    m_tot, c_tot = 0.0, np.zeros(3)
    for p in A.build(0.0, cfg):
        if p.group not in groups or (parts is not None and p.part not in parts):
            continue
        sh = A.part_shape(p.part, cfg)
        m = PP.mass_g(p.part, float(sh.Volume()), cfg)
        m_tot += m
        c_tot += m * F.apply(RWi @ p.pose, np.array(sh.Center().toTuple()))
    return m_tot, c_tot / m_tot


def roller_drag(cfg: Config = CFG) -> float:
    """Rolling drag of a V roller per unit normal force and unit friction
    coefficient, at the rim (conservative: thrust taken as if one flank
    carried all the axial load)."""
    ro, t, f = cfg.roller, cfg.track, cfg.fits
    rc = S.roller_radius_rt(cfg)
    rho_out = ro.r_wheel
    rho_in = rc - (t.r_out + t.rim_h - 0.2)                 # the flattened rim tip
    rho_c = 0.5 * (rho_out + rho_in)
    r_bore = 0.5 * ro.pin_d + f.rotating
    r_thrust = 0.5 * (ro.boss_r + 0.5 * ro.pin_d + 0.2)
    hw, h = 0.5 * t.rim_w, t.rim_h
    nz = h / math.hypot(h, hw)
    slip = 0.25 * (rho_out - rho_in) / rho_c                # mean |slip| across the band
    return (r_bore + nz * r_thrust) / rho_c + slip


def _flank_normals(cfg: Config):
    t = cfg.track
    hw, h = 0.5 * t.rim_w, t.rim_h
    nn = math.hypot(h, hw)
    return np.array([-hw, h]) / nn, np.array([-hw, -h]) / nn       # rear, front (dr, dz) on the rim


def contacts(cfg: Config = CFG, notch: bool = False) -> list[dict]:
    """Contact points (rotor frame), unit normals (force on the rotor) and
    drag factors."""
    t = cfg.track
    nr, nf = _flank_normals(cfg)
    hw = 0.5 * t.rim_w
    r_mid = t.r_out + 0.5 * (t.rim_h + cfg.roller.flange_clear)
    drag = roller_drag(cfg)
    out = []
    for k in range(len(cfg.roller.angles_deg)):
        th = S.roller_polar(k, cfg)
        er = F.e_r(th)
        for nn, dz in ((nr, -0.5 * hw), (nf, 0.5 * hw)):
            out.append(dict(p=r_mid * er + (cfg.rim_z + dz) * F.E_Z, n=nn[0] * er + nn[1] * F.E_Z,
                            th=th, drag=drag, kind=f"roller{k + 1}"))
    pts, nb = TL.bearer_line_rt(cfg)
    for p in pts:
        out.append(dict(p=p, n=nb, th=0.0, drag=0.0, kind="bearer"))
    if notch:
        for dth in np.radians([-5.0, 0.0, 4.0]):
            er = F.e_r(dth)
            for nn, dz in ((nr, -0.5 * hw), (nf, 0.5 * hw)):
                out.append(dict(p=(t.r_out + 0.5 * t.rim_h) * er + (cfg.rim_z + dz) * F.E_Z,
                                n=nn[0] * er + nn[1] * F.E_Z, th=float(dth), drag=1.0, kind="notch"))
    return out


def gear_dir(sense: int, tooth_mu: float, cfg: Config = CFG) -> np.ndarray:
    """Unit tooth force on the ring at the mesh (rotor frame).  sense +1:
    the rotor is driven counter-clockwise about +z (crank turned -phi)."""
    g = G.ring_geom(cfg)
    sep = np.array([-math.cos(g.gamma), 0.0, math.sin(g.gamma)])
    d = math.cos(g.alpha) * np.array([0.0, float(sense), 0.0]) + math.sin(g.alpha) * sep
    d = d + tooth_mu * sep
    return d / np.linalg.norm(d)


def mesh_point(cfg: Config = CFG) -> np.ndarray:
    g = G.ring_geom(cfg)
    a = 0.5 * (g.a_outer + g.a_inner)
    return np.array([a * math.sin(g.gamma), 0.0, cfg.apex_z + a * math.cos(g.gamma)])


def solve(cons: list, weight_N: float, com: np.ndarray, mu: float, sense: int,
          tooth_mu: float = 0.0, cfg: Config = CFG) -> dict | None:
    """LP feasibility of steady turning; returns the forces or None."""
    RWi = np.linalg.inv(F.rotor_to_world(cfg))
    Gv = weight_N * (RWi[:3, :3] @ np.array([0.0, 0.0, -1.0]))
    cols = []
    for c in cons:
        f = c["n"] - mu * c["drag"] * sense * F.e_t(c["th"])
        cols.append(np.r_[f, np.cross(c["p"], f)])
    d, pm = gear_dir(sense, tooth_mu, cfg), mesh_point(cfg)
    cols.append(np.r_[d, np.cross(pm, d)])
    Aeq = np.array(cols).T
    beq = -np.r_[Gv, np.cross(com, Gv)]
    n = Aeq.shape[1]
    res = linprog(c=np.r_[np.zeros(n - 1), 1.0], A_eq=Aeq, b_eq=beq, bounds=[(0, None)] * n,
                  method="highs")
    if not res.success:
        return None
    return dict(gear_N=float(res.x[-1]), forces={c["kind"]: 0.0 for c in cons} | {
        k: float(sum(x for x, c in zip(res.x[:-1], cons) if c["kind"] == k))
        for k in {c["kind"] for c in cons}})


def critical_mu(cons: list, weight_N: float, com: np.ndarray, sense: int, tooth_mu: float = 0.0,
                cfg: Config = CFG, hi: float = 2.0, step: float = 0.02) -> float:
    """Largest mu (<= hi) for which steady seated turning exists.  The scan
    starts at mu = step: below that an unbalanced rotor overruns the crank,
    which is not a seating failure."""
    mus = np.arange(step, hi + 1e-9, step)
    ok = [solve(cons, weight_N, com, float(m), sense, tooth_mu, cfg) is not None for m in mus]
    if not any(ok):
        return 0.0
    k = max(i for i, v in enumerate(ok) if v)
    if k == len(mus) - 1:
        return hi
    lo, up = float(mus[k]), float(mus[k + 1])
    for _ in range(12):
        mid = 0.5 * (lo + up)
        if solve(cons, weight_N, com, mid, sense, tooth_mu, cfg) is None:
            up = mid
        else:
            lo = mid
    return lo


def _rot_com(com: np.ndarray, psi: float) -> np.ndarray:
    c, s = math.cos(psi), math.sin(psi)
    return np.array([c * com[0] - s * com[1], s * com[0] + c * com[1], com[2]])


def seating(cfg: Config = CFG, psis=range(0, 360, 45), quick: bool = False) -> dict:
    """Critical friction for both crank directions, worst over the rotor
    angle (the centre of mass turns with the rotor), the centre-of-mass
    uncertainty and the tooth friction sense.  Reported for the service
    contacts (rollers + bearer) and with the notch as a stop."""
    m, com = rotor_mass(cfg)
    w = m * 9.81e-3
    if quick:
        psis = range(0, 360, 90)
    variants = [(dz, tm) for dz in (-COM_SHIFT, 0.0, COM_SHIFT)
                for tm in (0.0, TOOTH_FRICTION, -TOOTH_FRICTION)]
    out = {}
    for label, cons in (("service", contacts(cfg)), ("with_notch_stop", contacts(cfg, notch=True))):
        rows = []
        for dz, tm in variants:
            c0 = com + np.array([0.0, 0.0, dz])
            for sense in (+1, -1):
                mu = min(critical_mu(cons, w, _rot_com(c0, math.radians(p)), sense, tm, cfg)
                         for p in psis)
                rows.append(dict(com_dz_mm=dz, tooth_mu=tm, sense=sense, critical_mu=mu))
        worst = min(rows, key=lambda r: r["critical_mu"])
        nominal = [r for r in rows if r["com_dz_mm"] == 0.0 and r["tooth_mu"] == 0.0]
        out[label] = dict(rows=rows, worst=worst,
                          nominal_ccw=next(r["critical_mu"] for r in nominal if r["sense"] > 0),
                          nominal_cw=next(r["critical_mu"] for r in nominal if r["sense"] < 0))
    # operating forces at a typical friction, nominal case
    cons = contacts(cfg)
    r_op = {s_: solve(cons, w, com, 0.3, s_, 0.0, cfg) for s_ in (+1, -1)}
    return dict(rotor_mass_g=m, com_rt=com.tolist(), roller_drag_factor=roller_drag(cfg),
                target_mu=TARGET_MU, com_shift_mm=COM_SHIFT, tooth_friction=TOOTH_FRICTION,
                cases=out, seated_to_target=out["service"]["worst"]["critical_mu"] >= TARGET_MU,
                forces_at_mu_0_3={("ccw" if s_ > 0 else "cw"): r_op[s_] for s_ in r_op},
                method="LP feasibility of quasi-static equilibrium with unilateral contacts "
                       "and Coulomb/rolling drag (scipy linprog)")
