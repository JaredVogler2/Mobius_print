"""Does the rotor stay seated while it is cranked?  (quasi-static check)

The rotor is a rigid body resting on unilateral contacts: the two flanks of
its V rim in each V roller, the bearer lip on the pinion's bearer cone, and
-- only as a stop -- the flanks of the tower notch.  It is driven by the
bevel tooth force at the mesh and pulled by gravity.  For a steadily turning
rotor every contact force must be >= 0 and the six equilibrium equations
must hold, with the drag of each contact opposing the rim's motion:

  * V roller: rolling, so the drag is the roller's pin and thrust friction
    brought out to the rim:  mu * (r_bore + n_z r_thrust) / rho_contact,
    plus the differential slip across the flank contact band;
  * bearer: pure rolling of pitch cones, no drag.  Its static friction is
    NOT relied on in the gate (``traction=False``); it is reported as a
    second figure;
  * teeth: one friction coefficient for everything -- the tooth sliding
    friction is +mu, 0 or -mu along the tooth profile (a straight bevel
    tooth slides along its profile, and the sliding reverses at the pitch
    point), and the tooth force acts on the drive flank, or on the coast
    flank when gravity overruns the crank;
  * notch: sliding, drag mu.

The question "is there a set of non-negative contact forces?" is a linear
programme (scipy ``linprog``).  If not, the rotor cannot turn in that
direction without leaving its seat: it lifts, tips or climbs.  The critical
friction coefficient is the largest mu up to which a solution exists for
every friction from 0.02 on.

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

COM_SHIFT = 2.5                # mm: centre-of-mass uncertainty along the rotor axis
TARGET_MU = 0.50               # required margin: seated up to this friction (teeth and rollers alike)
MIN_SEAT_N = 0.05              # every seat (roller flank, bearer) carries this at zero friction
TOOTH_SIGNS = (0.0, 1.0, -1.0) # tooth friction = sign x mu along the tooth profile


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


def gear_dir(sense: int, tooth_mu: float, cfg: Config = CFG, coast: bool = False) -> np.ndarray:
    """Unit tooth force on the ring at the mesh (rotor frame).  sense +1:
    the rotor turns counter-clockwise about +z (crank turned -phi).  On the
    coast flank (``coast``) the pinion holds back a rotor that gravity
    drives ahead of it: the tangential part reverses, the separating part
    does not.  Tooth friction ``tooth_mu`` acts along the tooth profile, in
    the transverse plane square to the normal: +mu adds to the separating
    part and takes mu sin(alpha) off the driving part."""
    g = G.ring_geom(cfg)
    sep = np.array([-math.cos(g.gamma), 0.0, math.sin(g.gamma)])
    s_ = -sense if coast else sense
    tan = np.array([0.0, float(s_), 0.0])
    normal = math.cos(g.alpha) * tan + math.sin(g.alpha) * sep
    profile = -math.sin(g.alpha) * tan + math.cos(g.alpha) * sep
    d = normal + tooth_mu * profile
    return d / np.linalg.norm(d)


def mesh_point(cfg: Config = CFG) -> np.ndarray:
    g = G.ring_geom(cfg)
    a = 0.5 * (g.a_outer + g.a_inner)
    return np.array([a * math.sin(g.gamma), 0.0, cfg.apex_z + a * math.cos(g.gamma)])


def _bearer_dirs(mu: float, traction: bool, cfg: Config):
    """Force directions available at each bearer point: the normal, or the
    normal tilted by +/- mu along the rolling direction and the generatrix
    (a pyramid inside the static friction cone)."""
    pts, nb = TL.bearer_line_rt(cfg)
    if not traction:
        return [(p, nb) for p in pts]
    t_rot = np.array([0.0, 1.0, 0.0])
    t_gen = (pts[1] - pts[0]) / np.linalg.norm(pts[1] - pts[0])
    return [(p, nb + mu * t) for p in pts for t in (t_rot, -t_rot, t_gen, -t_gen)]


def solve(cons: list, weight_N: float, com: np.ndarray, mu: float, sense: int,
          tooth_mu: float = 0.0, cfg: Config = CFG, coast: bool = False,
          traction: bool = False) -> dict | None:
    """LP feasibility of steady turning; returns the forces or None.  The
    bearer entries of ``cons`` are replaced by ``_bearer_dirs``."""
    RWi = np.linalg.inv(F.rotor_to_world(cfg))
    Gv = weight_N * (RWi[:3, :3] @ np.array([0.0, 0.0, -1.0]))
    cols, kinds = [], []
    for c in cons:
        if c["kind"] == "bearer":
            continue
        f = c["n"] - mu * c["drag"] * sense * F.e_t(c["th"])
        cols.append(np.r_[f, np.cross(c["p"], f)])
        kinds.append(c["kind"])
    if any(c["kind"] == "bearer" for c in cons):
        for p, f in _bearer_dirs(mu, traction, cfg):
            cols.append(np.r_[f, np.cross(p, f)])
            kinds.append("bearer")
    d, pm = gear_dir(sense, tooth_mu, cfg, coast), mesh_point(cfg)
    cols.append(np.r_[d, np.cross(pm, d)])
    Aeq = np.array(cols).T
    beq = -np.r_[Gv, np.cross(com, Gv)]
    n = Aeq.shape[1]
    res = linprog(c=np.r_[np.zeros(n - 1), 1.0], A_eq=Aeq, b_eq=beq, bounds=[(0, None)] * n,
                  method="highs")
    if not res.success:
        return None
    forces = {k: 0.0 for k in kinds}
    for x, k in zip(res.x[:-1], kinds):
        forces[k] += float(x)          # normal force (each generator has a unit normal part)
    return dict(gear_N=float(res.x[-1]), flank="coast" if coast else "drive", forces=forces)


def turning(cons: list, weight_N: float, com: np.ndarray, mu: float, sense: int,
            tooth_sign: float = 0.0, cfg: Config = CFG, traction: bool = False) -> dict | None:
    """Steady turning on either tooth flank (drive, or coast when gravity
    overruns the crank), with tooth friction ``tooth_sign`` x mu."""
    for coast in (False, True):
        r = solve(cons, weight_N, com, mu, sense, tooth_sign * mu, cfg, coast, traction)
        if r is not None:
            return r
    return None


def critical_mu(cons: list, weight_N: float, com: np.ndarray, sense: int, tooth_sign: float = 0.0,
                cfg: Config = CFG, hi: float = 1.0, step: float = 0.02,
                traction: bool = False) -> float:
    """Largest mu (<= hi) up to which steady seated turning exists for every
    friction from ``step`` on (one coefficient for rollers and teeth)."""
    mus = np.arange(step, hi + 1e-9, step)
    k = -1
    for i, m_ in enumerate(mus):
        if turning(cons, weight_N, com, float(m_), sense, tooth_sign, cfg, traction) is None:
            break
        k = i
    if k < 0:
        return 0.0
    if k == len(mus) - 1:
        return hi
    lo, up = float(mus[k]), float(mus[k + 1])
    for _ in range(10):
        mid = 0.5 * (lo + up)
        if turning(cons, weight_N, com, mid, sense, tooth_sign, cfg, traction) is None:
            up = mid
        else:
            lo = mid
    return lo


def min_seat_force(cons: list, weight_N: float, com: np.ndarray, cfg: Config = CFG) -> float:
    """Largest possible load on the lightest-loaded seat (each roller flank
    and the bearer as a whole) at zero friction: how firmly the rim sits in
    both flanks of both rollers and on the bearer before any friction acts."""
    RWi = np.linalg.inv(F.rotor_to_world(cfg))
    Gv = weight_N * (RWi[:3, :3] @ np.array([0.0, 0.0, -1.0]))
    best = -1.0
    for coast in (False, True):
        cols, groups = [], []
        for c in cons:
            if c["kind"] == "bearer":
                continue
            cols.append(np.r_[c["n"], np.cross(c["p"], c["n"])])
            groups.append([len(cols) - 1])
        bi = []
        for p, f in _bearer_dirs(0.0, False, cfg):
            cols.append(np.r_[f, np.cross(p, f)])
            bi.append(len(cols) - 1)
        groups.append(bi)
        d, pm = gear_dir(+1, 0.0, cfg, coast), mesh_point(cfg)
        cols.append(np.r_[d, np.cross(pm, d)])
        A = np.array(cols).T
        n = A.shape[1]
        Aub, bub = [], []
        for g in groups:                          # t - sum(group) <= 0
            row = np.zeros(n + 1)
            row[g] = -1.0
            row[-1] = 1.0
            Aub.append(row)
            bub.append(0.0)
        res = linprog(np.r_[np.zeros(n), -1.0], A_ub=np.array(Aub), b_ub=bub,
                      A_eq=np.c_[A, np.zeros(6)], b_eq=-np.r_[Gv, np.cross(com, Gv)],
                      bounds=[(0, None)] * n + [(None, None)], method="highs")
        if res.success:
            best = max(best, float(res.x[-1]))
    return best


def _rot_com(com: np.ndarray, psi: float) -> np.ndarray:
    c, s = math.cos(psi), math.sin(psi)
    return np.array([c * com[0] - s * com[1], s * com[0] + c * com[1], com[2]])


def seating(cfg: Config = CFG, psis=range(0, 360, 30), quick: bool = False) -> dict:
    """Critical friction for both crank directions, worst over the rotor
    angle (the centre of mass turns with the rotor), the centre-of-mass
    uncertainty and the tooth friction sign; one friction coefficient for
    rollers and teeth.  Reported for the service contacts (rollers +
    bearer, without and with the bearer's static friction) and with the
    notch as a stop; plus the lightest seat load at zero friction."""
    m, com = rotor_mass(cfg)
    w = m * 9.81e-3
    if quick:
        psis = range(0, 360, 90)
    variants = [(dz, ts) for dz in (-COM_SHIFT, 0.0, COM_SHIFT) for ts in TOOTH_SIGNS]
    out = {}
    sets = (("service", contacts(cfg), False), ("service_bearer_friction", contacts(cfg), True),
            ("with_notch_stop", contacts(cfg, notch=True), False))
    for label, cons, traction in sets:
        if quick and label == "service_bearer_friction":
            continue
        rows = []
        for dz, ts in variants:
            c0 = com + np.array([0.0, 0.0, dz])
            for sense in (+1, -1):
                mu = min(critical_mu(cons, w, _rot_com(c0, math.radians(p)), sense, ts, cfg,
                                     traction=traction) for p in psis)
                rows.append(dict(com_dz_mm=dz, tooth_sign=ts, sense=sense, critical_mu=mu))
        worst = min(rows, key=lambda r: r["critical_mu"])
        nominal = [r for r in rows if r["com_dz_mm"] == 0.0 and r["tooth_sign"] == 0.0]
        out[label] = dict(rows=rows, worst=worst,
                          nominal_ccw=next(r["critical_mu"] for r in nominal if r["sense"] > 0),
                          nominal_cw=next(r["critical_mu"] for r in nominal if r["sense"] < 0))
    cons = contacts(cfg)
    seat = min(min_seat_force(cons, w, _rot_com(com + np.array([0.0, 0.0, dz]), math.radians(p)), cfg)
               for dz in (-COM_SHIFT, 0.0, COM_SHIFT) for p in psis)
    # operating forces at a typical friction, nominal case
    r_op = {s_: turning(cons, w, com, 0.3, s_, 0.0, cfg) for s_ in (+1, -1)}
    return dict(rotor_mass_g=m, com_rt=com.tolist(), roller_drag_factor=roller_drag(cfg),
                target_mu=TARGET_MU, com_shift_mm=COM_SHIFT,
                tooth_friction="= mu along the tooth profile (sign +, 0, -)",
                min_seat_force_N=seat, min_seat_required_N=MIN_SEAT_N,
                cases=out, seated_to_target=out["service"]["worst"]["critical_mu"] >= TARGET_MU,
                seats_loaded=seat >= MIN_SEAT_N,
                forces_at_mu_0_3={("ccw" if s_ > 0 else "cw"): r_op[s_] for s_ in r_op},
                method="LP feasibility of quasi-static equilibrium with unilateral contacts, "
                       "Coulomb/rolling drag and one friction coefficient for rollers and teeth "
                       "(scipy linprog); bearer static friction not relied on")


KEY_PUSH_N = 30.0              # ASSUMED push on the hood key's head at assembly (about 3 kg; check in G5)
KEY_MU = (0.2, 0.3, 0.4)       # PLA on PLA, assumed range: the key's faces and the hood's pads alike
HOOD_MARGIN = 10.0             # the hood stays seated at this multiple of the cranking force
KEY_LOCK_MIN = 2.0             # the key self-locks with this factor on friction at the lowest mu
STAND_ARC_DEG = 45.0           # the stand's half of each crank bearing: the V's corner, +-45 deg
                               # about straight forward (the jaw and ramp leave it tangentially)


def key_wedge(cfg: Config = CFG, push: float = KEY_PUSH_N, mu: float = 0.3) -> dict:
    """Quasi-static equilibrium of the hood key, in the plane across the crank
    (world y rearwards, z up).  Forces on the key: the hood's 4 mm bearing band
    on its tapered front face (normal, plus friction along the face); the
    stand's slot wall behind it, which it bears on only at the ramp's edge (the
    band is 7 mm higher, so the key tips back about that edge); the hood's slot
    wall at the roof, which the tipped key leans on; the push on its head.
    While it is pushed home it slides down with friction ``mu`` on every face;
    released, it stays (self-locking) and the band force stays.  Returns the
    band force, the net clamp on the hood (the key's horizontal pull on the
    hood, = the stand's reaction), the roof reaction, the vertical force the
    released key can put on the hood (between that value and 0: the friction
    sharing is indeterminate), the key's largest bending stress and its
    self-locking factor.  A model with an assumed push, not a test."""
    c = cfg.crank
    kg, tb = S.key_geom(cfg), S.tower_box(cfg)
    al = math.atan(c.key_taper)
    sa, ca = math.sin(al), math.cos(al)
    z_b = kg["band"][0] + 0.5 * S.KEY_BAND                  # band centre
    t_b = kg["t"](z_b)                                      # key thickness there
    h_b = z_b - kg["z_ramp_rear"]                           # band above the stand's edge
    h_t = tb["z_top"] - kg["z_ramp_rear"]                   # roof above the stand's edge
    # pushed home: unknowns band N_b, stand N_r, roof N_t (sum y, sum z, moment about the edge)
    M = np.array([[ca - mu * sa, -1.0, -1.0],
                  [sa + mu * ca, mu, mu],
                  [-t_b * (sa + mu * ca) - h_b * (ca - mu * sa), 0.0, h_t]])
    n_b, n_r_push, n_t_push = np.linalg.solve(M, np.array([0.0, push, -0.5 * c.key_t * push]))
    # released: the band force stays; friction takes the band's lift; moment about the edge again
    n_t = n_b * (t_b * sa + h_b * ca) / h_t
    n_r = n_b * ca - n_t
    sigma = 6.0 * n_r * h_b / (c.key_w * t_b ** 2)          # bending at the band (MPa)
    lock = mu * (n_b * ca + n_r + n_t) / (n_b * sa)
    return dict(push_N=push, mu=mu, band_N=float(n_b), clamp_N=float(n_r), roof_N=float(n_t),
                clamp_while_pushed_N=float(n_r_push), lift_on_hood_N=float(n_b * sa),
                bending_MPa=float(sigma), lock_factor=float(lock),
                band_above_edge_mm=h_b, roof_above_edge_mm=h_t, taper_deg=math.degrees(al))


def _pad_holds(q: np.ndarray, mu: float) -> np.ndarray:
    """A pad (the hood's two faces on the tower's 90 deg V, ramp below and jaw
    above) holds while the reaction it must give, q = (q_y rearwards, q_z up),
    lies inside the V's friction cone: q_y > 0 and |q_z| <= q_y (1+mu)/(1-mu)."""
    return (q[..., 0] > 0.0) & (np.abs(q[..., 1]) <= q[..., 0] * (1.0 + mu) / (1.0 - mu))


def hood_seat(cfg: Config = CFG, statics: dict | None = None) -> dict:
    """Does the hood key hold the hood on its two seat pads?  For each
    friction coefficient in ``KEY_MU`` (key faces and pads alike):

      * the key's net clamp on the hood (``key_wedge``, after an assumed
        ``KEY_PUSH_N`` push), at the key's x, and the vertical force the
        released key may leave on the hood (anywhere between that and 0);
      * the loads on the two crank bearings (spigot in the cheek, journal in
        the tower): the bearer and tooth forces (seating model, mu 0.3, any
        direction) and a force on the knob, square to the crank, in any
        direction.  A bearing load reaches the hood only where it points out
        of the stand's half of the bearing (the V's corner, ``STAND_ARC_DEG``
        either side of straight forward); otherwise the stand carries it;
      * the hood as a rigid body on its two pads (spigot cheek, outer end of
        the journal wall), the loads shared between them by the lever rule
        across the crank in y and in z; each pad must keep its reaction
        inside the friction cone of its V (``_pad_holds``).

    Reported per mu: the key's figures, the pad shares, and the largest knob
    force (worst direction) the pads hold; the gate takes the smallest over
    mu against ``HOOD_MARGIN`` times the largest cranking force, and asks the
    key to self-lock by ``KEY_LOCK_MIN`` at the lowest mu.  The figure with
    no friction at the pads is reported as a bound.  A model with an
    assumed push, not a test."""
    from . import drive as D
    st = D.stations(cfg)
    kg = S.key_geom(cfg)
    secs = S._hood_sections(cfg)
    x_c = 0.5 * (secs[0][0] + secs[0][1])                  # cheek pad
    x_j = 0.5 * (secs[-1][0] + secs[-1][1])                # journal-wall pad, beyond the key
    x_k = kg["x"]
    x_sp = 0.5 * (st["cheek0"] + st["cheek1"])             # spigot bearing
    x_jn = 0.5 * (st["tower0"] + st["tower1"])             # journal bearing
    x_p = 0.5 * (st["pin0"] + st["bearer1"])               # tooth and bearer forces act here
    x_kb = st["arm1"] + 0.5 * cfg.crank.knob_len           # knob
    if statics is None:
        statics = seating(cfg, quick=True)
    f_serv = max(r["gear_N"] + r["forces"].get("bearer", 0.0)
                 for r in statics["forces_at_mu_0_3"].values() if r)
    s_sp, s_jn = f_serv * (x_jn - x_p) / (x_jn - x_sp), f_serv * (x_p - x_sp) / (x_jn - x_sp)
    k_sp, k_jn = -(x_kb - x_jn) / (x_jn - x_sp), (x_kb - x_sp) / (x_jn - x_sp)   # knob -> bearings
    from . import metrics as M
    crank_force = max(c["handle_force_N"] for c in M.torque_estimate(cfg)["cases"])
    span = x_j - x_c
    th = np.radians(np.arange(0.0, 360.0, 2.0))
    d_knob = np.stack([np.cos(th), np.sin(th)], -1)                      # (T, 2)
    ps = np.radians(np.arange(0.0, 360.0, 15.0))
    d_serv = np.stack([np.cos(ps), np.sin(ps)], -1)                      # (P, 2)

    def to_hood(b):                                   # bearing loads (.., 2) -> what the hood carries
        ang = np.degrees(np.arctan2(b[..., 1], b[..., 0]))
        stand = np.abs(((ang - 180.0) + 180.0) % 360.0 - 180.0) < STAND_ARC_DEG
        return np.where(stand[..., None], 0.0, b)

    def holds(F, clamp, lift, mu, friction=True):    # (T, P) pads hold for knob force F?
        m = mu if friction else 0.0
        b_sp = (k_sp * F) * d_knob[:, None, :] + s_sp * d_serv[None, :, :]
        b_jn = (k_jn * F) * d_knob[:, None, :] + s_jn * d_serv[None, :, :]
        h_sp, h_jn = to_hood(b_sp), to_hood(b_jn)
        ok = np.ones(h_sp.shape[:2], bool)
        for v in (0.0, -lift):
            key = np.array([-clamp, v])
            loads = ((key, x_k), (h_sp, x_sp), (h_jn, x_jn))
            q_c = -sum(L * (x_j - x) / span for L, x in loads)
            q_j = -sum(L * (x - x_c) / span for L, x in loads)
            ok &= _pad_holds(q_c, m) & _pad_holds(q_j, m)
        return ok

    def knob_limit(clamp, lift, mu, friction=True):
        lo, hi = 0.0, 60.0
        if not holds(0.0, clamp, lift, mu, friction).all():
            return 0.0
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            if holds(mid, clamp, lift, mu, friction).all():
                lo = mid
            else:
                hi = mid
        return lo
    cases = {}
    for mu in KEY_MU:
        kw = key_wedge(cfg, KEY_PUSH_N, mu)
        r_c, r_j = kw["clamp_N"] * (x_j - x_k) / span, kw["clamp_N"] * (x_k - x_c) / span
        cases[f"{mu:.1f}"] = dict(
            key=kw, pad_share_N=dict(spigot_cheek=r_c, journal_wall=r_j),
            knob_force_limit_N=knob_limit(kw["clamp_N"], kw["lift_on_hood_N"], mu),
            knob_force_limit_no_pad_friction_N=knob_limit(kw["clamp_N"], kw["lift_on_hood_N"], mu,
                                                          friction=False))
    worst = min(cases, key=lambda k: cases[k]["knob_force_limit_N"])
    w = cases[worst]
    knob_max = w["knob_force_limit_N"]
    lock_min = min(c["key"]["lock_factor"] for c in cases.values())
    return dict(key_push_N=KEY_PUSH_N, mu_range=list(KEY_MU), worst_mu=float(worst),
                key_x_mm=x_k, pad_x_mm=[x_c, x_j], cases=cases,
                clamp_N=w["key"]["clamp_N"], pad_share_N=w["pad_share_N"],
                service_load_N=dict(spigot=s_sp, journal=s_jn),
                knob_force_limit_N=knob_max,
                knob_force_limit_no_pad_friction_N=w["knob_force_limit_no_pad_friction_N"],
                key_bending_max_MPa=max(c["key"]["bending_MPa"] for c in cases.values()),
                key_lock_factor_min=lock_min,
                cranking_force_N=crank_force, required_N=HOOD_MARGIN * crank_force,
                ok=bool(knob_max >= HOOD_MARGIN * crank_force and lock_min >= KEY_LOCK_MIN),
                method="key: plane statics of the wedge (band, stand edge, roof; friction mu on "
                       "every face); hood: rigid on two pads, lever rule in y and z, each pad "
                       "inside the friction cone of its 90-deg V; bearing loads reach the hood only "
                       "outside the stand's 90-deg arc; knob force any direction square to the "
                       "crank, service loads any direction; push and mu ASSUMED")
