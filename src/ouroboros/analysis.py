"""Exact (OpenCascade) verification on the real solids: gear mesh
conjugacy/backlash (nominal and over the drive's tolerance poses), the
bearer contact, surface clearances of the contact pairs, static joints.

Pair classes for the clearance checks (parts of one rigid group never move
relative to each other and are checked once by ``static_check``):
  contact  ring V rim on a V roller; pinion teeth + bearer on the ring.
           Penetration is a failure; the surfaces that are NOT the contact
           are measured exactly by ``surface_clearances``.
  fit      designed running fits (spigot, journal sleeve, cross pin in the
           cheek / tower / hood): distance >= ``FIT_MIN``.
  guard    rim in the tower notch / bottom catcher (``stand@guards``):
           distance >= ``GUARD_MIN``; they never touch in service.
  None     everything else: >= 1.0 mm nominal, >= 0.5 mm in tolerance poses.
The stand is checked as two bodies: ``stand@guards`` (inside
``stand.guard_region``) and ``stand@main`` (the rest), so the ring is
measured against the whole stand, not excused from it.
"""
from __future__ import annotations

import itertools
import math

import cadquery as cq
import numpy as np

from . import assembly as A
from . import frames as F
from . import kinematics as K
from .config import CFG, Config

RING = ("track_ring", "rig_ring")
STAND = ("stand", "rig_stand")
STANDS = tuple(f"{s}@{z}" for s in STAND for z in ("main", "guards"))
HOUSING = STANDS + ("crank_cap",)
CONTACT = ({frozenset(("roller", r)) for r in RING} | {frozenset(("pinion", r)) for r in RING})
FIT = {frozenset((c, h)) for c in ("crank_sleeve", "pinion", "pin_shaft") for h in HOUSING}
GUARD = {frozenset((r, s)) for r in RING for s in STANDS if s.endswith("@guards")}
FIT_MIN = 0.10          # mm: running fits are 0.15-0.20 by design
GUARD_MIN = 0.15        # mm: notch 0.75 / 1.40, catcher 1.0 normal clearance by design
SURFACE_MIN = 0.20      # mm: non-contact surfaces of the contact pairs


def classify(p, q, cfg: Config = CFG) -> str | None:
    key = frozenset((p.part, q.part))
    if p.group == q.group:
        return "rigid"
    if key in CONTACT:
        return "contact"
    if key in FIT:
        return "fit"
    if key in GUARD:
        return "guard"
    return None


def required_min(cls: str | None, tolerance_case: bool = False) -> float:
    return {"contact": 0.0, "fit": FIT_MIN, "guard": GUARD_MIN}.get(
        cls, 0.5 if tolerance_case else 1.0)


def _split_stand(name: str):
    def build(cfg: Config):
        from . import stand as S
        base, zone = name.split("@")
        shape = A.part_shape(base, cfg)
        reg = S.guard_region(cfg)
        res = shape.intersect(reg) if zone == "guards" else shape.cut(reg)
        return res.clean()
    return build


for _n in STANDS:
    A.EXTRA_BUILDERS[_n] = _split_stand(_n)


def expand_for_check(parts: list) -> list:
    """Replace each stand instance by its two check bodies."""
    out = []
    for p in parts:
        if p.part in STAND:
            for z in ("main", "guards"):
                out.append(A.PartInst(p.pid if z == "main" else p.pid + "g", f"{p.part}@{z}",
                                      p.pose, p.color, p.moving, p.group))
        else:
            out.append(p)
    return out


def interference_volume(sa, sb) -> float:
    try:
        c = sa.intersect(sb)
        return float(c.Volume()) if c.isValid() else float("nan")
    except Exception:
        return float("nan")


def _free_play(make_b, shape_a, limit: float, vol_tol: float = 1e-4, iters: int = 11):
    """Bisection on the extra rotation of B (either sense) until it starts
    to interfere with A.  Returns (plus, minus) in rad."""
    out = []
    for sgn in (+1, -1):
        lo, hi = 0.0, limit
        for _ in range(iters):
            mid = 0.5 * (lo + hi)
            if interference_volume(shape_a, make_b(sgn * mid)) > vol_tol:
                hi = mid
            else:
                lo = mid
        out.append(lo)
    return tuple(out)


_TEETH: dict = {}
ROOT_SKIN = math.radians(0.6)     # gear body skin below the root cone, added to the teeth
TIP_MIN = 0.10                    # mm: tip clearance at every crank extreme (0.375 drawn)


def ring_root_start(cfg: Config = CFG) -> float:
    """Cone distance where the ring body's root cone starts (inside the toe)."""
    from . import gears as G
    from . import track as TR
    gr = G.ring_geom(cfg)
    rho_i = TR.ring_profile(cfg)[1][0]
    return rho_i / math.sin(gr.gamma_f)


def ring_root_end(cfg: Config = CFG) -> float:
    """Cone distance where the ring's root cone meets its rear land."""
    from . import gears as G
    gr = G.ring_geom(cfg)
    return cfg.ring_land_gl / math.cos(gr.gamma_f)


