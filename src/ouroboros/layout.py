"""World layout: where the ring, crank shaft and pedestal sit."""
from __future__ import annotations

import math

import numpy as np

from . import gears as G
from .config import CFG, Config


def ring_center_world(cfg: Config = CFG) -> np.ndarray:
    """Ring centre in W: above the world origin, at the height that puts the
    station-0 vane axis at ``layout.axis0_height``."""
    t = cfg.ring.tilt
    return np.array([0.0, 0.0,
                     cfg.layout.axis0_height + cfg.ring.r_station * math.cos(t)])


def crank_offset_ring(cfg: Config = CFG) -> tuple[float, float]:
    """(dr, dz) of the crank axis relative to the station-0 vane axis in
    ring coordinates: dr along outward radial, dz along the ring axis
    (negative = behind the ring)."""
    cd = G.drive_pair(cfg)[2]
    dr = cfg.layout.crank_dr
    return dr, -math.sqrt(cd * cd - dr * dr)


def crank_axis_ring(cfg: Config = CFG) -> np.ndarray:
    """A point of the crank axis (x = 0) in ring coordinates; the axis is
    parallel to ring +x (the station-0 tangent)."""
    dr, dz = crank_offset_ring(cfg)
    return np.array([0.0, -(cfg.ring.r_station + dr), dz])


def crank_axis_world(cfg: Config = CFG) -> np.ndarray:
    from .frames import apply, ring_to_world
    return apply(ring_to_world(cfg), crank_axis_ring(cfg))


def pinion_x(cfg: Config = CFG) -> float:
    """Centre plane (ring/world x) of the pinion = centre of the spur ring
    on the drive insert (station 0, + end)."""
    z0 = cfg.insert_back_z - cfg.drive.face_ring
    z1 = cfg.insert_back_z
    return 0.5 * cfg.ring.edge - 0.5 * (z0 + z1)
