"""Hood key and hood seat (v0.4.4): the push, the stroke, and the complete
rigid-body statics of the hood and its key.

The key (``stand.key_geom``) is a 1:12 wedge pushed down through the hood
into a slot in the stand under the ramp.  Forces on the key:

  * the hood's bearing band on its tapered front face (the band's push on
    the hood is the clamp);
  * the stand's slot back wall at the ramp's (chamfered) edge behind it;
  * the stand's narrow channel on the front of its tail, lower down (the
    key tips back about the edge until its tail meets the channel);
  * the push on its head, while it is pushed home.

The key never touches the hood behind it (``stand.KEY_ROOF_GAP``), so its
tipping moment goes into the stand, and the hood feels only the band.

``hood_seat`` checks the hood with all six equilibrium equations of each
body (hood and key), every contact as corner points of its face with a
friction pyramid, the band's normal force fixed at the preload (no gain from
wedge jamming), the knob force in every direction (also along the crank)
and the bearer and tooth forces.  A model with an assumed push and assumed
friction, not a test.
"""
from __future__ import annotations

import math

import numpy as np
from scipy.optimize import linprog

from . import drive as D
from . import stand as S
from .config import CFG, Config

KEY_PUSH_N = 30.0              # ASSUMED push on the key's head at assembly (about 3 kg)
KEY_MU = (0.2, 0.3, 0.4)       # PLA on PLA, assumed: key faces and hood pads alike
HOOD_MARGIN = 10.0             # the hood holds this multiple of the largest cranking force
KEY_LOCK_MIN = 2.0             # the key self-locks with this factor on friction at the lowest mu
REST_MU_MAX = 0.10             # at rest the seat must stand with friction this low everywhere
STAND_ARC_DEG = 45.0           # the stand's half of each crank bearing: +-45 deg about forward
AXIAL_HOOD_SHARE = 0.75        # the hood's share of the crank's end stops (270 of 360 deg)
E_PLA = (2.5e3, 3.5e3)         # MPa, printed PLA+ (assumed range) for the stroke estimate
COMPLIANCE = dict(band=1.0e-3, edge=1.0e-3, tail=1.0e-3)   # mm/N, assumed: the band is the underside
                               # of the hood slot's 5 mm bridge (strands), the land's edge and the
                               # tail's tip bear on narrow lines: all counted as yielding lines
PRINT_SCATTER = 0.10           # mm, slot and key thickness error the stroke must absorb
N_PYR = 8                      # friction pyramid sides
ARM_DEG = tuple(range(0, 360, 30))   # crank arm directions searched for an axial knob force,
                               # whose couple about the arm the shaft returns to its bearings


# --------------------------------------------------------------------- key push
def _key_points(cfg: Config) -> dict:
    """Heights and depths of the key's bearings (world, drawn position)."""
    c = cfg.crank
    kg = S.key_geom(cfg)
    zb = 0.5 * (kg["band"][0] + kg["band"][1])
    return dict(kg=kg, alpha=math.atan(c.key_taper), z_band=zb, t_band=kg["t"](zb),
                z_edge=kg["z_edge"] - S.KEY_EDGE_LAND, z_tail=kg["z_key"],
                z_head=kg["z_head"], y_r=kg["y_r"])