def pinion_root_start(cfg: Config = CFG) -> float:
    """Cone distance where the pinion's root cone starts (its toe face)."""
    from . import drive as D
    from . import gears as G
    return D.stations(cfg)["pin0"] / math.cos(G.pinion_geom(cfg).gamma_f)


def teeth_solids(cfg: Config = CFG) -> tuple[list, cq.Shape, cq.Shape, cq.Shape]:
    """Teeth only, without the rest of the gear bodies (so the bearer cone,
    which is in rolling contact with the ring lip, does not enter the mesh
    booleans): a list of the ring's teeth (rotor frame) and the pinion's
    teeth (crank frame, with the heel tip relief), exactly as fused into
    the parts; then the two root lands, ``ROOT_SKIN`` of gear body below
    each root cone over the toothed face (the ring's as a sector around the
    mesh at rotor polar 0, rotor frame; the pinion's in the crank frame),
    so a tip that reaches the other gear's root counts as interference."""
    key = id(cfg)
    if key not in _TEETH:
        from . import gears as G
        gr, gp = G.ring_geom(cfg), G.pinion_geom(cfg)
        ring = [t.translate(cq.Vector(0, 0, cfg.apex_z)) for t in G.ring_teeth(cfg)]
        br = cfg.bearer
        pin = cq.Compound.makeCompound(G.pinion_teeth(cfg))
        rb, xb = br.pinion_a0 * math.sin(gp.gamma), br.pinion_a0 * math.cos(gp.gamma)
        relief = (cq.Workplane("XZ").polyline([(rb, xb), (rb + 6.0, xb - 6.0), (25.0, xb - 6.0),
                                              (25.0, xb)]).close()
                  .revolve(360, (0, 0, 0), (0, 1, 0)).val())
        rot = lambda sh: sh.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), 90.0)
        pin = rot(pin.cut(relief))
        pin_root = rot(_cone_band(gp.gamma_f - ROOT_SKIN, gp.gamma_f, pinion_root_start(cfg),
                                  br.pinion_a0))
        wedge = (cq.Workplane("XY").polyline([(0, 0), (90 * math.cos(math.radians(25)), -90 * math.sin(math.radians(25))),
                                              (90 * math.cos(math.radians(25)), 90 * math.sin(math.radians(25)))])
                 .close().extrude(80, both=True).val())
        ring_root = (_cone_band(gr.gamma_f - ROOT_SKIN, gr.gamma_f, ring_root_start(cfg),
                                ring_root_end(cfg))
                     .intersect(wedge).translate(cq.Vector(0, 0, cfg.apex_z)))
        _TEETH[key] = (ring, pin, ring_root, pin_root)
    return _TEETH[key]


def _ring_teeth_near_mesh(ring_teeth: list, pose: np.ndarray, cfg: Config = CFG,
                          half_deg: float = 22.0) -> cq.Shape:
    """Ring teeth whose centre lies within +/- half_deg of the mesh (rotor
    polar 0 in world terms), placed with ``pose``."""
    RWi = np.linalg.inv(F.rotor_to_world(cfg))
    keep = []
    n = len(ring_teeth)
    for k, t in enumerate(ring_teeth):
        c = F.apply(RWi @ pose, [60.0 * math.cos(2 * math.pi * k / n),
                                 60.0 * math.sin(2 * math.pi * k / n), 0.0])
        if abs(math.degrees(math.atan2(c[1], c[0]))) < half_deg:
            keep.append(t.moved(F.to_location(pose)))
    return cq.Compound.makeCompound(keep)


def mesh_state(phi: float, cfg: Config = CFG, crank_delta=None, ring_delta=None,
               play: bool = True, offset: float = 0.0) -> dict:
    """Interference and free play of the teeth at crank angle ``phi`` with
    the crank and the rotor displaced by small world motions.  ``offset``
    (rad) turns the pinion from its kinematic angle, e.g. to centre it in
    its backlash again after a sideways shift (``tolerance.pinion_offset``):
    the rotor is free to turn, so a shift along the pitch line only moves
    the rotor a little; it cannot jam the mesh."""
    ring_teeth, pin_teeth, ring_root, pin_root = teeth_solids(cfg)
    I = np.eye(4)
    cd = I if crank_delta is None else crank_delta
    rd = I if ring_delta is None else ring_delta
    ax = F.crank_axis_world(cfg)
    base = F.frame([0.0, ax[1], ax[2]], [1, 0, 0], [0, 1, 0])
    R_ = _ring_teeth_near_mesh(ring_teeth, rd @ A.rotor_pose(phi, cfg), cfg)
    # root lands are solids of revolution: placed without the spin
    Rr = ring_root.moved(F.to_location(rd @ A.rotor_pose(0.0, cfg)))
    Pr = pin_root.moved(F.to_location(cd @ base))

    def make_b(d):
        return pin_teeth.moved(F.to_location(cd @ base @ F.rot(
            [1, 0, 0], K.crank_shaft_angle(phi, cfg) + offset + d)))

    B0 = make_b(0.0)
    root = interference_volume(Rr, B0) + interference_volume(R_, Pr)     # tip on a root land
    out = dict(phi_deg=math.degrees(phi), interference_mm3=interference_volume(R_, B0) + root,
               root_interference_mm3=root)
    if play:
        # design play is ~0.48 deg of crank per side; 1.6 deg brackets it with
        # shallow overlaps only (deep overlaps make the booleans very slow)
        plus, minus = _free_play(make_b, R_, math.radians(1.6), iters=8)
        out.update(play_plus_deg=math.degrees(plus), play_minus_deg=math.degrees(minus))
    return out


