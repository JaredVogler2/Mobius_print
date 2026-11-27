"""Stage-01 architecture study: coarse CadQuery packaging volumes and
kinematic metrics for the candidate transmissions (same ring size and
ribbon width as the selected design, so the numbers are comparable)."""
from __future__ import annotations

import math

import cadquery as cq
import numpy as np

from . import frames as F
from . import kinematics as K
from .config import CFG, Config

V = cq.Vector


def _cyl(p0, p1, r):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    return cq.Solid.makeCylinder(r, float(np.linalg.norm(p1 - p0)), V(*p0), V(*(p1 - p0)))


def arch_a(cfg: Config = CFG, module: float = 1.5, z_miter: int = 10) -> dict:
    """(A) rotating annular spur gear -> station pinions (axis || ring axis)
    -> miter bevel pair -> tangent vane shaft.

    Coarse volumes at one vertex gap: the vertical miter gear + its shaft
    stand in the gap between two neighbouring vanes; the vane sweep
    cylinders are shortened until nothing intersects (exact booleans)."""
    n, eta = cfg.ring.n, cfg.ring.eta
    hw = 0.5 * cfg.vane.width
    rb = 0.5 * module * z_miter                 # miter pitch radius
    r_gear = rb + module + 0.8                  # tip + running clearance
    face = 3.0 * module
    vf = F.vertex_frame(0, cfg)
    vz = lambda z: F.apply(vf, [0, 0, z])
    # vertical miter (apex on the vane axis line at the vertex), shaft, pinion
    miter_v = _cyl(vz(-rb - face), vz(-rb + module), r_gear)
    shaft_v = _cyl(vz(-(hw + 14.0)), vz(-rb), 2.5 + 0.8)
    pinion = _cyl(vz(-(hw + 3.0 + 5.0)), vz(-(hw + 3.0)), 0.5 * module * 12 + module)
    ring = (cq.Workplane("XY").circle(cfg.ring.r_vertex + 0.5 * module * 12 + 12)
            .circle(cfg.ring.r_vertex + 0.5 * module * 12 - 2).extrude(5.0)
            .translate((0, 0, -(hw + 3.0 + 5.0))).val())
    fixed = miter_v.fuse(shaft_v)

    def sweep(i, half_len):
        m = F.station_frame(i, cfg)
        return _cyl(F.apply(m, [-half_len, 0, 0]), F.apply(m, [half_len, 0, 0]), hw + 0.8)

    lo, hi = 0.0, 0.5 * cfg.ring.edge
    for _ in range(12):                         # longest vane with no clash
        mid = 0.5 * (lo + hi)
        v = sum(float(fixed.intersect(sweep(i, mid)).Volume()) for i in (0, 1))
        lo, hi = (mid, hi) if v < 1e-6 else (lo, mid)
    # vane-side miter needs its own axial room next to the vertical one
    vane_len = max(2 * lo - 2 * (face + 1.0), 0.0)
    ring_clash = float(ring.intersect(sweep(0, 0.5 * cfg.ring.edge)).Volume())
    return dict(name="A annular spur + pinions + miter bevels", module=module,
                miter_teeth=z_miter, vane_length=vane_len,
                coverage=vane_len / cfg.ring.edge,
                gears=3 * n + 1, moving_parts=3 * n + 1 + n,
                bearings=4 * n + 1, meshes_in_series=2,
                ring_gear_clears_sweep=ring_clash < 1e-6,
                worst_phase_error_deg=math.degrees(
                    cfg.drive.backlash / (0.5 * module * 12) + cfg.bevel.backlash / rb),
                notes="large rotating ring needs a 140 mm printed track bearing; "
                      "36 gears + 12 extra shafts; seam gap dominated by the vertical miter")


