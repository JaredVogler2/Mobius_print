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


def exact_bbox(shape: cq.Shape):
    """Axis-aligned box of a shape from its exact geometry.  CadQuery's
    ``BoundingBox()`` uses a cached triangulation when the shape has one,
    so its result depends on what was tessellated before; placement must
    not."""
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    b = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape.wrapped, b, False, False)
    return cq.occ_impl.geom.BoundBox(b)


def apply(m: np.ndarray, p) -> np.ndarray:
    p = np.asarray(p, float)
    return p @ m[:3, :3].T + m[:3, 3]


# ---- rotor frame (RT): polar helpers ------------------------------------
def e_r(th: float) -> np.ndarray:
    """Radial unit vector at polar angle ``th`` (CCW from +x about +z)."""
    return np.array([math.cos(th), math.sin(th), 0.0])


def e_t(th: float) -> np.ndarray:
    return np.array([-math.sin(th), math.cos(th), 0.0])


E_Z = np.array([0.0, 0.0, 1.0])


def bottom_angle() -> float:
    """Polar angle of the lowest point of the tilted rotor (ring -y)."""
    return -0.5 * math.pi


# ---- reference surface ------------------------------------------------------
def alpha(th: float, psi: float = 0.0, cfg: Config = CFG) -> float:
    """Band orientation at FIXED world position ``th`` when the rotor has
    turned by ``psi``:  alpha = (th - psi)/2 + alpha0."""
    return 0.5 * (th - psi) + cfg.band.alpha0


def band_u(th: float, psi: float = 0.0, cfg: Config = CFG) -> np.ndarray:
    a = alpha(th, psi, cfg)
    return math.cos(a) * e_r(th) + math.sin(a) * E_Z


def band_n(th: float, psi: float = 0.0, cfg: Config = CFG) -> np.ndarray:
    a = alpha(th, psi, cfg)
    return -math.sin(a) * e_r(th) + math.cos(a) * E_Z


def band_point(th: float, s: float, t: float = 0.0, psi: float = 0.0,
               cfg: Config = CFG) -> np.ndarray:
    """Point of the band solid: centreline + s*u + t*n (rotor frame)."""
    return cfg.band.r * e_r(th) + s * band_u(th, psi, cfg) + t * band_n(th, psi, cfg)


# ---- world frame (W) -----------------------------------------------------------
def rotor_to_world(cfg: Config = CFG) -> np.ndarray:
    """RT (at rotor angle 0) -> W.  The rotor plane leans back by ``tilt``:
    +y_rt -> up and away, +z_rt -> towards the viewer and up."""
    t = cfg.layout.tilt
    m = np.eye(4)
    m[:3, 0] = [1, 0, 0]
    m[:3, 1] = [0, math.sin(t), math.cos(t)]
    m[:3, 2] = [0, -math.cos(t), math.sin(t)]
    m[:3, 3] = [0.0, 0.0, cfg.rotor_center_z]
    return m


def crank_axis_world(cfg: Config = CFG) -> np.ndarray:
    """A point (x = 0) of the crank axis, which is parallel to world X and
    passes through the bevel apex on the rotor axis."""
    return apply(rotor_to_world(cfg), [0.0, 0.0, cfg.apex_z])