_TIPM: dict = {}


def _bvh(shape, tol: float = 0.005):
    import fcl
    verts, tris = shape.tessellate(tol, 0.1)
    V = np.array([v.toTuple() for v in verts], dtype=float)
    m = fcl.BVHModel()
    m.beginModel(len(V), len(tris))
    m.addSubModel(V, np.array(tris, dtype=np.int64))
    m.endModel()
    return m


def tip_clearance(phi: float, cfg: Config = CFG, crank_delta=None, ring_delta=None,
                  offset: float = 0.0) -> dict:
    """Tip clearance of the mesh: FCL distance from the ring's teeth near
    the mesh to the pinion's root land, and from the pinion's teeth to the
    ring's root land (0.005 mm tessellations), at crank angle ``phi`` with
    the crank and rotor displaced as in ``mesh_state``."""
    import fcl
    key = id(cfg)
    if key not in _TIPM:
        ring, pin, ring_root, pin_root = teeth_solids(cfg)
        _TIPM[key] = (_bvh(ring[0]), _bvh(pin), _bvh(ring_root), _bvh(pin_root))
    m_rt, m_pt, m_rr, m_pr = _TIPM[key]
    I = np.eye(4)
    cd = I if crank_delta is None else crank_delta
    rd = I if ring_delta is None else ring_delta
    ax = F.crank_axis_world(cfg)
    base = F.frame([0.0, ax[1], ax[2]], [1, 0, 0], [0, 1, 0])

    def obj(m, T):
        return fcl.CollisionObject(m, fcl.Transform(np.ascontiguousarray(T[:3, :3]),
                                                    np.ascontiguousarray(T[:3, 3])))

    def dist(a, b):
        return float(fcl.distance(a, b, fcl.DistanceRequest(), fcl.DistanceResult()))
    o_pt = obj(m_pt, cd @ base @ F.rot([1, 0, 0], K.crank_shaft_angle(phi, cfg) + offset))
    o_pr = obj(m_pr, cd @ base)
    o_rr = obj(m_rr, rd @ A.rotor_pose(0.0, cfg))
    RP = rd @ A.rotor_pose(phi, cfg)
    RWi = np.linalg.inv(F.rotor_to_world(cfg))
    n = cfg.gear.z_ring
    ring_tip = 1e9
    for k in range(n):
        Tk = RP @ F.rot([0, 0, 1], 2 * math.pi * k / n)
        c = F.apply(RWi @ Tk, [60.0, 0.0, 0.0])
        if abs(math.degrees(math.atan2(c[1], c[0]))) < 14.0:
            ring_tip = min(ring_tip, dist(obj(m_rt, Tk), o_pr))
    return dict(ring_tip_mm=ring_tip, pinion_tip_mm=dist(o_pt, o_rr))


def bevel_mesh_check(cfg: Config = CFG, n_phase: int = 5) -> dict:
    """Conjugacy / backlash test of the crank stage on the real tooth solids.

    For phases across one pinion tooth pitch: (1) interference volume at the
    nominal kinematic pose, (2) free play of the pinion in both senses with
    the rotor held.  Constant, symmetric free play == constant velocity
    ratio (no transmission error) and correct tooth phasing."""
    pitch = 2 * math.pi / cfg.gear.z_pinion
    rows = [mesh_state(k * pitch / n_phase, cfg) for k in range(n_phase)]
    tot = [r["play_plus_deg"] + r["play_minus_deg"] for r in rows]
    asym = [r["play_plus_deg"] - r["play_minus_deg"] for r in rows]
    return dict(rows=rows,
                design_backlash_crank_deg=math.degrees(cfg.gear.backlash / cfg.gear.r_pinion),
                play_mean_deg=float(np.mean(tot)), play_ripple_deg=float(np.ptp(tot)),
                transmission_error_deg=float(0.5 * np.ptp(asym)),
                max_interference_mm3=float(max(r["interference_mm3"] for r in rows)))