def arch_b(cfg: Config = CFG, amp_deg: float = 60.0, lever: float = 8.0) -> dict:
    """(B) rotating annular face cam + follower lever on each vane shaft:
    bounded oscillation alpha = A sin(theta - phi).  Compared against the
    reference field modulo pi (vanes are symmetric)."""
    th = np.linspace(0, 2 * np.pi, 721)
    target = 0.5 * th
    A = math.radians(amp_deg)
    err = (A * np.sin(th) - target + 0.5 * np.pi) % np.pi - 0.5 * np.pi
    net_twist = float(A * np.sin(th[-1]) - A * np.sin(th[0]))
    slope = lever * A / cfg.ring.r_vertex          # ds/d(arc) at the follower
    hw = 0.5 * cfg.vane.width
    cam = (cq.Workplane("XY").circle(cfg.ring.r_vertex + 5).circle(cfg.ring.r_vertex - 5)
           .extrude(lever * A * 2 + 4).translate((0, 0, -(hw + 6 + lever * A * 2 + 4))).val())
    return dict(name="B annular cam + followers", amplitude_deg=amp_deg,
                net_twist_deg=math.degrees(net_twist),
                max_orientation_error_deg=float(np.degrees(np.abs(err).max())),
                rms_orientation_error_deg=float(np.degrees(np.sqrt((err ** 2).mean()))),
                max_pressure_angle_deg=math.degrees(math.atan(slope)),
                cam_volume_cm3=float(cam.Volume()) / 1000.0,
                moving_parts=1 + 2 * cfg.ring.n,
                notes="zero net twist: the band is an oscillating wave, not a "
                      "half-twisted (Mobius-like) ribbon; needs conjugate track "
                      "for positive return")


def arch_c(cfg: Config = CFG) -> dict:
    """(C, selected) closed ring of crown bevel pairs between tangent shafts."""
    info = K.propagate(cfg)
    lost = max(info[K.vane_id(i, cfg)]["lost"] for i in range(cfg.ring.n))
    return dict(name="C crown-bevel ring (selected)",
                vane_length=cfg.vane_length, coverage=cfg.vane_length / cfg.ring.edge,
                gears=2 * cfg.ring.n + 1, moving_parts=3 * cfg.ring.n + 4,
                bearings=2 * cfg.ring.n + 2,
                meshes_in_series=cfg.ring.n // 2 + 1,
                worst_phase_error_deg=math.degrees(lost),
                steady_lag_deg=math.degrees(0.5 * lost),
                notes="exact conjugate motion; backlash accumulates along the "
                      "chain but as a smooth lag (neighbours differ by one mesh)")


def arch_bead_chain(cfg: Config = CFG, n_slats: int = 72, r_couple: float = 6.0,
                    clearance: float = 0.10) -> dict:
    """(D, rejected) every thin slat rotating individually on a circular
    spine, coupled hub-to-hub (the literal reading of the reference image)."""
    per_joint = clearance / r_couple
    return dict(name="D bead chain of individual slats", slats=n_slats,
                joints_in_series=n_slats // 2,
                backlash_per_joint_deg=math.degrees(per_joint),
                worst_phase_error_deg=math.degrees(per_joint * n_slats / 2),
                notes="couplings must sit inside the hub (r ~ 6 mm): 0.1 mm of "
                      "clearance is ~1 deg per joint, x36 in series; conjugate "
                      "(bevel) couplings need >= 17 mm hubs and FDM-marginal "
                      "module < 1; a common drive member would cross the swept torus")


def arch_rotor(cfg: Config = CFG) -> dict:
    """(E, rejected) rigid slatted Mobius band rotating about the ring axis."""
    return dict(name="E rigid rotating band", moving_parts=1,
                notes="visually equivalent for a continuous band, but the vanes "
                      "do not change orientation at fixed stations: it is a "
                      "turntable, not the specified synchronized transmission")


def study(cfg: Config = CFG) -> dict:
    return dict(A_m15=arch_a(cfg, 1.5, 10), A_m10=arch_a(cfg, 1.0, 10),
                B=arch_b(cfg), C=arch_c(cfg), D=arch_bead_chain(cfg), E=arch_rotor(cfg))
