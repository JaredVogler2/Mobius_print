"""Named coordinate systems and rigid transforms (4x4 numpy, mm / rad)."""
from __future__ import annotations

import math

import cadquery as cq
import numpy as np
from OCP.gp import gp_Trsf

from .config import CFG, Config


def rot(axis, ang: float) -> np.ndarray:
    """4x4 right-handed rotation about a unit axis through the origin."""
    a = np.asarray(axis, dtype=float)
    a = a / np.linalg.norm(a)
    x, y, z = a
    c, s = math.cos(ang), math.sin(ang)
    C = 1.0 - c
    m = np.eye(4)
    m[:3, :3] = [[c + x * x * C, x * y * C - z * s, x * z * C + y * s],
                 [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                 [z * x * C - y * s, z * y * C + x * s, c + z * z * C]]
    return m


def trans(v) -> np.ndarray:
    m = np.eye(4)
    m[:3, 3] = v
    return m


def frame(origin, x, y) -> np.ndarray:
    """Frame with given origin, X axis and (approximate) Y axis."""
    x = np.asarray(x, float) / np.linalg.norm(x)
    y = np.asarray(y, float)
    y = y - (y @ x) * x
    y /= np.linalg.norm(y)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, np.cross(x, y), origin
    return m


def to_location(m: np.ndarray) -> cq.Location:
    t = gp_Trsf()
    t.SetValues(*[float(v) for v in m[:3, :].reshape(-1)])
    return cq.Location(t)


def apply(m: np.ndarray, p) -> np.ndarray:
    p = np.asarray(p, float)
    return p @ m[:3, :3].T + m[:3, 3]


# ---- ring frame (RG) --------------------------------------------------
def theta(i: float, cfg: Config = CFG) -> float:
    """Station angle, measured from the bottom, CCW seen from the front."""
    return 2.0 * math.pi * i / cfg.ring.n


def e_r(th: float) -> np.ndarray:
    return np.array([math.sin(th), -math.cos(th), 0.0])


def e_t(th: float) -> np.ndarray:
    return np.array([math.cos(th), math.sin(th), 0.0])


E_Z = np.array([0.0, 0.0, 1.0])


def station_frame(i: int, cfg: Config = CFG) -> np.ndarray:
    """ST_i in ring coordinates: X = tangent (vane axis), Y = outward."""
    th = theta(i, cfg)
    return frame(cfg.ring.r_station * e_r(th), e_t(th), e_r(th))


def vertex_point(i: int, cfg: Config = CFG) -> np.ndarray:
    """Bevel apex between station i and station i+1 (ring coordinates)."""
    return cfg.ring.r_vertex * e_r(theta(i + 0.5, cfg))


def vertex_frame(i: int, cfg: Config = CFG) -> np.ndarray:
    """Frame at vertex i: X = tangent of the bisector, Y = outward, Z."""
    th = theta(i + 0.5, cfg)
    return frame(vertex_point(i, cfg), e_t(th), e_r(th))


def gear_frame_in_station(end: int, cfg: Config = CFG) -> np.ndarray:
    """Insert (gear-local GL) frame expressed in the VANE frame.

    end = +1: insert on the +X end (vertex i);  end = -1: on the -X end
    (vertex i-1).  GL +Z runs from the apex into the gear; GL +X is the
    width direction of the vane END section (pocket / wing plane), which is
    twisted by -/+ kappa about the vane axis relative to the mid-section.
    """
    h = 0.5 * cfg.ring.edge
    k = cfg.vane_end_twist
    if end > 0:
        return rot([1, 0, 0], -k) @ frame([h, 0, 0], [0, 1, 0], [0, 0, -1])
    return rot([1, 0, 0], +k) @ frame([-h, 0, 0], [0, 1, 0], [0, 0, 1])


# ---- world frame (W) --------------------------------------------------
def ring_to_world(cfg: Config = CFG, center=None) -> np.ndarray:
    """RG -> W.  The ring leans back by ``tilt`` (top displaced to +Y)."""
    t = cfg.ring.tilt
    m = np.eye(4)
    m[:3, 0] = [1, 0, 0]
    m[:3, 1] = [0, math.sin(t), math.cos(t)]
    m[:3, 2] = [0, -math.cos(t), math.sin(t)]
    if center is None:
        from .layout import ring_center_world
        center = ring_center_world(cfg)
    m[:3, 3] = center
    return m


# ---- vane orientation --------------------------------------------------
def alpha_target(i: float, phi: float, cfg: Config = CFG) -> float:
    """Reference field  alpha(theta, phi) = theta/2 - phi/2  (rad)."""
    return 0.5 * theta(i, cfg) - 0.5 * phi


def vane_pose(i: int, alpha: float, cfg: Config = CFG) -> np.ndarray:
    """Vane frame in ring coordinates for orientation ``alpha`` where the
    vane width direction is  u = cos(alpha) e_r + sin(alpha) e_z.
    (ST has Z = e_t x e_r = -e_z, hence a rotation of -alpha about X.)"""
    return station_frame(i, cfg) @ rot([1, 0, 0], -alpha)


def vane_dir(i: int, alpha: float, cfg: Config = CFG) -> np.ndarray:
    return vane_pose(i, alpha, cfg)[:3, 1]