def bearer_check(cfg: Config = CFG, phis=(0.0, 0.1, 0.2)) -> dict:
    """The bearer cone and the ring lip at the nominal pose: in contact
    (distance ~0) without interference."""
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    ring, pin = A.part_shape("track_ring", cfg), A.part_shape("pinion", cfg)
    rows = []
    for phi in phis:
        Rs = ring.moved(F.to_location(A.rotor_pose(phi, cfg)))
        Ps = pin.moved(F.to_location(A.crank_pose(phi, cfg)))
        d = BRepExtrema_DistShapeShape(Rs.wrapped, Ps.wrapped)
        d.Perform()
        rows.append(dict(phi_deg=math.degrees(phi), distance_mm=float(d.Value()),
                         interference_mm3=interference_volume(Rs, Ps)))
    return dict(rows=rows, max_distance_mm=max(r["distance_mm"] for r in rows),
                max_interference_mm3=max(r["interference_mm3"] for r in rows))


def _mesh_case(name: str, cfg: Config, n_phase: int, play: bool, envelope: float,
               phase0: float = 0.013) -> dict:
    """One crank extreme of ``mesh_tolerance_check`` (``name`` as
    ``tolerance.crank_pose`` takes it), at ``n_phase`` mesh phases a tooth
    pitch apart / ``n_phase``, from ``phase0`` rad of crank."""
    from . import tolerance as TL
    pitch = 2 * math.pi / cfg.gear.z_pinion
    lip = zone_shapes(cfg)["track_ring"]["lip"]
    pin = A.part_shape("pinion", cfg)
    cp = TL.crank_pose(name, cfg, margin=-envelope)
    cd = cp.crank
    rd, info = TL.ring_follow(cd, cfg, margin=0.0, envelope=envelope)
    off = TL.pinion_offset(cd, rd, cfg)
    ph = [k * pitch / n_phase + phase0 for k in range(n_phase)]
    rows = [mesh_state(p, cfg, cd, rd, play=play, offset=off) for p in ph]
    tips = [tip_clearance(p, cfg, cd, rd, offset=off) for p in ph]
    P = {p.pid: p for p in A.build(0.0, cfg, crank_delta=cd, ring_delta=rd)}
    lip_vol = interference_volume(lip.moved(F.to_location(P["RNG-01"].pose)),
                                  pin.moved(F.to_location(P["PNN-01"].pose)))
    e = dict(info, **{k: v for k, v in cp.info.items() if k != "limited_by"},
             limited_by=cp.info["limited_by"], pinion_offset_deg=math.degrees(off),
             lip_interference_mm3=lip_vol,
             tip_clearance_mm=min(min(t["ring_tip_mm"], t["pinion_tip_mm"]) for t in tips),
             max_root_interference_mm3=max(r["root_interference_mm3"] for r in rows),
             max_interference_mm3=max(r["interference_mm3"] for r in rows))
    if play:
        e["min_play_deg"] = min(min(r["play_plus_deg"], r["play_minus_deg"]) for r in rows)
        e["mean_total_play_deg"] = float(np.mean([r["play_plus_deg"] + r["play_minus_deg"]
                                                  for r in rows]))
        e["play_by_phase_deg"] = [round(min(r["play_plus_deg"], r["play_minus_deg"]), 4) for r in rows]
    e["phases_rad"] = [round(p, 5) for p in ph]
    return e


def _mesh_case_default(args):
    """Worker entry (spawned process, default configuration)."""
    return _mesh_case(args[0], CFG, *args[1:])


REFINE_DEG = (-15, -10, -5, 5, 10, 15)                   # around each family's least-play directions
REFINE_CENTRES = 2                                         # ... the two with the least play
REFINE_PHASES = 9                                          # mesh phases at the worst case


