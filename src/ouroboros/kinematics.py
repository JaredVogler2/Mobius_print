"""Kinematic model of the drive train (numerical; independent of CAD).

Drive graph (single degree of freedom, input = crank angle ``phi``):

    crank --hex--> pinion --spur 10:20--> drive insert (station 0, + end)
       drive insert --fork--> vane 0 --fork--> insert 0-
       insert i+ --bevel 1:1--> insert (i+1)-   for every vertex i (closed)

Conventions
  phi      crank angle, rad.  phi > 0 is "forward": clockwise seen from the
           handle side.  Shaft rotation (right handed about world +X) is
           psi_c = psi_c0 - phi.
  beta_i   rotation of vane i about its own tangent axis e_t (right handed)
  alpha_i  = -beta_i, orientation used by the reference field
           u = cos(alpha) e_r + sin(alpha) e_z,  alpha = theta/2 - phi/2.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import frames as F
from . import gears as G
from .config import CFG, Config


# ---- ideal (zero backlash) motion --------------------------------------
def vane_ratio(cfg: Config = CFG) -> float:
    """d(beta)/d(phi): vane turns per crank turn (signed)."""
    return cfg.drive.z_pinion / cfg.drive.z_ring          # = 1/2


def alpha(i: int, phi: float, cfg: Config = CFG) -> float:
    """Orientation of vane i produced by the mechanism (ideal gears)."""
    return 0.5 * F.theta(i, cfg) - vane_ratio(cfg) * phi


def beta(i: int, phi: float, cfg: Config = CFG) -> float:
    return -alpha(i, phi, cfg)


def crank_shaft_angle(phi: float, cfg: Config = CFG) -> float:
    """Right-handed rotation of the crank shaft about world +X.

    Phased so the pinion meshes with the spur ring of the drive insert: a
    ring tooth is on the line of centres when beta_0 = pi/2 (mod pitch) and
    a pinion space must be there at the same instant (derivation in
    docs/ARCHITECTURE.md, verified on solids in tests)."""
    zp, zr = cfg.drive.z_pinion, cfg.drive.z_ring
    psi0 = 1.5 * math.pi - cfg.ring.tilt - math.pi / zp
    # the spur ring sits on the + end insert, whose frame is rotated by
    # -kappa (vane end twist) from the vane mid-section
    b0 = beta(0, phi, cfg) - cfg.vane_end_twist
    psi = psi0 - (zr / zp) * (b0 - 0.5 * math.pi)
    return psi + 3 * (2.0 * math.pi / zp)      # tooth index: arm ~up at phi=0


def repeat_period(cfg: Config = CFG, symmetric: bool = True) -> float:
    """Crank angle after which every part returns to an indistinguishable
    pose.  Vanes and inserts are 180-degree symmetric, so half a vane turn
    suffices; an asymmetric (two-faced) vane would need twice as much."""
    half_turn = math.pi / abs(vane_ratio(cfg))
    return half_turn if symmetric else 2.0 * half_turn


# ---- drive graph ---------------------------------------------------------
@dataclass(frozen=True)
class Edge:
    parent: str
    child: str
    ratio: float          # d(child angle)/d(parent angle)
    kind: str             # 'hex', 'spur', 'fork', 'bevel'
    backlash: float       # angular lost motion at the child (rad, total)


def insert_id(i: int, end: int, cfg: Config = CFG) -> str:
    return f"INS-{i % cfg.ring.n:02d}{'P' if end > 0 else 'M'}"


def vane_id(i: int, cfg: Config = CFG) -> str:
    return f"VAN-{i % cfg.ring.n:02d}"


def backlash_angles(cfg: Config = CFG) -> dict:
    """Nominal angular backlash per joint type (rad), from config."""
    bev = cfg.bevel.backlash / cfg.bevel.r_pitch
    pin, ring, cd, aw = G.drive_pair(cfg)
    spur = cfg.drive.backlash / ring.r_pitch
    fork = 0.0            # crush-rib fit: designed zero play (to be tested)
    return dict(bevel=bev, spur=spur, fork=fork, hex=0.0)


def drive_graph(cfg: Config = CFG) -> list[Edge]:
    n = cfg.ring.n
    bl = backlash_angles(cfg)
    e = [Edge("CRANK", "PINION", 1.0, "hex", bl["hex"]),
         Edge("PINION", insert_id(0, +1), -cfg.drive.z_pinion / cfg.drive.z_ring,
              "spur", bl["spur"])]
    for i in range(n):
        e.append(Edge(insert_id(i, +1), vane_id(i), 1.0, "fork", bl["fork"]))
        e.append(Edge(vane_id(i), insert_id(i, -1), 1.0, "fork", bl["fork"]))
        # vertex i couples station i (+ end) with station i+1 (- end)
        e.append(Edge(insert_id(i, +1), insert_id(i + 1, -1), 1.0, "bevel", bl["bevel"]))
    return e


def propagate(cfg: Config = CFG) -> dict:
    """Breadth-first solve of the drive graph from the crank.

    Returns per node: ratio (to crank), hops, accumulated lost motion, and a
    ``closure`` entry listing every redundant (loop-closing) edge with the
    ratio mismatch it would produce -- all must be zero."""
    edges = drive_graph(cfg)
    adj: dict[str, list] = {}
    for ed in edges:
        adj.setdefault(ed.parent, []).append((ed.child, ed.ratio, ed))
        adj.setdefault(ed.child, []).append((ed.parent, 1.0 / ed.ratio, ed))
    info = {"CRANK": dict(ratio=1.0, hops=0, lost=0.0, path=[])}
    used, queue = set(), ["CRANK"]
    while queue:
        a = queue.pop(0)
        for b, r, ed in adj.get(a, []):
            if b in info:
                continue
            info[b] = dict(ratio=info[a]["ratio"] * r, hops=info[a]["hops"] + 1,
                           lost=info[a]["lost"] + ed.backlash,
                           path=info[a]["path"] + [ed.kind])
            used.add(id(ed))
            queue.append(b)
    closure = []
    for ed in edges:
        if id(ed) not in used:
            mismatch = info[ed.parent]["ratio"] * ed.ratio - info[ed.child]["ratio"]
            closure.append(dict(edge=f"{ed.parent}->{ed.child}", kind=ed.kind,
                                ratio_mismatch=mismatch))
    info["closure"] = closure
    return info


def mobility(cfg: Config = CFG) -> dict:
    """Planar-style mobility count for the gear train: every rotating body
    has 1 DOF about its fixed axis, every gear mesh / rigid coupling removes
    1.  A closed gear loop adds one redundant (consistent) constraint."""
    edges = drive_graph(cfg)
    nodes = {e.parent for e in edges} | {e.child for e in edges}
    bodies = len(nodes)
    constraints = len(edges)
    redundant = len(propagate(cfg)["closure"])
    return dict(bodies=bodies, constraints=constraints, redundant=redundant,
                dof=bodies - (constraints - redundant))


def phase_closure(cfg: Config = CFG) -> dict:
    """Tooth-phase closure of the bevel loop.

    Each vertex needs  beta_{i+1} - beta_i = -pi/N  (mod tooth pitch).
    Going once round, the oriented steps sum to -pi, and the last vane must
    coincide with the first: possible iff pi is a multiple of the tooth
    pitch 2*pi/z, i.e. z even."""
    n, z = cfg.ring.n, cfg.bevel.z
    pitch = 2 * math.pi / z
    total = n * (-math.pi / n)
    resid = (total + 0.5 * pitch) % pitch - 0.5 * pitch
    return dict(total_twist=total, tooth_pitch=pitch, residual=resid,
                closes=abs(resid) < 1e-12, z_even=(z % 2 == 0))


def lag_profile(cfg: Config = CFG) -> np.ndarray:
    """Steady-state phase lag of each vane (rad) behind the ideal position
    when driving in one direction with every mesh on its drive flank,
    relative to mid-backlash: half the accumulated lost motion."""
    info = propagate(cfg)
    return np.array([0.5 * info[vane_id(i, cfg)]["lost"] for i in range(cfg.ring.n)])
