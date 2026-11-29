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
    assert kinds.count("rolling") == len(CFG.roller.angles_deg)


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


def test_crank_extremes_follow_the_bearings():
    """The crank's extreme poses come from its real bearing, fit and stop
    surfaces: end float -0.15 / +0.30 (pinion face on the cheek; hub, sleeve
    flange and tower), the 0.2 radial play towards and away from the ring
    plus the hex plays, the pinion rocking no more than its hex bore allows,
    and bounded tilts, yaws and tilt/yaw mixes.  The hood is clamped by its
    key wherever it sits within its steps' axial play: it only shifts along
    the crank, by no more than that play."""
    from ouroboros import drive as D
    from ouroboros import stand as S
    from ouroboros import tolerance as TL
    cc = TL.crank_cases(CFG)
    f = CFG.fits
    ax = TL.crank_frame(CFG)[:3, 0]
    for k, cp in cc.items():
        d = cp.hood[:3, 3]
        assert np.allclose(cp.hood[:3, :3], np.eye(3)) and np.allclose(np.cross(d, ax), 0.0, atol=1e-9)
        assert abs(cp.info["hood_shift_mm"]) <= S.HOOD_FIT + 1e-6, (k, cp.info)
    assert abs(cc["crank_in"].info["end_float_mm"] + f.axial_play) < 0.01
    assert abs(cc["crank_out"].info["end_float_mm"] - 2 * f.axial_play) < 0.01
    hexr = f.hex / math.cos(math.pi / 6)
    up = cc["crank_up"].info["pitch_point_mm"][2]
    assert f.rotating - 0.01 < up < f.rotating + 2 * hexr + 0.05
    down = cc["crank_down"].info["pitch_point_mm"][2]
    assert -(f.rotating + 2 * hexr + 0.05) < down < -(f.rotating - 0.01)
    st = D.stations(CFG)
    rock = math.degrees(2 * hexr / math.cos(math.pi / 12) / (st["hub1"] - st["spig0"]))   # 12-gon corners
    for k, cp in cc.items():
        assert cp.info["pinion_rock_deg"] <= rock + 0.01, (k, cp.info)
    for k in ("tilt_spigot_up", "tilt_spigot_down", "yaw_plus", "yaw_minus"):
        a = abs(cc[k].info["tilt_deg" if k.startswith("tilt") else "yaw_deg"])
        assert 1.0 < a < 2.0, (k, cc[k].info)
    for a in TL.COMB_DEG:                       # the mixes reach about as far as the pure motions
        i = cc[f"comb_{a:03d}"].info
        assert 0.8 < math.hypot(i["tilt_deg"], i["yaw_deg"]) < 2.0, (a, i)


def test_direction_refinement_uses_the_same_programme():
    """U9: the refinement's ``dir_*`` mixes are the gated ``comb_*`` mixes'
    programme at other angles (identical poses at the gated angles)."""
    from ouroboros import tolerance as TL
    cc = TL.crank_cases(CFG, margin=-0.05)
    for a in (30, 300):
        for suf in ("", "_out"):
            p = TL.crank_pose(f"dir_{a:03d}{suf}", CFG, margin=-0.05)
            assert np.allclose(p.crank, cc[f"comb_{a:03d}{suf}"].crank, atol=1e-6), (a, suf)
            assert np.allclose(p.hood, cc[f"comb_{a:03d}{suf}"].hood, atol=1e-6), (a, suf)
    assert TL.direction_of("yaw_minus") == ("free", 270)
    assert TL.direction_of("float_out_tilt_down") == ("out", 180)
    assert TL.direction_of("dir_305_out") == ("out", 305.0)
    assert TL.direction_of("crank_in") is None
    i = TL.crank_pose("dir_305", CFG, margin=-0.05).info
    assert 0.8 < math.hypot(i["tilt_deg"], i["yaw_deg"]) < 2.0, i


def test_rotor_rests_on_rollers_and_bearer():
    """T2: the rotor rests on both rollers, each sitting back in its own
    fits (bore, pin, side play), and on the bearer; the bottom catcher stays
    clear by its guard minimum even with every clearance 0.05 mm larger.
    Crank at the bottom of its bearings: the rotor follows it down on the
    bearer, seated on both rollers, clear of the notch."""
    from ouroboros import analysis as AN
    from ouroboros import tolerance as TL
    c_r, c_a, c_p = TL.roller_seat(CFG)
    assert abs(c_r - (CFG.fits.rotating + CFG.fits.snug)) < 1e-9 and c_a == CFG.roller.side_play
    assert c_p == CFG.fits.snug
    for env in (0.0, 0.05):
        rd, info = TL.ring_follow(np.eye(4), CFG, margin=0.0, envelope=env)
        assert info["bearer_gap_mm"] < 0.003 and info["roller_gap_mm"] < 0.003
        assert not info["on_notch"] and info["catcher_gap_mm"] >= AN.GUARD_MIN, (env, info)
    cd = TL.crank_cases(CFG, margin=-0.05)["crank_down"].crank     # 0.05 mm looser than drawn
    rd, info = TL.ring_follow(cd, CFG, margin=0.0, envelope=0.05)
    assert info["tip_deg"] < -0.1 and info["bearer_gap_mm"] < 0.003      # it follows the pinion down
    assert info["roller_gap_mm"] >= 0.0 and info["roller_gap_mm"] < 0.003
    assert info["notch_gap_mm"] > 0.3 and not info["on_notch"]
    assert info["catcher_gap_mm"] >= AN.GUARD_MIN