def mesh_tolerance_check(cfg: Config = CFG, n_phase: int = 3, play: bool = True,
                         envelope: float = 0.05, workers: int = 3, refine: bool = True) -> dict:
    """Exact mesh at every extreme crank position inside its clearances,
    with the rotor where it then rests (on the bearer, or on the notch) and
    the teeth centred in their backlash.  The extremes are taken with every
    clearance ``envelope`` mm larger than drawn (print scatter, and the
    linearised contact model), so the check covers more than the drawing
    allows.  ``refine``: the tilt/yaw directions are sampled every 30 deg;
    round the two directions with the least play in each family (free
    float, full outward float) the mixes are then taken every 5 deg over
    +-15 deg (a vertex of the reachable tilt/yaw polygon lies within 15 deg
    of a sampled direction), and the case with the least play of all is
    re-run at ``REFINE_PHASES``
    mesh phases.  Cases run in ``workers`` spawned processes (default
    configuration only)."""
    from . import checkpoint as CK, tolerance as TL

    def run(jobs):
        # each case is saved as it finishes when a checkpoint is open (default configuration)
        keep = cfg is CFG and CK.active()
        out = [None] * len(jobs)
        todo = []
        for i, j in enumerate(jobs):
            found, v = CK.load(f"case mesh {j!r}") if keep else (False, None)
            if found:
                out[i] = v
            else:
                todo.append(i)
        if todo and workers > 1 and cfg is CFG:
            import multiprocessing as mp
            from concurrent.futures import ProcessPoolExecutor, as_completed
            with ProcessPoolExecutor(workers, mp_context=mp.get_context("spawn")) as ex:
                futs = {ex.submit(_mesh_case_default, jobs[i]): i for i in todo}
                for f in as_completed(futs):
                    i = futs[f]
                    out[i] = f.result()
                    if keep:
                        CK.save(f"case mesh {jobs[i]!r}", out[i])
        else:
            for i in todo:
                out[i] = _mesh_case(jobs[i][0], cfg, *jobs[i][1:])
                if keep:
                    CK.save(f"case mesh {jobs[i]!r}", out[i])
        return out
    names = list(TL.crank_cases(cfg, margin=-envelope))
    cases = dict(zip(names, run([(n, n_phase, play, envelope) for n in names])))
    refined = {}
    if refine and play:
        extra = []
        for fam in ("free", "out"):
            own = {TL.direction_of(n)[1]: n for n in cases
                   if TL.direction_of(n) and TL.direction_of(n)[0] == fam}
            centres = sorted(own, key=lambda a: cases[own[a]]["min_play_deg"])[:REFINE_CENTRES]
            for a0 in centres:
                for d in REFINE_DEG:
                    a = (a0 + d) % 360
                    name = f"dir_{a:03.0f}" + ("_out" if fam == "out" else "")
                    if a not in own and name not in extra:
                        extra.append(name)
            refined[fam] = dict(sampled_worst_deg=centres[0], centres_deg=centres,
                                sampled=sorted(own))
        cases.update(zip(extra, run([(n, n_phase, play, envelope) for n in extra])))
        worst = min(cases, key=lambda n: cases[n]["min_play_deg"])
        pitch = 2 * math.pi / cfg.gear.z_pinion
        k = REFINE_PHASES // n_phase
        more = run([(worst, n_phase, play, envelope, 0.013 + j * pitch / REFINE_PHASES)
                    for j in range(1, k)])
        allp = cases[worst]["play_by_phase_deg"] + [p for m in more for p in m["play_by_phase_deg"]]
        refined.update(added=extra, phases=dict(
            case=worst, n_phase=n_phase * k, min_play_deg=min(allp),
            max_interference_mm3=max([cases[worst]["max_interference_mm3"]]
                                     + [m["max_interference_mm3"] for m in more]),
            tip_clearance_mm=min([cases[worst]["tip_clearance_mm"]] + [m["tip_clearance_mm"] for m in more])))
    worst = min(cases.items(), key=lambda kv: kv[1].get("min_play_deg", 0.0))
    ph = refined.get("phases", {})
    return dict(cases=cases, worst_case=worst[0], envelope_mm=envelope, refinement=refined,
                max_interference_mm3=max([c["max_interference_mm3"] for c in cases.values()]
                                         + [ph.get("max_interference_mm3", 0.0)]),
                max_lip_interference_mm3=max(c["lip_interference_mm3"] for c in cases.values()),
                min_tip_clearance_mm=min([c["tip_clearance_mm"] for c in cases.values()]
                                         + [ph.get("tip_clearance_mm", math.inf)]),
                min_notch_gap_mm=min(c["notch_gap_mm"] for c in cases.values()),
                min_catcher_gap_mm=min(c["catcher_gap_mm"] for c in cases.values()),
                tip_required_mm=TIP_MIN,
                on_notch=[k for k, c in cases.items() if c["on_notch"]],
                min_play_deg=min([c.get("min_play_deg", 0.0) for c in cases.values()]
                                 + [ph.get("min_play_deg", math.inf)]))


def static_check(cfg: Config = CFG, margin: float = 1.5) -> list[dict]:
    """Pairs inside one rigid group (joints): interference volume must be
    zero -- every fit is modelled with its clearance."""
    parts = A.build(0.0, cfg)
    boxes = []
    for p in parts:
        bb = p.shape_world(cfg).BoundingBox()
        boxes.append((np.array([bb.xmin, bb.ymin, bb.zmin]), np.array([bb.xmax, bb.ymax, bb.zmax])))
    out = []
    for i, j in itertools.combinations(range(len(parts)), 2):
        p, q = parts[i], parts[j]
        if p.group != q.group:
            continue
        d = np.maximum(np.maximum(boxes[i][0] - boxes[j][1], boxes[j][0] - boxes[i][1]), 0.0)
        if float(np.linalg.norm(d)) > margin:
            continue
        v = interference_volume(p.shape_world(cfg), q.shape_world(cfg))
        out.append(dict(a=p.pid, b=q.pid, group=p.group, interference_mm3=v))
    return out


# ------------------------------------------------- surface clearances
def _cone_band(a1: float, a2: float, A1: float, A2: float, n: int = 9) -> cq.Shape:
    """Solid of revolution about +Z between the cones of half angle a1 < a2
    (rad, from +Z) and the spheres A1 < A2 about the origin.  The spherical
    ends are polygons of ``n`` chords (sagitta < 1 um over a tooth's depth),
    so a band ends where the teeth do; true spherical faces here make some
    booleans with the teeth fail silently."""
    P = lambda A, a: (A * math.sin(a), A * math.cos(a))
    ts = [a1 + (a2 - a1) * k / n for k in range(n + 1)]
    pts = [P(A2, t) for t in ts] + [P(A1, t) for t in reversed(ts)]
    return cq.Workplane("XZ").polyline(pts).close().revolve(360, (0, 0, 0), (0, 1, 0)).val()


