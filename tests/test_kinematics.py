"""Closure, phase, periodicity and drive-graph tests (no CAD needed)."""
import math

import numpy as np

from ouroboros import frames as F
from ouroboros import gears as G
from ouroboros import kinematics as K
from ouroboros.config import CFG


def test_half_twist_closure():
    c = K.closure(CFG)
    assert c["half_twist"] and c["direction_reverses"]
    assert abs(c["twist_per_turn"] - math.pi) < 1e-12
    # the unoriented section line closes: u(theta + 2*pi) == -u(theta)
    for th in np.linspace(0, 2 * math.pi, 17):
        assert np.allclose(F.band_u(th), -F.band_u(th + 2 * math.pi), atol=1e-12)


def test_surface_closes_as_a_solid():
    """Material point (s, t) at theta + 2*pi coincides with (-s, -t)."""
    for th in np.linspace(0, 2 * math.pi, 9):
        for s, t in ((10.0, 2.0), (-30.0, -3.0)):
            p0 = F.band_point(th, s, t)
            p1 = F.band_point(th + 2 * math.pi, -s, -t)
            assert np.allclose(p0, p1, atol=1e-9)


def test_reference_field_is_reproduced():
    """At fixed places the orientation is alpha = theta/2 - psi/2 + alpha0."""
    th = np.linspace(0, 2 * math.pi, 25)
    for phi in np.linspace(0, K.repeat_period(CFG), 13):
        psi = K.rotor_angle(phi, CFG)
        got = K.alpha_field(th, phi, CFG)
        assert np.allclose(got, 0.5 * th - 0.5 * psi + CFG.band.alpha0)


def test_twist_travels_with_the_rotor():
    """The field at crank angle phi is the phi = 0 field shifted by psi."""
    th = np.linspace(0, 2 * math.pi, 25)
    phi = 1.234
    psi = K.rotor_angle(phi, CFG)
    assert np.allclose(K.alpha_field(th, phi, CFG), K.alpha_field(th - psi, 0.0, CFG))


def test_repeat_period():
    period = K.repeat_period(CFG)
    assert math.isclose(period / (2 * math.pi), CFG.gear.z_ring / CFG.gear.z_pinion)
    assert math.isclose(abs(K.rotor_angle(period, CFG)), 2 * math.pi)
    # half a rotor turn does NOT restore the field (orientation differs by 90 deg)
    d = K.alpha_field(0.0, 0.5 * period, CFG) - K.alpha_field(0.0, 0.0, CFG)
    assert not math.isclose(d % math.pi, 0.0, abs_tol=1e-6)


def test_single_degree_of_freedom():
    m = K.mobility(CFG)
    assert m["dof"] == 1 and m["redundant"] == 0
    kinds = [e["kind"] for e in K.drive_graph(CFG)]
    assert kinds.count("bevel") == 1 and kinds.count("tusk tenon") == CFG.band.n_seg


def test_bevel_pair_geometry():
    g = CFG.gear
    gr, gp = G.ring_geom(CFG), G.pinion_geom(CFG)
    assert math.isclose(gr.gamma + gp.gamma, 0.5 * math.pi)          # 90 deg shaft angle
    assert math.isclose(gr.a_outer, gp.a_outer)                      # common apex
    assert math.isclose(gr.r_pitch / gp.r_pitch, g.ratio)
    assert math.isclose(math.sin(gr.gamma) / math.sin(gp.gamma), g.ratio)
    # tip clearance: dedendum of one exceeds addendum of the other
    assert gr.hf > gp.ha and gp.hf > gr.ha
    # top lands printable with a 0.4 mm nozzle (two perimeters)
    assert G.top_land(gr) > 0.8 and G.top_land(gp) > 0.8
    # ring addendum below the involute-interference limit of the pinion
    zv = gp.z / math.cos(gp.gamma)
    assert g.ha_ring <= 0.5 * zv * math.sin(g.pressure) ** 2 + 1e-9


def test_crank_phase_advances_one_pitch_per_ring_tooth():
    dphi = 2 * math.pi / CFG.gear.z_pinion
    dpsi = K.rotor_angle(dphi, CFG)
    assert math.isclose(abs(dpsi), 2 * math.pi / CFG.gear.z_ring)
    a0, a1 = K.crank_shaft_angle(0.0, CFG), K.crank_shaft_angle(dphi, CFG)
    assert math.isclose(a1 - a0, dphi)


def test_slats_divide_evenly():
    assert CFG.band.n_slats % CFG.band.n_seg == 0
    assert math.isclose(K.closure(CFG)["slat_step_deg"], 180.0 / CFG.band.n_slats)