def key_push(cfg: Config = CFG, push: float = KEY_PUSH_N, mu: float = 0.3) -> dict:
    """Plane statics of the key pushed home (sliding down, friction ``mu`` on
    the band, the edge and the tail) and released (the band force stays,
    friction takes the band's lift).  Returns the band force (the clamp),
    the edge and tail reactions, the bending stress at the edge, the
    self-locking factor and the lever arms."""
    c = cfg.crank
    k = _key_points(cfg)
    a = k["alpha"]
    sa, ca = math.sin(a), math.cos(a)
    hb = k["z_band"] - k["z_edge"]                    # band above the edge
    ht = k["z_edge"] - k["z_tail"]                    # tail below the edge
    tb, tt = k["t_band"], S.KEY_T_TAIL
    # unknowns N_b, N_e, N_t; rows sum y, sum z, moment about the edge point
    A = np.array([[ca - mu * sa, -1.0, 1.0],
                  [sa + mu * ca, mu, mu],
                  [-tb * (sa + mu * ca) - hb * (ca - mu * sa), 0.0, ht - mu * tt]])
    n_b, n_e, n_t = np.linalg.solve(A, np.array([0.0, push, -0.5 * c.key_t * push]))
    # released: the band force stays; moment about the edge without the push
    n_t_r = n_b * (tb * sa + hb * ca) / ht
    n_e_r = n_b * ca + n_t_r
    sigma = 6.0 * n_b * ca * hb / (c.key_w * tt ** 2)  # bending at the edge (tail section)
    lock = mu * (n_b * ca + n_e_r + n_t_r) / (n_b * sa)
    # breakaway pull to draw the key out (friction reversed, the released
    # normal forces): an estimate for the rig's pull test
    pull = mu * (n_b * ca + n_e_r + n_t_r) - n_b * sa
    return dict(push_N=push, mu=mu, band_N=float(n_b), clamp_N=float(n_b * ca),
                edge_N=float(n_e_r), tail_N=float(n_t_r), edge_N_pushing=float(n_e),
                tail_N_pushing=float(n_t), lift_on_hood_N=float(n_b * sa),
                bending_MPa=float(sigma), lock_factor=float(lock), pull_N=float(pull),
                band_above_edge_mm=hb, tail_below_edge_mm=ht)


def key_stroke(cfg: Config = CFG, bands=None) -> dict:
    """Estimate of how far the key travels down from its drawn (first touch)
    position until the band carries its preload, for each friction's band
    force (``bands``: {mu: N}; default from ``key_push``) and each stiffness
    in ``E_PLA``.  Before the band builds force the drawn gaps close: the
    band's and the back wall's CAD offsets, the seat pads' (normal to their
    45 deg faces), and the key's tip-back about the land through its tail's
    channel clearance (seen at the band).  Then the key bends as a beam on
    the land and the tail with the band overhanging the land, and each
    bearing line yields a little (``COMPLIANCE``); the tail goes down with
    the key, so the lever is taken at the final depth.  Closure at the band
    times 12 (the taper) is the travel; the slots and the key may also print
    ``PRINT_SCATTER`` thicker or thinner.  The stroke must stay within the
    budget, which lies short of the end of the taper over the band and of
    the channel; the head and its pull hole must stay above the roof."""
    c = cfg.crank
    k = _key_points(cfg)
    kg = k["kg"]
    if bands is None:
        bands = {mu: key_push(cfg, KEY_PUSH_N, mu)["band_N"] for mu in KEY_MU}
    elif not isinstance(bands, dict):
        bands = {None: float(bands)}
    a_ = k["z_band"] - k["z_edge"]                    # band above the land's edge (both fixed)
    L0 = k["z_edge"] - k["z_tail"]                    # tail below it at first touch
    I_ = c.key_w * S.KEY_T_TAIL ** 3 / 12.0
    pads = S.HOOD_PAD * math.sqrt(2.0)                # the hood's travel into the 90 deg V

    def closure(band_N, E, s):
        L_ = L0 + s
        gaps = S.VSEAT_OFFSET + S.VSEAT_OFFSET + pads + kg["tail_clear"] * a_ / L_
        bend = band_N * a_ ** 2 * (L_ + a_) / (3.0 * E * I_)
        local = band_N * (COMPLIANCE["band"] + COMPLIANCE["edge"] * ((L_ + a_) / L_) ** 2
                          + COMPLIANCE["tail"] * (a_ / L_) ** 2)
        return gaps, gaps + bend + local

    rows = []
    for mu, band_N in bands.items():
        for E in E_PLA:
            t = 0.0
            for _ in range(30):
                gaps, cl = closure(band_N, E, t)
                t = cl / c.key_taper
            rows.append(dict(mu=mu, E_MPa=E, band_N=float(band_N), travel_mm=float(t),
                             gaps_mm=float(gaps / c.key_taper)))
    lo = min(r["travel_mm"] for r in rows)
    hi = max(r["travel_mm"] for r in rows)
    scatter = PRINT_SCATTER / c.key_taper
    deepest, shallowest = hi + scatter, max(lo - scatter, 0.0)
    head0 = S.KEY_STROKE + S.KEY_HEAD_GAP             # head's underside above the roof at first touch
    hole0 = head0 - 0.4 - 0.5 * S.KEY_HOLE_D          # the pull hole's centre, likewise
    ok = (deepest <= S.KEY_STROKE < kg["cover_mm"] and S.KEY_STROKE < kg["channel_mm"]
          and hole0 - deepest > 0.5 * S.KEY_HOLE_D)
    return dict(rows=rows, travel_mm=(lo, hi), scatter_mm=scatter, deepest_mm=deepest,
                shallowest_mm=shallowest, budget_mm=S.KEY_STROKE, cover_mm=kg["cover_mm"],
                channel_mm=kg["channel_mm"], head_mm=(head0 - hi, head0 - lo),
                head_with_scatter_mm=(head0 - deepest, head0 - shallowest),
                hole_with_scatter_mm=(hole0 - deepest, hole0 - shallowest),
                head_gap_at_deepest_mm=head0 - deepest, ok=bool(ok))