_ZONES: dict = {}


def zone_shapes(cfg: Config = CFG) -> dict:
    """Contact zones of the contact pairs, each a sub-solid of its part in
    the part's own frame:  roller {groove, rest};  track_ring {rim, teeth,
    lip, rest};  pinion {teeth, bearer, rest}.  A zone may touch only its
    partner zone; everything else must keep ``SURFACE_MIN``."""
    key = id(cfg)
    if key in _ZONES:
        return _ZONES[key]
    from . import gears as G
    from . import track as TR
    t, br = cfg.track, cfg.bearer
    d = math.radians(0.3)
    roller = A.part_shape("roller", cfg)
    slab = cq.Solid.makeCylinder(30.0, 5.4, cq.Vector(0, 0, -2.7), cq.Vector(0, 0, 1))
    zones = {"roller": {"groove": roller.intersect(slab), "rest": roller.cut(slab)}}
    ring = A.part_shape("track_ring", cfg)
    gr = G.ring_geom(cfg)
    rim = (cq.Workplane("XZ").polyline([(t.r_out - 0.3, cfg.rim_z - 2.7), (80.0, cfg.rim_z - 2.7),
                                        (80.0, cfg.rim_z + 2.7), (t.r_out - 0.3, cfg.rim_z + 2.7)])
           .close().revolve(360, (0, 0, 0), (0, 1, 0)).val())
    # the teeth zones include each gear's whole root cone: a tip passing over
    # the mating root is the mesh's own tip clearance (``tip_clearance``)
    teeth = _cone_band(gr.gamma_f - d, gr.gamma_a + d, ring_root_start(cfg) + 0.02,
                       gr.a_outer + 0.05).translate(cq.Vector(0, 0, cfg.apex_z))
    lip = _cone_band(math.radians(75.5), gr.gamma + d,                 # lip with its relief
                     TR.lip_inner_radius(cfg) / math.sin(gr.gamma) - 0.1,
                     br.ring_a1 + 1.0).translate(cq.Vector(0, 0, cfg.apex_z))
    zones["track_ring"] = {"rim": ring.intersect(rim), "teeth": ring.intersect(teeth),
                           "lip": ring.intersect(lip), "rest": ring.cut(rim).cut(teeth).cut(lip)}
    pin = A.part_shape("pinion", cfg)
    gp = G.pinion_geom(cfg)
    rot = lambda s: s.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), 90.0)
    pteeth = rot(_cone_band(gp.gamma_f - d, gp.gamma_a + d, pinion_root_start(cfg) + 0.02,
                            br.pinion_a0 - 0.002))
    pbear = rot(_cone_band(gp.gamma_f - d, gp.gamma + d, br.pinion_a0, br.pinion_a1 + 0.05))
    zones["pinion"] = {"teeth": pin.intersect(pteeth), "bearer": pin.intersect(pbear),
                       "rest": pin.cut(pteeth).cut(pbear)}
    _ZONES[key] = zones
    return zones


PARTNERS = {("roller", "groove"): ("track_ring", "rim"),
            ("pinion", "teeth"): ("track_ring", "teeth"),
            ("pinion", "bearer"): ("track_ring", "lip")}


def _partner(part: str, zone: str, other: str) -> str | None:
    for (pa, za), (pb, zb) in PARTNERS.items():
        if (pa, za, pb) == (part, zone, other):
            return zb
        if (pb, zb, pa) == (part, zone, other):
            return za
    return None


_ZMESH: dict = {}


def _zone_model(part: str, zone: str, cfg: Config, tol: float = 0.01):
    """FCL model of a zone sub-solid (tessellated once, chordal tol ``tol``)."""
    import fcl
    key = (part, zone, id(cfg), tol)
    if key not in _ZMESH:
        shape = zone_shapes(cfg)[part][zone]
        verts, tris = shape.tessellate(tol, 0.1)
        V = np.array([v.toTuple() for v in verts], dtype=float)
        m = fcl.BVHModel()
        m.beginModel(len(V), len(tris))
        m.addSubModel(V, np.array(tris, dtype=np.int64))
        m.endModel()
        _ZMESH[key] = m
    return _ZMESH[key]


def _fcl_dist(ma, pa, mb, pb) -> tuple[float, tuple]:
    import fcl
    oa = fcl.CollisionObject(ma, fcl.Transform(np.ascontiguousarray(pa[:3, :3]),
                                               np.ascontiguousarray(pa[:3, 3])))
    ob = fcl.CollisionObject(mb, fcl.Transform(np.ascontiguousarray(pb[:3, :3]),
                                               np.ascontiguousarray(pb[:3, 3])))
    if fcl.collide(oa, ob, fcl.CollisionRequest(), fcl.CollisionResult()) > 0:
        return 0.0, ()
    res = fcl.DistanceResult()
    d = fcl.distance(oa, ob, fcl.DistanceRequest(enable_nearest_points=True), res)
    return float(d), tuple(round(float(v), 2) for v in res.nearest_points[0])


