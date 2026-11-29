"""Tolerance poses of the drive.

The rotor is located by five contacts: its V rim seated in the two V
rollers (four constraints) and its bearer lip resting on the pinion's
bearer cone (the fifth).  So the rotor is not free to float inside a
clearance: when the crank moves inside its own bearing clearances, the
rotor tips about the line through the two roller contacts and follows the
bearer.  Below its seat the tower notch stops it.

``crank_cases`` lists the extreme positions of the crank inside its
bearings; ``ring_follow`` gives the matching rotor position.  Both are
small rigid motions expressed as world 4x4 matrices, applied on top of the
nominal poses by ``assembly.build(crank_delta=..., ring_delta=...)``."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import fcl
import numpy as np

from . import assembly as A
from . import drive as D
from . import frames as F
from . import gears as G
from . import stand as S
from .config import CFG, Config



def bearer_line_rt(cfg: Config = CFG) -> tuple[list, np.ndarray]:
    """Ends of the bearer contact line (rotor frame, rotor polar 0) and the
    common normal of the pitch cones (pointing from the pinion into the ring)."""
    g, br = G.ring_geom(cfg), cfg.bearer
    pts = [np.array([a * math.sin(g.gamma), 0.0, cfg.apex_z + a * math.cos(g.gamma)])
           for a in (br.ring_a0, br.ring_a1)]
    return pts, np.array([-math.cos(g.gamma), 0.0, math.sin(g.gamma)])


BEARER_LIFT = 0.002       # mm: the checks leave the rotor this far above exact contact


# ------------------------------------------------------------- rotor at rest
# The rotor rests on its V rim in the two V rollers and on the bearer.  Its
# rim runs in each groove along a whole flank line (matched V profiles), so
# when the pinion moves it does not pivot about a fixed line: it rocks onto
# the ends of the flank lines.  ``rotor_rest`` finds the pose by sequential
# linear programming on exact gap functions (sampled surfaces): least
# gravity potential subject to every rim sample staying out of both
# rollers, the lip ``lift`` above the pinion's pitch cone, and the rim
# ``margin`` clear of the tower notch and the bottom catcher.

def _seg_dist(P2: np.ndarray, segs: np.ndarray):
    """Distance from 2D points to a set of segments (k, 2, 2): (d, closest)."""
    A, B = segs[:, 0], segs[:, 1]
    AB = B - A
    t = np.einsum("nkd,kd->nk", P2[:, None, :] - A[None], AB) / np.maximum((AB * AB).sum(1), 1e-30)
    C = A[None] + np.clip(t, 0.0, 1.0)[..., None] * AB[None]
    d = np.linalg.norm(P2[:, None, :] - C, axis=2)
    j = np.argmin(d, axis=1)
    return d[np.arange(len(P2)), j], C[np.arange(len(P2)), j]


def _inside(P2: np.ndarray, poly: np.ndarray) -> np.ndarray:
    """Even-odd point-in-polygon test."""
    x, y = P2[:, 0][:, None], P2[:, 1][:, None]
    x0, y0 = poly[:, 0][None], poly[:, 1][None]
    x1, y1 = np.roll(poly[:, 0], -1)[None], np.roll(poly[:, 1], -1)[None]
    cross = ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / np.where(y1 == y0, 1e-30, y1 - y0) + x0)
    return (np.count_nonzero(cross, axis=1) % 2) == 1


def _poly_gap(P2: np.ndarray, poly: np.ndarray, solid: bool, segs=None):
    """Signed gap of 2D points to a region (positive = clear) and its
    gradient.  ``solid``: the region is the polygon's inside (a part);
    otherwise its outside (a cavity), measured to ``segs`` only."""
    segs = np.stack([poly, np.roll(poly, -1, axis=0)], axis=1) if segs is None else segs
    d, C = _seg_dist(P2, segs)
    inside = _inside(P2, poly)
    clear = ~inside if solid else inside             # on the free side of the boundary
    sgn = np.where(clear, 1.0, -1.0)
    gdir = (P2 - C) / np.maximum(d, 1e-12)[:, None]  # away from the nearest boundary point
    return sgn * d, gdir * sgn[:, None]


_REST: dict = {}


def roller_seat(cfg: Config = CFG, envelope: float = 0.0) -> tuple[float, float, float]:
    """How far each roller sits back from its drawn place under the rotor's
    weight (mm): (radially outwards: its bore clearance plus its pin's
    clearance in the cheeks -- the pins' print flats are keyed along the
    ring, so they never set the height; towards the rear: its side play, the
    rotor leans back; the pin's own radial shift).  ``envelope`` widens
    every clearance.  ``assembly.build(roller_seat=...)`` moves the rollers
    and pins so."""
    f, ro = cfg.fits, cfg.roller
    return f.rotating + f.snug + 2.0 * envelope, ro.side_play + envelope, f.snug + envelope


def _rest_model(cfg: Config, envelope: float = 0.0) -> dict:
    """Surface samples of the rotor (rotor frame, material points) and the
    fixed outlines it rests against; the rollers sit back in their fits
    (``roller_seat``)."""
    key = (id(cfg), round(envelope, 6))
    if key in _REST:
        return _REST[key]
    from . import statics as ST
    from . import track as TR
    t, g, br = cfg.track, G.ring_geom(cfg), cfg.bearer
    rim = np.array(TR.rim_profile(cfg))
    prof = []                                         # (rho, z) along both flanks and the tip
    for a, b, n in ((rim[0], rim[1], 11), (rim[1], rim[2], 3), (rim[2], rim[3], 11)):
        for u in np.linspace(0.0, 1.0, n):
            prof.append((1 - u) * a + u * b)
    prof = np.array(prof)

    def ring_pts(polars):
        return np.array([[r * math.cos(ph), r * math.sin(ph), z] for ph in polars for r, z in prof])

    groups = {}
    for k in range(len(cfg.roller.angles_deg)):
        th = S.roller_polar(k, cfg)
        groups[f"roller{k + 1}"] = ring_pts(th + np.radians(np.linspace(-3.0, 3.0, 9)))
    groups["notch"] = ring_pts(np.radians(np.linspace(-t.shoe_arc_deg, t.shoe_arc_deg, 15)))
    sp = S.shoe_polar(cfg)
    groups["catcher"] = ring_pts(sp + np.radians(np.linspace(-0.5, 0.5, 8) * t.shoe_arc_deg))
    A_, th = np.meshgrid(np.linspace(br.ring_a0, br.ring_a1, 7), np.radians(np.linspace(-6.0, 6.0, 25)))
    rho = A_ * math.sin(g.gamma)
    groups["bearer"] = np.stack([rho * np.cos(th), rho * np.sin(th),
                                 cfg.apex_z + A_ * math.cos(g.gamma)], axis=-1).reshape(-1, 3)
    RWi = np.linalg.inv(F.rotor_to_world(cfg))
    c_r, c_a, _ = roller_seat(cfg, envelope)
    rollers = [RWi @ S.roller_pose(k, cfg) @ F.trans([c_r, 0.0, -c_a])
               for k in range(len(cfg.roller.angles_deg))]
    guards = {}
    for name, clears, polar, arc in (("notch", S.notch_clears(cfg), 0.0, 2.0 * t.shoe_arc_deg),
                                     ("catcher", S.catcher_clears(cfg), sp, t.shoe_arc_deg)):
        inner, rear, front = clears
        cav = np.array(TR.rim_offset_profile(cfg, rear, front, rho_lo=t.r_out - 1.0))
        r0 = t.r_out + inner                          # the groove block starts here
        segs = []
        for a, b in ((cav[0], cav[1]), (cav[1], cav[2]), (cav[2], cav[3])):
            if max(a[0], b[0]) <= r0:
                continue
            if min(a[0], b[0]) < r0:                  # clip to the block
                u = (r0 - a[0]) / (b[0] - a[0])
                c = a + u * (b - a)
                a, b = (c, b) if a[0] < r0 else (a, c)
            segs.append((a, b))
        closed = np.vstack([cav, [[cav[-1][0] - 5.0, cav[-1][1]], [cav[0][0] - 5.0, cav[0][1]]]])
        guards[name] = dict(poly=closed, segs=np.array(segs), polar=polar, half=math.radians(0.5 * arc))
    m, c = ST.rotor_mass(cfg)
    _REST[key] = dict(groups=groups, rollers=rollers, roller_poly=np.array(S.roller_profile(cfg)),
                      guards=guards, com=c,
                      grav=(RWi[:3, :3] @ np.array([0.0, 0.0, -1.0])))
    return _REST[key]


def _gaps(M: np.ndarray, crank_delta: np.ndarray, cfg: Config, envelope: float = 0.0) -> dict:
    """Exact gaps (mm) and gap gradients (rotor frame) of every sample with
    the rotor moved by ``M`` (rotor frame 4x4)."""
    md = _rest_model(cfg, envelope)
    out = {}
    for k, R in enumerate(md["rollers"]):
        p = F.apply(M, md["groups"][f"roller{k + 1}"])
        q = F.apply(np.linalg.inv(R), p)
        rho = np.hypot(q[:, 0], q[:, 1])
        gap, g2 = _poly_gap(np.stack([rho, q[:, 2]], 1), md["roller_poly"], solid=True)
        er = np.stack([q[:, 0] / rho, q[:, 1] / rho, np.zeros(len(q))], 1)
        grad = (g2[:, :1] * er + g2[:, 1:] * np.array([0.0, 0.0, 1.0])) @ R[:3, :3].T
        out[f"roller{k + 1}"] = (p, gap, grad)
    for name, gd in md["guards"].items():
        p = F.apply(M, md["groups"][name])
        rho = np.hypot(p[:, 0], p[:, 1])
        ph = np.arctan2(p[:, 1], p[:, 0])
        dph = (ph - gd["polar"] + math.pi) % (2 * math.pi) - math.pi
        gap, g2 = _poly_gap(np.stack([rho, p[:, 2]], 1), gd["poly"], solid=False, segs=gd["segs"])
        gap = np.where(np.abs(dph) <= gd["half"], gap, 9.9)
        er = np.stack([p[:, 0] / rho, p[:, 1] / rho, np.zeros(len(p))], 1)
        grad = g2[:, :1] * er + g2[:, 1:] * np.array([0.0, 0.0, 1.0])
        out[name] = (p, gap, grad)
    gp = G.pinion_geom(cfg)
    ax = F.crank_axis_world(cfg)
    base = F.frame([0.0, ax[1], ax[2]], [1, 0, 0], [0, 1, 0])
    Pk = crank_delta @ base
    RW = F.rotor_to_world(cfg)
    p = F.apply(M, md["groups"]["bearer"])
    q = F.apply(np.linalg.inv(Pk) @ RW, p)
    rho = np.hypot(q[:, 1], q[:, 2])
    gap = rho * math.cos(gp.gamma) - q[:, 0] * math.sin(gp.gamma)
    gq = np.stack([np.full(len(q), -math.sin(gp.gamma)), math.cos(gp.gamma) * q[:, 1] / rho,
                   math.cos(gp.gamma) * q[:, 2] / rho], 1)
    out["bearer"] = (p, gap, gq @ (np.linalg.inv(RW)[:3, :3] @ Pk[:3, :3]).T)
    return out


def _screw(xi: np.ndarray) -> np.ndarray:
    """4x4 of the small twist xi = (v, omega)."""
    v, w = xi[:3], xi[3:]
    a = float(np.linalg.norm(w))
    if a < 1e-12:
        return F.trans(v)
    u = w / a
    h = float(u @ v) / a
    q = np.cross(u, v) / a
    return F.trans(h * a * u) @ F.trans(q) @ F.rot(u, a) @ F.trans(-q)


def rotor_rest(crank_delta: np.ndarray, cfg: Config = CFG, margin: float = 0.03,
               lift: float = BEARER_LIFT, seat: float = 0.001, iters: int = 8,
               envelope: float = 0.0) -> tuple[np.ndarray, dict]:
    """Rotor-frame 4x4 of the rotor at rest when the crank is moved by
    ``crank_delta`` (world 4x4): rim on the rollers (``seat`` mm off, the
    ends of the flank lines carry it when it tips), lip ``lift`` mm above
    the bearer, notch and catcher at least ``margin`` mm away.  Exact to
    the sample spacing (rim every 3/4 deg near the rollers).  The rollers
    sit back in their fits (``roller_seat``, widened by ``envelope``)."""
    from scipy.optimize import linprog
    md = _rest_model(cfg, envelope)
    M = np.eye(4)
    bound = {"roller1": seat, "roller2": seat, "notch": margin, "catcher": margin, "bearer": lift}
    for _ in range(iters):
        G_ = _gaps(M, crank_delta, cfg, envelope)
        rows, rhs = [], []
        for name, (p, gap, grad) in G_.items():
            sel = gap < 1.5
            if not np.any(sel):
                continue
            p, gap, grad = p[sel], gap[sel], grad[sel]
            pxn = np.cross(p, grad)
            rows.append(-np.hstack([grad, pxn[:, :2]]))     # omega_z (spin) excluded
            rhs.append(gap - bound.get(name, margin))
        A_ub, b_ub = np.vstack(rows), np.concatenate(rhs)
        c = F.apply(M, md["com"])
        gv = md["grav"]
        cost = -np.concatenate([gv, np.cross(c, gv)[:2]])
        tr = [(-0.3, 0.3)] * 3 + [(-0.02, 0.02)] * 2
        r = linprog(cost, A_ub=A_ub, b_ub=b_ub, bounds=tr, method="highs")
        if r.status != 0:
            raise RuntimeError(f"rotor rest LP failed: {r.message}")
        xi = np.concatenate([r.x[:3], r.x[3:], [0.0]])
        M = _screw(xi) @ M
        if np.linalg.norm(r.x[:3]) < 1e-5 and np.linalg.norm(r.x[3:]) < 1e-7:
            break
    G_ = _gaps(M, crank_delta, cfg, envelope)
    mins = {k: float(v[1].min()) for k, v in G_.items()}
    return M, mins


def ring_follow(crank_delta: np.ndarray, cfg: Config = CFG, margin: float = 0.03,
                lift: float = BEARER_LIFT, envelope: float = 0.0) -> tuple[np.ndarray, dict]:
    """World 4x4 of the rotor (applied on top of its nominal pose) when the
    crank is moved by ``crank_delta`` (world 4x4, small): the rotor at rest
    (``rotor_rest``) on its rollers and the bearer, or stopped by the notch
    ``margin`` mm short of touching it (so mesh-based checks do not read
    the contact as a penetration).  The rollers sit back in their fits
    (``roller_seat``, widened by ``envelope``)."""
    M, mins = rotor_rest(crank_delta, cfg, margin=margin, lift=lift, envelope=envelope)
    RW = F.rotor_to_world(cfg)
    w = np.array([M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1]]) * 0.5
    return RW @ M @ np.linalg.inv(RW), dict(
        tip_deg=math.degrees(float(w[0])), on_notch=bool(mins["notch"] < margin + 2e-3),
        bearer_gap_mm=round(mins["bearer"], 5), roller_gap_mm=round(min(mins["roller1"], mins["roller2"]), 5),
        notch_gap_mm=round(mins["notch"], 4), catcher_gap_mm=round(mins["catcher"], 4))


# --------------------------------------------------------------- crank poses
MESH = (0.02, 0.12)       # tessellation (mm, rad): the same meshes as the fast checker
D_MAX = 1.2               # surfaces closer than this at the nominal pose give a constraint
_RS = 1e-3                # probe sphere radius (mm)
_MOVING = ("pinion", "crank_sleeve", "crankshaft")   # bodies 0, 1, 2 (cross pin, knob never reach)
_FIXED = ("stand@main", "crank_cap")                  # what holds the crank train
HEX_SIDES = 12            # polygon round the play of a hex fit, valid for any shaft angle


@dataclass
class CrankPose:
    """One extreme position of the crank train (world 4x4 deltas applied on
    top of the nominal poses) and what limits it: ``crank`` moves the
    pinion (and the cross pin), ``shaft`` the hex shaft and knob,
    ``sleeve`` the journal sleeve; ``hood`` stays the identity (the hood
    key clamps the hood in the tower, see ``stand.key_geom``)."""
    crank: np.ndarray
    sleeve: np.ndarray
    hood: np.ndarray
    info: dict = field(default_factory=dict)
    shaft: np.ndarray | None = None


def crank_frame(cfg: Config = CFG) -> np.ndarray:
    """Frame of the small motions (local -> world): origin on the crank axis
    midway between the outer bearing ends, x along the axis, y along the
    pitch line of the rotor (yr), z along the rotor axis (towards the ring)."""
    st = D.stations(cfg)
    RW = F.rotor_to_world(cfg)
    ax = F.crank_axis_world(cfg)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2] = [1.0, 0.0, 0.0], RW[:3, 1], RW[:3, 2]
    m[:3, 3] = [0.5 * (st["cheek0"] + st["tower1"]), ax[1], ax[2]]
    return m


_MESHES: dict = {}


def _mesh(name: str, cfg: Config):
    key = (name, id(cfg))
    if key not in _MESHES:
        verts, tris = A.part_shape(name, cfg).tessellate(*MESH)
        _MESHES[key] = (np.array([v.toTuple() for v in verts], dtype=float),
                        np.array(tris, dtype=np.int64))
    return _MESHES[key]


def _bvh(V: np.ndarray, T: np.ndarray):
    m = fcl.BVHModel()
    m.beginModel(len(V), len(T))
    m.addSubModel(V, T)
    m.endModel()
    return fcl.CollisionObject(m, fcl.Transform())


def _crop(V: np.ndarray, T: np.ndarray, lo: np.ndarray, hi: np.ndarray) -> np.ndarray:
    tv = V[T]
    keep = np.all(tv.max(axis=1) >= lo, axis=1) & np.all(tv.min(axis=1) <= hi, axis=1)
    return T[keep]


def _closest(obj, pts: np.ndarray):
    """Distance from each point to the mesh of ``obj``, the closest point on
    it (world; ``obj`` has the identity transform) and that triangle."""
    req = fcl.DistanceRequest(enable_nearest_points=True)
    sph = fcl.Sphere(_RS)
    ds, qs = np.empty(len(pts)), np.empty((len(pts), 3))
    tri = np.empty(len(pts), dtype=np.int64)
    for i, p in enumerate(pts):
        res = fcl.DistanceResult()
        d = fcl.distance(fcl.CollisionObject(sph, fcl.Transform(np.eye(3), p)), obj, req, res) + _RS
        a, b = (np.asarray(x, dtype=float) for x in res.nearest_points)
        qs[i] = a if abs(np.linalg.norm(a - p) - d) < abs(np.linalg.norm(b - p) - d) else b
        ds[i] = d
        tri[i] = max(res.b1, res.b2)                 # the sphere is primitive -1
    return ds, qs, tri


def _face_normals(V: np.ndarray, T: np.ndarray) -> np.ndarray:
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-30)[:, None]


def _on_face(q: np.ndarray, V: np.ndarray, T: np.ndarray, tri: np.ndarray, eps: float = 1e-3):
    """True where the closest point ``q`` lies inside its triangle (not on
    an edge or a corner of it)."""
    a, b, c = V[T[tri, 0]], V[T[tri, 1]], V[T[tri, 2]]
    v0, v1, v2 = b - a, c - a, q - a
    d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
    d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
    den = np.maximum(d00 * d11 - d01 * d01, 1e-30)
    w1 = (d11 * d20 - d01 * d21) / den
    w2 = (d00 * d21 - d01 * d20) / den
    return np.minimum(np.minimum(w1, w2), 1.0 - w1 - w2) > eps


FACE_ALIGN = 0.95         # a gap counts only where it closes square to a face (see bearing_probes)
PROBE_STEP = 1.5          # mm: faces are sampled this densely (a flat face has few vertices)


def _dense(V: np.ndarray, T: np.ndarray, step: float = PROBE_STEP) -> np.ndarray:
    """Points on the triangles of a mesh, no further than ``step`` apart
    (the vertices plus a barycentric grid on every large triangle)."""
    pts = [V[np.unique(T)]]
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    edge = np.max(np.stack([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1),
                            np.linalg.norm(a - c, axis=1)]), axis=0)
    n = np.ceil(edge / step).astype(int)
    for k in np.unique(n[n > 1]):
        sel = n == k
        ij = np.array([(i, j) for i in range(k + 1) for j in range(k + 1 - i)
                       if 0 < i + j < k + 1 and not (i == 0 and j == 0)], dtype=float) / k
        w1, w2 = ij[:, 0][None, :, None], ij[:, 1][None, :, None]
        A_, B_, C_ = a[sel][:, None], b[sel][:, None], c[sel][:, None]
        pts.append((A_ + w1 * (B_ - A_) + w2 * (C_ - A_)).reshape(-1, 3))
    return np.unique(np.round(np.vstack(pts), 6), axis=0)


def _gap_rows(moving: list, fixed_names: tuple, cfg: Config, cache: dict, rows: dict) -> None:
    """Append gap probes between moving meshes [(body, world vertices,
    triangles)] and the fixed parts ``fixed_names`` to ``rows`` (world)."""
    lo = np.min([m[1].min(axis=0) for m in moving], axis=0) - D_MAX
    hi = np.max([m[1].max(axis=0) for m in moving], axis=0) + D_MAX
    for fi, fname in enumerate(fixed_names):
        if fname not in cache:
            V, T = _mesh(fname, cfg)
            Tc = _crop(V, T, lo, hi)
            cache[fname] = None if len(Tc) == 0 else (_bvh(V, Tc), _dense(V, Tc),
                                                       _face_normals(V, Tc), V, Tc)
        if cache[fname] is None:
            continue
        fobj, fverts, fnorm, fV, fT = cache[fname]
        for body, Vw, T in moving:
            Tn = _crop(Vw, T, fverts.min(axis=0) - D_MAX, fverts.max(axis=0) + D_MAX)
            mpts = _dense(Vw, Tn) if len(Tn) else np.zeros((0, 3))
            P1 = N1 = G1 = np.zeros((0, 3))
            if len(mpts):
                d, q, t = _closest(fobj, mpts)               # moving point -> fixed face
                N1 = (q - mpts) / d[:, None]
                ok = ((d < D_MAX) & (np.abs(np.sum(N1 * fnorm[t], axis=1)) >= FACE_ALIGN)
                      & _on_face(q, fV, fT, t))
                P1, N1, G1 = mpts[ok], N1[ok], d[ok]
            fv = fverts[np.all(fverts >= Vw.min(axis=0) - D_MAX, axis=1) &
                        np.all(fverts <= Vw.max(axis=0) + D_MAX, axis=1)]
            P2 = N2 = np.zeros((0, 3))
            G2 = np.zeros(0)
            if len(fv):
                mobj = _bvh(Vw, T)
                mnorm = _face_normals(Vw, T)
                d, q, t = _closest(mobj, fv)                 # fixed vertex -> moving face
                N2 = (fv - q) / d[:, None]
                ok = ((d < D_MAX) & (np.abs(np.sum(N2 * mnorm[t], axis=1)) >= FACE_ALIGN)
                      & _on_face(q, Vw, T, t))
                P2, N2, G2 = q[ok], N2[ok], d[ok]
            Gv = np.concatenate([np.ravel(G1), G2])
            rows["P"].append(np.vstack([P1.reshape(-1, 3), P2]))
            rows["N"].append(np.vstack([N1.reshape(-1, 3), N2]))
            rows["G"].append(Gv)
            rows["body"].append(np.full(len(Gv), body))
            rows["fixed"].append(np.full(len(Gv), fi))


_PROBES: dict = {}


def _to_crank(rows: dict, cfg: Config) -> dict:
    """Probes in the crank frame; repeats (the phases of a turning part, the
    shared edges of sampled triangles) merged, keeping the smallest gap."""
    Li = np.linalg.inv(crank_frame(cfg))
    out = {k: np.concatenate(v) if len(v) else np.zeros((0,)) for k, v in rows.items()}
    out["P"] = F.apply(Li, out["P"])
    out["N"] = out["N"] @ Li[:3, :3].T
    key = np.c_[np.round(out["P"], 1), np.round(out["N"], 2), out["body"], out["fixed"]]
    order = np.argsort(out["G"], kind="stable")
    _, first = np.unique(key[order], axis=0, return_index=True)
    keep = np.sort(order[first])
    return {k: v[keep] for k, v in out.items()}


def bearing_probes(cfg: Config = CFG, n_phase: int = 3) -> dict:
    """Linearised gap constraints between the crank train (pinion, sleeve,
    shaft: bodies 0, 1, 2) and the parts that hold it (stand, hood), from
    the meshes at the nominal pose: every vertex of a moving part within
    ``D_MAX`` of a fixed part (and every fixed vertex within ``D_MAX`` of a
    moving part) gives a point ``P``, the unit direction ``N`` in which
    that gap closes and the gap ``G`` (crank frame).  Only gaps that meet
    the inside of a face, square to it, are kept (|N . face normal| >=
    ``FACE_ALIGN``): a corner facing an edge (e.g. a toe tooth tip beside
    the top of the cheek, which it passes with its axial gap) would
    linearise to a false wall.  Real edge contacts are kept from the other
    side (the edge's vertices meet a face of the other part).  The shaft
    turns, so poses one tooth pitch apart are pooled."""
    from . import analysis  # noqa: F401  (registers the stand's check bodies)
    key = ("crank", id(cfg), n_phase)
    if key in _PROBES:
        return _PROBES[key]
    pitch = 2.0 * math.pi / cfg.gear.z_pinion
    cache: dict = {}
    rows = {k: [] for k in ("P", "N", "G", "body", "fixed")}
    for k in range(n_phase):
        parts = {p.part: p for p in A.build(k * pitch / n_phase, cfg)}
        moving = []
        for body, name in enumerate(_MOVING):
            V, T = _mesh(name, cfg)
            pose = parts[name].pose
            moving.append((body, V @ pose[:3, :3].T + pose[:3, 3], T))
        _gap_rows(moving, _FIXED, cfg, cache, rows)
    _PROBES[key] = _to_crank(rows, cfg)
    return _PROBES[key]


def _feature(x: float, nx: float, body: int, st: dict) -> str:
    if body == 0:
        return "pinion end face on the cheek" if abs(nx) > 0.7 else "spigot in the cheek bearing"
    if body == 2:
        return "crank shaft"
    if x > st["tower1"] - 0.05 and abs(nx) > 0.3:
        return "sleeve cone flange on the tower's outer edge"
    if abs(nx) > 0.7:
        return "sleeve flange on the tower's inner face"
    return "sleeve journal in the tower bearing"


# small-motion variables of the crank train (crank frame):
#   shaft  t = (tx, ty, tz), tilt wy, yaw wz          (its turn about x is the drive)
#   pinion on the shaft: shift (uy, uz), rock (py, pz) about its bore centre, inside the hex play
#   sleeve on the shaft: shift (vy, vz), rock (qy, qz) about its bore centre, slide s along it
# (the hood does not move: its key drives it into the tower's V and holds it there)
IX = dict(t=0, wy=3, wz=4, u=5, p=7, v=9, q=11, s=13, h=14)   # h: the hood's axial shift
NVAR = 15
_W = np.array([1.0, 1.0, 1.0, 20.0, 20.0, 1.0, 1.0, 20.0, 20.0, 1.0, 1.0, 20.0, 20.0, 1.0, 1.0])
                                                          # rad weighted by a 20 mm lever


def _linprog(c, A_ub, b_ub, bounds):
    """``scipy.optimize.linprog`` with HiGHS; if the default HiGHS driver
    returns no solution (it can stop with an unset status on degenerate
    problems), the dual simplex and then the interior-point driver are
    tried on the same problem."""
    from scipy.optimize import linprog
    r = None
    for method in ("highs", "highs-ds", "highs-ipm"):
        r = linprog(c, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method=method)
        if r.status == 0:
            return r
    raise RuntimeError(f"crank pose LP failed: {r.message}")


def _solve_pose(stages, Ab, bb, bounds, cfg: Config) -> tuple[np.ndarray, float]:
    """Lexicographic LP: maximise each stage objective in turn, keeping the
    earlier ones at their given fraction of their optimum; then the
    smallest motion (weighted L1) that keeps them all."""
    A_ub, b_ub = Ab.copy(), bb.copy()
    opt = None
    for c, frac in stages:
        r = _linprog(-c, A_ub, b_ub, bounds)
        opt = float(c @ r.x)
        A_ub = np.vstack([A_ub, -c])
        b_ub = np.append(b_ub, -(opt - (1.0 - frac) * abs(opt)) + 1e-9)
    n = Ab.shape[1]
    A2 = np.block([[A_ub, np.zeros((len(A_ub), n))],
                   [np.eye(n), -np.eye(n)], [-np.eye(n), -np.eye(n)]])
    b2 = np.concatenate([b_ub, np.zeros(2 * n)])
    r = _linprog(np.concatenate([np.zeros(n), _W]), A2, b2, list(bounds) + [(0, None)] * n)
    return r.x[:n], opt


def _rows_moving(P: np.ndarray, N: np.ndarray, body: np.ndarray, cp: np.ndarray,
                 cq: np.ndarray) -> np.ndarray:
    """Rows N . (displacement of point P of its body) in the variables."""
    R = np.zeros((len(P), NVAR))
    PxN = np.cross(P, N)
    R[:, 0:3] = N
    R[:, IX["wy"]], R[:, IX["wz"]] = PxN[:, 1], PxN[:, 2]
    pin, slv = body == 0, body == 1
    QxN = np.cross(P - cp, N)
    R[pin, IX["u"]], R[pin, IX["u"] + 1] = N[pin, 1], N[pin, 2]
    R[pin, IX["p"]], R[pin, IX["p"] + 1] = QxN[pin, 1], QxN[pin, 2]
    QxN = np.cross(P - cq, N)
    R[slv, IX["v"]], R[slv, IX["v"] + 1] = N[slv, 1], N[slv, 2]
    R[slv, IX["q"]], R[slv, IX["q"] + 1] = QxN[slv, 1], QxN[slv, 2]
    R[slv, IX["s"]] = N[slv, 0]
    return R


def _hex_rows(x_ends, centre_x: float, iu: int, ir: int, play: float, margin: float):
    """Play of a hex fit for any shaft angle: the relative shift at both
    ends of the bore stays inside a ``HEX_SIDES``-gon round the hexagon's
    corner circle (radius play / cos 30 deg)."""
    rows, rhs = [], []
    rad = play / math.cos(math.pi / 6.0) - margin
    for x in x_ends:
        dx = x - centre_x
        for k in range(HEX_SIDES):
            a = 2.0 * math.pi * k / HEX_SIDES
            ny, nz = math.cos(a), math.sin(a)
            r = np.zeros(NVAR)
            r[iu], r[iu + 1] = ny, nz                 # shift
            r[ir], r[ir + 1] = -nz * dx, ny * dx      # rock (y, z) moves the end by (+rz dx, -ry dx)
            rows.append(r)
            rhs.append(rad)
    return rows, rhs


_CASES: dict = {}


COMB_DEG = (30, 60, 120, 150, 210, 240, 300, 330)   # tilt/yaw mixes between the pure ones


_LP: dict = {}


def _crank_lp(cfg: Config, margin: float) -> dict:
    """The crank-extreme linear programme's constraints (cached): gap rows
    from the probes, the hex plays, the sleeve's slide, the hood's axial
    play between its steps (the hood is clamped in the tower by its key but
    sits anywhere within ``stand.HOOD_FIT`` along the crank, so every gap to
    the hood moves with it), and the objective vectors."""
    key = (id(cfg), round(margin, 6))
    if key in _LP:
        return _LP[key]
    from . import stand as S
    pr = bearing_probes(cfg)
    st, f = D.stations(cfg), cfg.fits
    L = crank_frame(cfg)
    Li = np.linalg.inv(L)
    lx = L[0, 3]
    cp = np.array([0.5 * (st["spig0"] + st["hub1"]) - lx, 0.0, 0.0])      # pinion bore centre
    cq = np.array([0.5 * (st["sleeve0"] + st["sleeve1"]) - lx, 0.0, 0.0])  # sleeve bore centre
    Ab = _rows_moving(pr["P"], pr["N"], pr["body"].astype(int), cp, cq)
    hood = pr["fixed"].astype(int) == _FIXED.index("crank_cap")
    Ab[hood, IX["h"]] = -pr["N"][hood, 0]             # the hood moving +x closes gaps with N_x < 0
    bb = pr["G"] - margin
    tags = ["probe"] * len(pr["G"])
    # hex plays: internal fits are not seen by the mesh sweeps, so a positive
    # ``margin`` (poses kept short of contact for the meshes) does not shrink
    # them; a negative one (the envelope) widens them like every other clearance
    m_int = min(margin, 0.0)
    for ends, centre, iu, ir, tag in (((st["spig0"], st["hub1"]), cp[0] + lx, IX["u"], IX["p"],
                                       "pinion rocks on the hex shaft"),
                                      ((st["sleeve0"], st["sleeve1"]), cq[0] + lx, IX["v"], IX["q"],
                                       "sleeve rocks on the hex shaft")):
        rows, rhs = _hex_rows(ends, centre, iu, ir, f.hex, m_int)
        Ab = np.vstack([Ab, rows])
        bb = np.concatenate([bb, rhs])
        tags += [tag] * len(rhs)
    bounds = [(None, None)] * NVAR
    bounds[IX["s"]] = (margin - (st["sleeve0"] - st["hub1"]), (st["arm0"] - st["sleeve1"]) - margin)
    hp = max(S.HOOD_FIT - margin, 0.0)
    bounds[IX["h"]] = (-hp, hp)
    g = G.pinion_geom(cfg)
    a_mid = 0.5 * (g.a_inner + g.a_outer)
    pm = np.array([a_mid * math.cos(g.gamma) - lx, 0.0, a_mid * math.sin(g.gamma)])
    UZ = np.zeros(NVAR); UZ[2] = 1; UZ[IX["wy"]] = -pm[0]; UZ[IX["u"] + 1] = 1; UZ[IX["p"]] = -(pm[0] - cp[0])
    UY = np.zeros(NVAR); UY[1] = 1; UY[IX["wz"]] = pm[0]; UY[IX["u"]] = 1; UY[IX["p"] + 1] = pm[0] - cp[0]
    WY = np.zeros(NVAR); WY[IX["wy"]] = 1; WY[IX["p"]] = 1         # tilt: spigot towards the ring
    WZ = np.zeros(NVAR); WZ[IX["wz"]] = 1; WZ[IX["p"] + 1] = 1     # yaw
    TX = np.zeros(NVAR); TX[0] = 1                                 # end float, outwards
    out = dict(pr=pr, st=st, L=L, Li=Li, lx=lx, cp=cp, cq=cq, Ab=Ab, bb=bb, tags=tags,
               bounds=bounds, pm=pm, UZ=UZ, UY=UY, WY=WY, WZ=WZ, TX=TX)
    _LP[key] = out
    return out


def _mix(lp: dict, a_deg: float) -> np.ndarray:
    """Objective: a tilt/yaw mix ``a_deg`` (0 = tilt, spigot towards the
    ring; 90 = yaw)."""
    a = math.radians(a_deg)
    return math.cos(a) * lp["WY"] + math.sin(a) * lp["WZ"]


def _pose_case(lp: dict, stages, cfg: Config) -> CrankPose:
    """Solve one case and turn the solution into a CrankPose."""
    v, _ = _solve_pose(stages, lp["Ab"], lp["bb"], lp["bounds"], cfg)
    L, Li, cp, cq, st, pr = lp["L"], lp["Li"], lp["cp"], lp["cq"], lp["st"], lp["pr"]

    def pose(T, W):
        ang = float(np.linalg.norm(W))
        R = F.rot(W / ang, ang) if ang > 1e-12 else np.eye(4)
        return L @ F.trans(T) @ R @ Li
    t = v[0:3]
    w = np.array([0.0, v[IX["wy"]], v[IX["wz"]]])
    u = np.array([0.0, v[IX["u"]], v[IX["u"] + 1]])
    ph = np.array([0.0, v[IX["p"]], v[IX["p"] + 1]])
    vv = np.array([v[IX["s"]], v[IX["v"]], v[IX["v"] + 1]])
    ps = np.array([0.0, v[IX["q"]], v[IX["q"] + 1]])
    hx = float(v[IX["h"]])
    shaft = pose(t, w)
    pinion = pose(t + u - np.cross(ph, cp), w + ph)
    sleeve = pose(t + vv - np.cross(ps, cq), w + ps)
    hood = L @ F.trans([hx, 0.0, 0.0]) @ Li
    slack = lp["Ab"] @ v - lp["bb"]
    act = np.nonzero(slack > -2e-3)[0]
    limits = set()
    n_pr = len(pr["G"])
    lx = lp["lx"]
    for i in act:
        if i < n_pr:
            limits.add(f"{_feature(pr['P'][i, 0] + lx, pr['N'][i, 0], int(pr['body'][i]), st)}"
                       f" ({_FIXED[int(pr['fixed'][i])].split('@')[0].replace('crank_cap', 'hood')})")
        else:
            limits.add(lp["tags"][i])
    b = lp["bounds"]
    s = v[IX["s"]]
    if abs(s - b[IX["s"]][0]) < 2e-3:
        limits.add("pinion hub on the sleeve flange")
    if abs(s - b[IX["s"]][1]) < 2e-3:
        limits.add("crank arm on the sleeve")
    if b[IX["h"]][1] > 0 and abs(abs(hx) - b[IX["h"]][1]) < 2e-3:
        limits.add("hood against its step")
    pm = lp["pm"]
    u_pm = np.array([t[0] + w[1] * pm[2] + ph[1] * pm[2],
                     t[1] + w[2] * pm[0] + u[1] + ph[2] * (pm[0] - cp[0]),
                     t[2] - w[1] * pm[0] + u[2] - ph[1] * (pm[0] - cp[0])])
    return CrankPose(pinion, sleeve, hood, dict(
        pitch_point_mm=[round(float(x), 4) for x in u_pm], end_float_mm=round(float(t[0]), 4),
        tilt_deg=round(math.degrees(w[1] + ph[1]), 4), yaw_deg=round(math.degrees(w[2] + ph[2]), 4),
        pinion_rock_deg=round(math.degrees(float(np.hypot(ph[1], ph[2]))), 4),
        sleeve_rock_deg=round(math.degrees(float(np.hypot(ps[1], ps[2]))), 4),
        sleeve_slide_mm=round(float(s), 4), hood_shift_mm=round(hx, 4),
        limited_by=sorted(limits)), shaft)


def mix_case(cfg: Config, a_deg: float, margin: float, out: bool = False) -> CrankPose:
    """One tilt/yaw mix extreme at ``a_deg`` (free float, or full outward
    float first), with the same programme as ``crank_cases``."""
    lp = _crank_lp(cfg, margin)
    stages = [(lp["TX"], .999), (_mix(lp, a_deg), .999)] if out else [(_mix(lp, a_deg), .999)]
    return _pose_case(lp, stages, cfg)


def crank_pose(name: str, cfg: Config = CFG, margin: float = 0.0) -> CrankPose:
    """A crank extreme by name: one of ``crank_cases``, or ``dir_<a>`` /
    ``dir_<a>_out`` for a tilt/yaw mix at ``a`` degrees (``mix_case``), as
    the direction refinement of the mesh check uses them."""
    cc = crank_cases(cfg, margin)
    if name in cc:
        return cc[name]
    if not name.startswith("dir_"):
        raise KeyError(name)
    key = (id(cfg), round(margin, 6), name)
    if key not in _DIRS:
        a = name[4:].removesuffix("_out")
        _DIRS[key] = mix_case(cfg, float(a), margin, out=name.endswith("_out"))
    return _DIRS[key]


_DIRS: dict = {}


def direction_of(name: str):
    """(family, angle in degrees) of a tilt/yaw extreme -- family "free"
    (free float) or "out" (full outward float first) -- or None."""
    pure = {"tilt_spigot_up": ("free", 0), "yaw_plus": ("free", 90), "tilt_spigot_down": ("free", 180),
            "yaw_minus": ("free", 270), "float_out_tilt_up": ("out", 0), "float_out_tilt_down": ("out", 180)}
    if name in pure:
        return pure[name]
    for pre in ("comb_", "dir_"):
        if name.startswith(pre):
            a = name[len(pre):]
            return ("out", float(a[:-4])) if a.endswith("_out") else ("free", float(a))
    return None


def crank_cases(cfg: Config = CFG, margin: float = 0.0) -> dict:
    """Extreme positions of the crank train inside its clearances.

    Bodies: the hex shaft (three translations, tilt, yaw: its turning is
    the drive); the pinion on it, free to shift and rock inside its hex
    bore's play; the sleeve, free to shift, rock and slide along the shaft
    between the pinion hub and the crank arm.  The stand and the hood hold
    them; the hood itself is clamped in the tower by its key, but may sit
    anywhere within its steps' play along the crank.  Each case extremises
    one motion of the pinion -- its pitch point, a tilt, a yaw, a mix of
    tilt and yaw every 30 deg (``COMB_DEG``), the end float, or the end
    float and then a tilt or a tilt/yaw mix -- subject to every gap staying
    >= ``margin`` (linearised gap constraints from the meshes, see
    ``bearing_probes``; hex plays analytically; second order error < 0.01
    mm), then takes the smallest motion that reaches it.  Returns name ->
    CrankPose."""
    key = (id(cfg), round(margin, 6))
    if key in _CASES:
        return _CASES[key]
    lp = _crank_lp(cfg, margin)
    UZ, UY, WY, WZ, TX = lp["UZ"], lp["UY"], lp["WY"], lp["WZ"], lp["TX"]
    spec = {"crank_up": [(UZ, .999)], "crank_down": [(-UZ, .999)],
            "crank_side_plus": [(UY, .999)], "crank_side_minus": [(-UY, .999)],
            "tilt_spigot_up": [(WY, .999)], "tilt_spigot_down": [(-WY, .999)],
            "yaw_plus": [(WZ, .999)], "yaw_minus": [(-WZ, .999)],
            "crank_in": [(-TX, .999)], "crank_out": [(TX, .999)]}
    for tn, tc in (("tilt_spigot_up", WY), ("tilt_spigot_down", -WY)):
        spec[tn + "_in"] = [(tc, 0.7), (-TX, .999)]
        spec[tn + "_out"] = [(tc, 0.7), (TX, .999)]
    for fn, fc in (("float_out", TX), ("float_in", -TX)):          # full float, then tilt
        spec[fn + "_tilt_up"] = [(fc, .999), (WY, .999)]
        spec[fn + "_tilt_down"] = [(fc, .999), (-WY, .999)]
    for a in COMB_DEG:                                             # tilt and yaw together
        spec[f"comb_{a:03d}"] = [(_mix(lp, a), .999)]
        spec[f"comb_{a:03d}_out"] = [(TX, .999), (_mix(lp, a), .999)]
    out = {name: _pose_case(lp, stages, cfg) for name, stages in spec.items()}
    _CASES[key] = out
    return out


def pitch_point_world(cfg: Config = CFG) -> np.ndarray:
    """Mid-face pitch point of the mesh (world)."""
    g = G.pinion_geom(cfg)
    a = 0.5 * (g.a_inner + g.a_outer)
    RW = F.rotor_to_world(cfg)
    return (F.crank_axis_world(cfg) + a * math.cos(g.gamma) * np.array([1.0, 0.0, 0.0])
            + a * math.sin(g.gamma) * RW[:3, 2])


def mesh_shift(crank_delta: np.ndarray, ring_delta: np.ndarray, cfg: Config = CFG) -> float:
    """How far the pinion's pitch point moves along the pitch line (yr)
    relative to the ring's, mm."""
    pm = pitch_point_world(cfg)
    return float((F.apply(crank_delta, pm) - F.apply(ring_delta, pm)) @ F.rotor_to_world(cfg)[:3, 1])


def ring_lag(crank_delta: np.ndarray, ring_delta: np.ndarray, cfg: Config = CFG) -> float:
    """Rotor angle (rad) that centres the teeth in their backlash again: the
    rotor is free to turn, so it simply follows a sideways shift."""
    g = G.ring_geom(cfg)
    return mesh_shift(crank_delta, ring_delta, cfg) / (0.5 * (g.a_inner + g.a_outer) * math.sin(g.gamma))


def pinion_offset(crank_delta: np.ndarray, ring_delta: np.ndarray, cfg: Config = CFG) -> float:
    """The same centring as a turn of the pinion (rad; turning the pinion
    by +d moves its pitch point by -r d along yr)."""
    g = G.pinion_geom(cfg)
    return mesh_shift(crank_delta, ring_delta, cfg) / (0.5 * (g.a_inner + g.a_outer) * math.sin(g.gamma))


def pose_kwargs(cp: CrankPose, cfg: Config = CFG, margin: float = 0.0,
                envelope: float = 0.0) -> dict:
    """``assembly.build`` keywords for a crank pose, with the rotor where it
    then rests (rollers back in their fits, widened by ``envelope``) and
    turned to centre the teeth in their backlash."""
    rd = ring_follow(cp.crank, cfg, margin=margin, envelope=envelope)[0]
    return dict(crank_delta=cp.crank, shaft_delta=cp.shaft, sleeve_delta=cp.sleeve,
                hood_delta=cp.hood, ring_delta=rd, lag=ring_lag(cp.crank, rd, cfg),
                roller_seat=roller_seat(cfg, envelope))