# ------------------------------------------------------------- contact model
def _tangents(n: np.ndarray) -> list:
    a = np.array([1.0, 0.0, 0.0]) if abs(n[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
    t1 = np.cross(n, a)
    t1 /= np.linalg.norm(t1)
    t2 = np.cross(n, t1)
    return [math.cos(2 * math.pi * k / N_PYR) * t1 + math.sin(2 * math.pi * k / N_PYR) * t2
            for k in range(N_PYR)]


def contacts(cfg: Config = CFG) -> list:
    """Contact points: (name, body_a, body_b, point, normal) with the normal
    the direction of the force on body_a (``H`` hood, ``K`` key, ``S``
    stand).  Faces are given by their corner points (any pressure
    distribution over them is a positive combination)."""
    c, f = cfg.crank, cfg.fits
    tb, kg = S.tower_box(cfg), S.key_geom(cfg)
    yc, zc = tb["yc"], tb["zc"]
    r2 = math.sqrt(2.0)
    y_tip = yc - 0.8                                  # the hood's blunted wedge tips
    out = []
    secs = S._hood_sections(cfg)
    pads = [(secs[0][0], secs[0][1] - S.CHEEK_RELIEF, secs[0][2], secs[0][3]),
            (secs[-1][0], secs[-1][1], secs[-1][2], secs[-1][3])]
    for i, (xa, xb, r, gap) in enumerate(pads):
        off = (r - gap) * r2
        # bottom face on the ramp: z = zc + yc - y - off, from the tip to the
        # relief before the rear face
        ramp = [(y, zc + yc - y - off) for y in (y_tip, tb["y1"] - S.HOOD_BED_RELIEF)]
        # front face on the upper jaw: z = zc - yc + y + off, from the tip to the
        # relief under the roof
        y_roof = tb["z_top"] - S.HOOD_ROOF_RELIEF - zc + yc - off
        jaw = [(y, zc - yc + y + off) for y in (y_tip, y_roof)]
        for name, pts, n in (("ramp", ramp, (0.0, 1.0, 1.0)), ("jaw", jaw, (0.0, 1.0, -1.0))):
            nn = np.array(n) / r2
            for x in (xa, xb):
                for y, z in pts:
                    out.append((f"pad{i}_{name}", "H", "S", np.array([x, y, z]), nn))
    # band: the hood on the key's taper (force on the key: rearwards and up)
    a = math.atan(c.key_taper)
    nb = np.array([0.0, math.cos(a), math.sin(a)])
    hw = 0.5 * c.key_w - 0.3
    for z in kg["band"]:
        y = kg["y_r"] - kg["t"](z)
        for x in (kg["x"] - hw, kg["x"] + hw):
            out.append(("band", "K", "H", np.array([x, y, z]), nb))
    # the key tips back about the stand's ramp edge until its tail meets the
    # channel: its back bears at the edge, its tail's front at the tip.  (Two
    # faces with clearance between them cannot bear at once, so the opposite
    # pair, the key's side fits and the second axial step are not supports
    # here: as LP supports they would squeeze a body and give friction for free.)
    ze = kg["z_edge"] - S.KEY_EDGE_LAND
    for x in (kg["x"] - hw, kg["x"] + hw):
        out.append(("back", "K", "S", np.array([x, kg["y_r"], ze]), np.array([0.0, -1.0, 0.0])))
        out.append(("tail", "K", "S", np.array([x, kg["y_r"] - S.KEY_T_TAIL, kg["z_tip"]]),
                    np.array([0.0, 1.0, 0.0])))
    # the hood's axial steps (tray section ends) on the stand's steps at the
    # cheek (stand pushes +x) and at the journal wall (stand pushes -x)
    # (s along the ramp, rear and down; n square to it, rear and up; origin on
    # the crank axis): the steps are strips between the small section's V
    # (at r_small) and the tray section's (at rp - relief); one point on the
    # jaw side (s mid-strip, n = 5) and one on the ramp side (n mid-strip, s = 8)
    rs, rp, rj = tb["rs"], tb["rp"], tb["rj"]

    def world(s, n):
        return yc + (s + n) / r2, zc + (n - s) / r2
    for x, r_small, sgn in ((tb["xc"], rs, 1.0), (tb["xt"], rj, -1.0)):
        mid = -0.5 * (rp - S.HOOD_RELIEF + r_small)
        for s_, n_ in ((mid, 5.0), (8.0, mid)):
            py, pz = world(s_, n_)
            out.append(("step_in" if sgn > 0 else "step_out", "H", "S", np.array([x, py, pz]),
                        np.array([sgn, 0.0, 0.0])))
    return out


def _loads(cfg: Config, statics: dict | None):
    """Unit knob load split to the hood by the lever rule (radial, through
    the crank axis at the two bearings; axial, at the end stops), the
    service loads (magnitudes), the weights, and the cranking force."""
    st = D.stations(cfg)
    tb = S.tower_box(cfg)
    x_sp = 0.5 * (st["cheek0"] + st["cheek1"])
    x_jn = 0.5 * (st["tower0"] + st["tower1"])
    x_p = 0.5 * (st["pin0"] + st["bearer1"])
    x_kb = st["arm1"] + 0.5 * cfg.crank.knob_len
    k_sp, k_jn = -(x_kb - x_jn) / (x_jn - x_sp), (x_kb - x_sp) / (x_jn - x_sp)
    if statics is None:
        from . import statics as ST
        statics = ST.seating(cfg, quick=True)
    f_serv = max(r["gear_N"] + r["forces"].get("bearer", 0.0)
                 for r in statics["forces_at_mu_0_3"].values() if r)
    s_sp, s_jn = f_serv * (x_jn - x_p) / (x_jn - x_sp), f_serv * (x_p - x_sp) / (x_jn - x_sp)
    from . import metrics as M
    from . import assembly as A
    from . import printplan as PP
    crank_force = max(cc["handle_force_N"] for cc in M.torque_estimate(cfg)["cases"])
    g = 9.81e-3
    hood = A.part_shape("crank_cap", cfg)
    key = A.part_shape("key_hood", cfg)
    kg = S.key_geom(cfg)
    w_h = PP.mass_g("crank_cap", float(hood.Volume()), cfg) * g
    w_k = PP.mass_g("key_hood", float(key.Volume()), cfg) * g
    c_h = np.array(hood.Center().toTuple())
    c_k = np.array(key.Center().toTuple()) + np.array([kg["x"], kg["y_r"], kg["z_tip"]])
    return dict(x_sp=x_sp, x_jn=x_jn, k_sp=k_sp, k_jn=k_jn, s_sp=s_sp, s_jn=s_jn,
                r_arm=cfg.crank.crank_r,
                axis=np.array([0.0, tb["yc"], tb["zc"]]), crank_force=crank_force,
                w_h=w_h, w_k=w_k, c_h=c_h, c_k=c_k,
                stop_in=np.array([tb["xc"], tb["yc"] + 2.1, tb["zc"]]),
                stop_out=np.array([tb["xt"], tb["yc"] + 1.9, tb["zc"]]))


def _on_hood(v: np.ndarray) -> bool:
    """Does a radial bearing load ``v`` (on the bearing) reach the hood?"""
    ang = math.degrees(math.atan2(v[2], v[1]))
    return abs(((ang - 180.0) + 180.0) % 360.0 - 180.0) >= STAND_ARC_DEG


class HoodModel:
    """Equilibrium LP of hood and key for one friction set."""

    def __init__(self, cfg: Config = CFG, statics: dict | None = None):
        self.cfg = cfg
        self.all = contacts(cfg)
        self.cons = self.all
        self.ld = _loads(cfg, statics)

    def use_step(self, which: str) -> None:
        """Keep one axial step (``step_in`` at the cheek, ``step_out`` at the
        journal wall): the hood rests against one or the other."""
        drop = "step_out" if which == "step_in" else "step_in"
        self.cons = [c_ for c_ in self.all if c_[0] != drop]

    def _matrix(self, mu_pad: float, mu_key: float):
        """Columns: per contact one normal and N_PYR friction weights.
        Rows: hood (fx fy fz mx my mz), key (same).  Returns A (12 x n),
        the friction rows (n_c x n), band columns, and the moment origin."""
        o = np.array([0.5 * (self.ld["x_sp"] + self.ld["x_jn"]), self.ld["axis"][1],
                      self.ld["axis"][2]])
        cols, fric, band = [], [], []
        nvar = len(self.cons) * (1 + N_PYR)
        Fr = np.zeros((len(self.cons), nvar))
        for i, (name, a, b, p, n) in enumerate(self.cons):
            mu = mu_pad if a == "H" else mu_key
            dirs = [n] + _tangents(n)
            for j, d in enumerate(dirs):
                col = np.zeros(12)
                for body, sgn in ((a, 1.0), (b, -1.0)):
                    if body == "S":
                        continue
                    k = 0 if body == "H" else 6
                    col[k:k + 3] += sgn * d
                    col[k + 3:k + 6] += sgn * np.cross(p - o, d)
                cols.append(col)
                if j == 0:
                    Fr[i, len(cols) - 1] = -mu
                    if name == "band":
                        band.append(len(cols) - 1)
                else:
                    Fr[i, len(cols) - 1] = 1.0
        return np.array(cols).T, Fr, band, o

    def _load_vec(self, o: np.ndarray, u: np.ndarray | None, unit: bool,
                  arm: float | None = None) -> np.ndarray:
        """Load wrench (12) of the knob force ``u`` (unit = per newton of knob
        force, else the fixed part: service loads aligned with it, weights).
        ``arm``: the crank arm's direction (radians about the crank axis from
        +y), at which an axial knob force acts ``crank_r`` off the axis; its
        couple goes to the two bearings as equal and opposite radial loads."""
        ld = self.ld
        w = np.zeros(12)

        def add(k, force, at):
            w[k:k + 3] += force
            w[k + 3:k + 6] += np.cross(at - o, force)
        if unit:
            if u is None:
                return w
            rad = np.array([0.0, u[1], u[2]])
            cpl = np.zeros(3)
            if arm is not None and abs(u[0]) > 1e-12:
                cpl = (ld["r_arm"] * u[0] / (ld["x_jn"] - ld["x_sp"])
                       * np.array([0.0, math.cos(arm), math.sin(arm)]))
            for x, kk, sg in ((ld["x_sp"], ld["k_sp"], 1.0), (ld["x_jn"], ld["k_jn"], -1.0)):
                v = kk * rad + sg * cpl
                if np.linalg.norm(v) > 1e-12 and _on_hood(v):
                    add(0, v, ld["axis"] + np.array([x, 0.0, 0.0]))
            if abs(u[0]) > 1e-12:
                at = ld["stop_in"] if u[0] < 0 else ld["stop_out"]
                add(0, np.array([AXIAL_HOOD_SHARE * u[0], 0.0, 0.0]), at)
            return w
        add(0, np.array([0.0, 0.0, -ld["w_h"]]), ld["c_h"])
        add(6, np.array([0.0, 0.0, -ld["w_k"]]), ld["c_k"])
        if u is not None:
            rad = np.array([0.0, u[1], u[2]])
            nr = np.linalg.norm(rad)
            if nr > 1e-12:
                for x, kk, s in ((ld["x_sp"], ld["k_sp"], ld["s_sp"]),
                                 (ld["x_jn"], ld["k_jn"], ld["s_jn"])):
                    v = np.sign(kk) * rad / nr * s
                    if _on_hood(v):
                        add(0, v, ld["axis"] + np.array([x, 0.0, 0.0]))
        return w

    def max_force(self, u, band_N: float, mu_pad: float, mu_key: float, arm="worst") -> float:
        """Largest knob force along ``u`` with equilibrium, the hood against
        either axial step (0 if none even at zero knob force; capped at
        200 N).  ``arm``: the crank arm's direction in radians, or "worst":
        the least over ``ARM_DEG`` (the crank can stand anywhere when the knob
        is pushed; only an axial force depends on it)."""
        return self.max_force_arm(u, band_N, mu_pad, mu_key, arm)[0]

    def max_force_arm(self, u, band_N: float, mu_pad: float, mu_key: float, arm="worst"):
        """(largest knob force along ``u``, the arm direction in degrees that
        gives it; None when it does not matter)."""
        if abs(u[0]) <= 1e-12:
            arms = [None]
        elif arm == "worst":
            arms = [math.radians(a) for a in ARM_DEG]
        else:
            arms = [arm]
        worst = (math.inf, None)
        for a in arms:
            best = 0.0
            for which in ("step_in", "step_out"):
                self.use_step(which)
                best = max(best, self._max_force(u, band_N, mu_pad, mu_key, a))
            self.cons = self.all
            if best < worst[0]:
                worst = (best, None if a is None else math.degrees(a))
        return worst

    def _max_force(self, u, band_N: float, mu_pad: float, mu_key: float, arm=None) -> float:
        A, Fr, band, o = self._matrix(mu_pad, mu_key)
        n = A.shape[1]
        L1 = self._load_vec(o, u, True, arm)
        L0 = self._load_vec(o, u, False)
        # variables: contact weights (n), F; A x + L1 F + L0 = 0; band sum = band_N
        Aeq = np.hstack([A, L1[:, None]])
        beq = -L0
        bandrow = np.zeros(n + 1)
        bandrow[band] = 1.0
        Aeq = np.vstack([Aeq, bandrow])
        beq = np.append(beq, band_N)
        Aub = np.hstack([Fr, np.zeros((Fr.shape[0], 1))])
        bub = np.zeros(Fr.shape[0])
        cost = np.zeros(n + 1)
        cost[-1] = -1.0
        bounds = [(0, None)] * n + [(0, 200.0)]
        r = linprog(cost, A_ub=Aub, b_ub=bub, A_eq=Aeq, b_eq=beq, bounds=bounds, method="highs")
        return float(r.x[-1]) if r.status == 0 else 0.0

    def rest_mu(self, band_N: float) -> float:
        """Smallest friction (all faces) at which the preloaded hood and key
        stand still with no knob force."""
        lo, hi = 0.0, 0.5
        if not self._feasible(band_N, hi):
            return float("inf")
        for _ in range(30):
            mid = 0.5 * (lo + hi)
            if self._feasible(band_N, mid):
                hi = mid
            else:
                lo = mid
        return hi

    def _feasible(self, band_N: float, mu: float) -> bool:
        for which in ("step_in", "step_out"):
            self.use_step(which)
            ok = self._feasible1(band_N, mu)
            self.cons = self.all
            if ok:
                return True
        return False

    def _feasible1(self, band_N: float, mu: float) -> bool:
        A, Fr, band, o = self._matrix(mu, mu)
        n = A.shape[1]
        L0 = self._load_vec(o, None, False)
        bandrow = np.zeros(n)
        bandrow[band] = 1.0
        r = linprog(np.zeros(n), A_ub=Fr, b_ub=np.zeros(Fr.shape[0]),
                    A_eq=np.vstack([A, bandrow]), b_eq=np.append(-L0, band_N),
                    bounds=[(0, None)] * n, method="highs")
        return r.status == 0


def knob_directions() -> list:
    """Unit knob force directions: square to the crank every 10 deg, tilted
    30 deg towards and away from the crank's axis every 30 deg, and along
    it both ways."""
    out = []
    for th in np.radians(np.arange(0.0, 360.0, 10.0)):
        out.append(np.array([0.0, math.cos(th), math.sin(th)]))
    for ax_ in (math.sin(math.radians(30.0)), -math.sin(math.radians(30.0))):
        cr = math.cos(math.radians(30.0))
        for th in np.radians(np.arange(0.0, 360.0, 30.0)):
            out.append(np.array([ax_, cr * math.cos(th), cr * math.sin(th)]))
    out += [np.array([1.0, 0.0, 0.0]), np.array([-1.0, 0.0, 0.0])]
    return out


def hood_seat(cfg: Config = CFG, statics: dict | None = None) -> dict:
    """The hood-seat gate: for each friction in ``KEY_MU`` (key and pads
    alike) the clamp from the assumed push (``key_push``), the smallest
    friction at which the seat stands at rest, and the largest knob force,
    in its worst direction, that the hood and key carry in equilibrium;
    also the same with frictionless pads (a bound).  Passes when the seat
    stands at rest with ``REST_MU_MAX`` or less, the knob force reaches
    ``HOOD_MARGIN`` times the largest cranking force at every friction, the
    key self-locks and its stroke fits the budget."""
    hm = HoodModel(cfg, statics)
    dirs = knob_directions()
    cases = {}
    for mu in KEY_MU:
        kp = key_push(cfg, KEY_PUSH_N, mu)
        lims = [(*hm.max_force_arm(u, kp["band_N"], mu, mu), u) for u in dirs]
        worst = min(lims, key=lambda t: t[0])
        lims0 = [hm.max_force(u, kp["band_N"], 0.0, mu) for u in dirs]
        cases[f"{mu:.1f}"] = dict(
            key=kp, knob_force_limit_N=worst[0],
            worst_direction=[round(float(v), 3) for v in worst[2]], worst_arm_deg=worst[1],
            knob_force_limit_no_pad_friction_N=min(lims0),
            rest_mu=hm.rest_mu(kp["band_N"]))
    worst_mu = min(cases, key=lambda k: cases[k]["knob_force_limit_N"])
    w = cases[worst_mu]
    stroke = key_stroke(cfg, {mu: cases[f"{mu:.1f}"]["key"]["band_N"] for mu in KEY_MU})
    crank_force = hm.ld["crank_force"]
    rest = max(c["rest_mu"] for c in cases.values())
    lock_min = min(c["key"]["lock_factor"] for c in cases.values())
    knob_max = w["knob_force_limit_N"]
    return dict(key_push_N=KEY_PUSH_N, mu_range=list(KEY_MU), worst_mu=float(worst_mu),
                cases=cases, clamp_N=w["key"]["clamp_N"],
                knob_force_limit_N=knob_max,
                knob_force_limit_no_pad_friction_N=w["knob_force_limit_no_pad_friction_N"],
                rest_mu_max=rest, rest_mu_required=REST_MU_MAX,
                key_bending_max_MPa=max(c["key"]["bending_MPa"] for c in cases.values()),
                key_lock_factor_min=lock_min, stroke=stroke,
                service_load_N=dict(spigot=hm.ld["s_sp"], journal=hm.ld["s_jn"]),
                cranking_force_N=crank_force, required_N=HOOD_MARGIN * crank_force,
                n_directions=len(dirs), n_contacts=len(hm.cons),
                ok=bool(knob_max >= HOOD_MARGIN * crank_force and rest <= REST_MU_MAX
                        and lock_min >= KEY_LOCK_MIN and stroke["ok"]),
                method="rigid hood and key, six equilibrium equations each; contacts as corner "
                       "points of their faces with 8-sided friction pyramids (seat pads' two V "
                       "faces, band, the stand's edge land and channel on the key, the hood's "
                       "axial steps one at a time); band normal force fixed at the preload; knob force "
                       f"in {len(dirs)} directions incl. along the crank, an axial force with its couple "
                       f"about the crank arm at every {ARM_DEG[1] - ARM_DEG[0]} deg, service loads aligned "
                       "with it, weights; the key's stroke with the drawn gaps it closes first, at every "
                       "friction; push, friction and compliance ASSUMED")