def surface_clearances(cfg: Config = CFG, phis=(0.0, 0.11), crank_delta=None,
                       ring_delta=None, lag=None, roller_seat=None) -> dict:
    """Distances between every zone of a contact pair and the zones of the
    other part it is NOT meant to touch (both rollers <-> ring, pinion <->
    ring), on 0.01 mm tessellations of the exact zone sub-solids.  Worst
    value over ``phis``; ``roller_seat`` as in ``assembly.build``."""
    zones = zone_shapes(cfg)
    I = np.eye(4)
    cd = I if crank_delta is None else crank_delta
    rd = I if ring_delta is None else ring_delta
    rows = {}
    for phi in phis:
        parts = {p.pid: p for p in A.build(phi, cfg, lag=lag, roller_seat=roller_seat)}
        poses = {"RNG-01": rd @ parts["RNG-01"].pose, "PNN-01": cd @ parts["PNN-01"].pose,
                 "ROL-01": parts["ROL-01"].pose, "ROL-02": parts["ROL-02"].pose}
        pairs = [("ROL-01", "roller", "RNG-01", "track_ring"),
                 ("ROL-02", "roller", "RNG-01", "track_ring"),
                 ("PNN-01", "pinion", "RNG-01", "track_ring")]
        for ida, pa, idb, pb in pairs:
            for (ia, part_a, ib, part_b) in ((ida, pa, idb, pb), (idb, pb, ida, pa)):
                for zone in zones[part_a]:
                    partner = _partner(part_a, zone, part_b)
                    for zb in zones[part_b]:
                        if zb == partner:
                            continue
                        dval, where = _fcl_dist(_zone_model(part_a, zone, cfg), poses[ia],
                                                _zone_model(part_b, zb, cfg), poses[ib])
                        key = f"{ia}:{zone} vs {ib}:{zb}"
                        if key not in rows or dval < rows[key]["distance_mm"]:
                            rows[key] = dict(distance_mm=dval, at=list(where),
                                             phi_deg=math.degrees(phi))
    worst = min(rows.items(), key=lambda kv: kv[1]["distance_mm"])
    return dict(rows=rows, min_mm=worst[1]["distance_mm"], worst=worst[0],
                required_mm=SURFACE_MIN, ok=worst[1]["distance_mm"] >= SURFACE_MIN,
                method="FCL distance on 0.01 mm tessellations of exact zone sub-solids")


_HZONES: dict = {}


def housing_zones(cfg: Config = CFG) -> dict:
    """N5: the pinion split for its housing pairs into its bearing surfaces
    ('stop': the spigot and the end face, a running fit) and the rest
    ('body': teeth, bearer, collar, hub), plus the tower part of the stand
    and the hood they run in (all in their own part frames)."""
    key = id(cfg)
    if key not in _HZONES:
        from . import drive as D
        from . import stand as S
        st = D.stations(cfg)
        pin = A.part_shape("pinion", cfg)
        stop = cq.Workplane("XY").box(200.0, 80.0, 80.0).translate((st["pin0"] + 0.3 - 100.0, 0, 0)).val()
        tb = S.tower_box(cfg)
        lo = np.array([tb["x0"] - 3.0, tb["y0"] - 3.0, cfg.layout.plinth_h])
        hi = np.array([tb["x1"] + 3.0, tb["y1"] + 3.0, tb["z_top"] + 3.0])
        crop = cq.Workplane("XY").box(*(hi - lo)).translate(tuple(0.5 * (lo + hi))).val()
        _HZONES[key] = dict(pinion={"stop": pin.intersect(stop), "body": pin.cut(stop)},
                            tower=A.part_shape("stand@main", cfg).intersect(crop),
                            hood=A.part_shape("crank_cap", cfg))
    return _HZONES[key]


def _shape_model(shape, tol: float = 0.01):
    return _bvh(shape, tol)


_HMODELS: dict = {}


