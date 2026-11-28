"""Kinematic model (numerical; independent of CAD).

Drive graph (single degree of freedom, input = crank angle ``phi``):

    crank --hex--> pinion --bevel 16:80--> track ring
       track ring --tusk tenons--> 12 band segments (one rigid rotor)

The rotor turns about its own axis by  psi = -phi * z_pinion / z_ring.
At a FIXED place theta on the loop the band orientation is therefore
    alpha(theta, phi) = (theta - psi)/2 + alpha0
which is the reference field  alpha = theta/2 - phi'/2  with phi' = psi:
the half twist travels once round the loop per rotor turn.
"""
from __future__ import annotations

import math

import numpy as np

from . import frames as F
from .config import CFG, Config


def rotor_angle(phi: float, cfg: Config = CFG) -> float:
    """Rotor rotation psi (rad, about rotor +z) for crank angle phi."""
    return -phi * cfg.gear.z_pinion / cfg.gear.z_ring


def crank_shaft_angle(phi: float, cfg: Config = CFG) -> float:
    """Right-handed rotation of the crank shaft about world +X, phased so
    that a pinion tooth space faces the ring where the ring (tooth centred
    on rotor +x at psi = 0) presents a tooth.  The mesh direction seen from
    the pinion axis is rotor +z, i.e. azimuth 3*pi/2 - tilt in the pinion
    frame (derivation in docs/ARCHITECTURE.md, verified on the solids)."""
    pitch = 2.0 * math.pi / cfg.gear.z_pinion
    phi0 = (1.5 * math.pi - cfg.layout.tilt) % pitch
    if phi0 > 0.5 * pitch:
        phi0 -= pitch
    return phi0 + phi


def alpha_field(theta, phi: float, cfg: Config = CFG):
    """Band orientation at fixed loop position(s) theta for crank angle phi."""
    return 0.5 * (np.asarray(theta) - rotor_angle(phi, cfg)) + cfg.band.alpha0


def repeat_period(cfg: Config = CFG, symmetric: bool = False) -> float:
    """Crank angle after which the sculpture looks the same again.

    With coloured segments the rotor must make a full turn
    (z_ring/z_pinion crank turns).  Ignoring colour and the gear teeth, the
    grooved band maps onto itself after one segment... but only a full turn
    restores the twist field, because rotating a half-twisted band by less
    than 2*pi changes alpha at every fixed place."""
    return 2.0 * math.pi * cfg.gear.z_ring / cfg.gear.z_pinion


def closure(cfg: Config = CFG) -> dict:
    """Half-twist closure of the band: alpha(theta + 2*pi) - alpha(theta)
    must be pi (mod 2*pi) and the section must be symmetric under a
    half turn, so the solid closes on itself with one side and one edge."""
    d = float(F.alpha(2 * math.pi, 0.0, cfg) - F.alpha(0.0, 0.0, cfg))
    u0, u1 = F.band_u(0.0, 0.0, cfg), F.band_u(2 * math.pi, 0.0, cfg)
    return dict(twist_per_turn=d, half_twist=abs(d - math.pi) < 1e-12,
                direction_reverses=bool(np.allclose(u0, -u1)),
                slat_step_deg=math.degrees(d) / cfg.band.n_slats)


def drive_graph(cfg: Config = CFG) -> list[dict]:
    """Every moving body and the one joint that drives it.  The two V
    rollers are idlers turned by the ring rim (rolling contact, no slip)."""
    g = cfg.gear
    e = [dict(parent="CRANK", child="PINION", ratio=1.0, kind="hex"),
         dict(parent="PINION", child="RING", ratio=-g.z_pinion / g.z_ring, kind="bevel")]
    e += [dict(parent="RING", child=f"BAND-{k + 1:02d}", ratio=1.0, kind="tusk tenon")
          for k in range(cfg.band.n_seg)]
    r_rim = cfg.track.r_out + 0.5 * cfg.track.rim_h
    rho = cfg.roller.r_wheel - 0.5 * (cfg.track.rim_h - cfg.roller.flange_clear)
    e += [dict(parent="RING", child=f"ROLLER-{k + 1}", ratio=r_rim / rho, kind="rolling")
          for k in range(len(cfg.roller.angles_deg))]
    return e


def mobility(cfg: Config = CFG) -> dict:
    """Each rotating body has 1 DOF about a fixed axis; every gear mesh,
    rolling contact or rigid joint removes 1.  There are no closed loops in
    the drive graph (the bearer cone rolls on the pitch cone at the same
    ratio as the teeth, so it adds no constraint to the rotation)."""
    edges = drive_graph(cfg)
    bodies = len({e["parent"] for e in edges} | {e["child"] for e in edges})
    return dict(bodies=bodies, constraints=len(edges), redundant=0,
                dof=bodies - len(edges))


def backlash(cfg: Config = CFG) -> dict:
    """Lost motion budget (nominal, from the configured clearances)."""
    g = cfg.gear
    mesh = g.backlash / g.r_ring                       # rotor angle
    return dict(mesh_rotor_deg=math.degrees(mesh),
                mesh_crank_deg=math.degrees(mesh * g.ratio),
                orientation_error_deg=math.degrees(0.5 * mesh))