def housing_clearances(cfg: Config = CFG, cases=None, phis=(0.0, 0.11)) -> dict:
    """Distance of the pinion's non-bearing surfaces to the stand's tower
    and to the hood, at the nominal pose and at each crank pose (``cases``:
    name -> tolerance.CrankPose), on 0.01 mm tessellations.  The bearing
    surfaces are covered by the running-fit check of the sweep."""
    import fcl
    from . import tolerance as TL  # noqa: F401
    key = id(cfg)
    if key not in _HMODELS:
        z = housing_zones(cfg)
        _HMODELS[key] = (_shape_model(z["pinion"]["body"]), _shape_model(z["tower"]),
                         _shape_model(z["hood"]))
    m_body, m_tower, m_hood = _HMODELS[key]
    poses = {"nominal": (np.eye(4), np.eye(4))}
    for name, cp in (cases or {}).items():
        poses[name] = (cp.crank, cp.hood)
    rows = {}
    for name, (cd, hd) in poses.items():
        best = (9e9, "")
        for phi in phis:
            P = {p.pid: p for p in A.build(phi, cfg, crank_delta=cd, hood_delta=hd)}
            for other, m_o, pose_o in (("tower", m_tower, P["STD-01"].pose),
                                       ("hood", m_hood, P["CAP-01"].pose)):
                d, _ = _fcl_dist(m_body, P["PNN-01"].pose, m_o, pose_o)
                if d < best[0]:
                    best = (d, other)
        rows[name] = dict(min_mm=best[0], against=best[1])
    worst = min(rows.items(), key=lambda kv: kv[1]["min_mm"])
    return dict(rows=rows, min_mm=worst[1]["min_mm"], worst=worst[0], required_mm=SURFACE_MIN,
                ok=worst[1]["min_mm"] >= SURFACE_MIN,
                method="FCL distance on 0.01 mm tessellations: pinion minus spigot and end face, "
                       "against the stand's tower and the hood")


SEAT_FACTOR = 2.0       # a joint may close only at twice the yaw or tilt the seat's print error allows


def segment_play(fc, cfg: Config = CFG, segments=None, iters: int = 18) -> dict:
    """M5 / T3: how far one band segment can turn before it touches a
    neighbour, both senses, neighbours fixed, on the meshes: about its
    tenon (yaw, parallel to the rotor axis) and about the radial line
    through its seat pads (tilt).  Clamped, the seat holds the segment; what
    is left is what a rib printed ``band.VSEAT_ERR`` off would give: across
    the groove at one end (``assembly.segment_fit_yaw``) or deeper or
    shallower (``assembly.segment_fit_tilt``).  A joint must stay open up to
    ``SEAT_FACTOR`` times each."""
    import fcl
    n = cfg.band.n_seg
    segments = range(n) if segments is None else segments
    base = {p.pid: p for p in A.build(0.0, cfg)}
    RW = F.rotor_to_world(cfg)
    seat_yaw, seat_tilt = A.segment_fit_yaw(cfg), A.segment_fit_tilt(cfg)
    rows = []

    def obj(p, pose):
        return fcl.CollisionObject(fc._model(p.part), fcl.Transform(np.ascontiguousarray(pose[:3, :3]),
                                                                    np.ascontiguousarray(pose[:3, 3])))
    req = fcl.CollisionRequest()
    for k in segments:
        me = base[f"BND-{k + 1:02d}"]
        nbrs = [base[f"BND-{(k + d) % n + 1:02d}"] for d in (-1, 1)]
        nobj = [obj(q, q.pose) for q in nbrs]
        out = {}
        for mode, matrix in (("yaw", A.segment_yaw_matrix), ("tilt", A.segment_tilt_matrix)):
            for sgn in (+1, -1):
                def touches(a):
                    pose = RW @ matrix(k, sgn * a, cfg) @ np.linalg.inv(RW) @ me.pose
                    o = obj(me, pose)
                    return any(fcl.collide(o, q, req, fcl.CollisionResult()) > 0 for q in nobj)
                lo, hi = 0.0, math.radians(3.0)
                if not touches(hi):
                    out[(mode, sgn)] = hi
                    continue
                for _ in range(iters):
                    mid = 0.5 * (lo + hi)
                    lo, hi = (lo, mid) if touches(mid) else (mid, hi)
                out[(mode, sgn)] = lo
        rows.append(dict(segment=k + 1, yaw_plus_deg=math.degrees(out[("yaw", 1)]),
                         yaw_minus_deg=math.degrees(out[("yaw", -1)]),
                         tilt_plus_deg=math.degrees(out[("tilt", 1)]),
                         tilt_minus_deg=math.degrees(out[("tilt", -1)])))
    worst_yaw = min(min(r["yaw_plus_deg"], r["yaw_minus_deg"]) for r in rows)
    worst_tilt = min(min(r["tilt_plus_deg"], r["tilt_minus_deg"]) for r in rows)
    ok_yaw = worst_yaw >= SEAT_FACTOR * math.degrees(seat_yaw)
    ok_tilt = worst_tilt >= SEAT_FACTOR * math.degrees(seat_tilt)
    return dict(rows=rows, min_touch_yaw_deg=worst_yaw, fit_yaw_deg=math.degrees(seat_yaw),
                required_deg=SEAT_FACTOR * math.degrees(seat_yaw),
                min_touch_tilt_deg=worst_tilt, fit_tilt_deg=math.degrees(seat_tilt),
                required_tilt_deg=SEAT_FACTOR * math.degrees(seat_tilt),
                loose_yaw_deg=math.degrees(A.segment_loose_yaw(cfg)),
                ok_yaw=ok_yaw, ok_tilt=ok_tilt, ok=ok_yaw and ok_tilt,
                method="FCL meshes, one segment turned about its tenon (yaw) or about the radial "
                       "line through its seat pads (tilt), neighbours fixed; bisection")
