"""Collision, gear-mesh, joint and export round-trip tests."""
import json
import math
import re
from pathlib import Path

import numpy as np
import pytest

from ouroboros import analysis as AN
from ouroboros import assembly as A
from ouroboros import exporters as EX
from ouroboros import fastcheck as FC
from ouroboros import kinematics as K
from ouroboros import metrics as M
from ouroboros import printplan as PP
from ouroboros.config import CFG

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def checker():
    return FC.FastChecker(CFG)


def test_classification_table():
    parts = {p.pid: p for p in AN.expand_for_check(A.build(0.0, CFG))}
    assert AN.classify(parts["PNN-01"], parts["RNG-01"]) == "contact"
    assert AN.classify(parts["ROL-01"], parts["RNG-01"]) == "contact"
    assert AN.classify(parts["RNG-01"], parts["STD-01"]) is None        # stand@main: measured
    assert AN.classify(parts["RNG-01"], parts["STD-01g"]) == "guard"    # notch and catcher
    assert AN.classify(parts["SLV-01"], parts["CAP-01"]) == "fit"
    assert AN.classify(parts["PNN-01"], parts["STD-01"]) == "fit"
    assert AN.classify(parts["BND-01"], parts["RNG-01"]) == "rigid"
    assert AN.classify(parts["ROL-02"], parts["STD-01"]) == "rigid"
    assert AN.classify(parts["BND-01"], parts["STD-01"]) is None       # must stay clear
    assert AN.classify(parts["CRK-01"], parts["BND-07"]) is None
    assert AN.classify(parts["BND-03"], parts["ROL-01"]) is None


def test_full_cycle_sweep_coarse(checker):
    """Whole repeat cycle (5 crank turns) at 30 deg of crank: no collision,
    no penetration, >= 1 mm for free pairs, fits and guards kept."""
    phis = np.linspace(0.0, K.repeat_period(CFG), 60, endpoint=False)   # every 30 deg
    r = checker.sweep(phis)
    assert r["n_poses"] == 60
    assert r["collisions"] == [] and r["mating_hits"] == []
    assert r["global_min"] >= 1.0, (r["global_min"], r["global_min_pair"])
    assert r["fits"]["min"] >= AN.FIT_MIN and r["guards"]["min"] >= AN.GUARD_MIN


def test_sweep_at_tolerance_poses(checker):
    """Backlash taken up either way, and the crank at the extremes of its
    bearings with the rotor following the bearer: no collision anywhere."""
    from ouroboros import tolerance as TL
    g = CFG.gear
    r_mean = 0.5 * (g.ring_a_in + g.ring_a_out) * math.sin(g.gamma_ring)
    half_b = 0.5 * math.radians(K.backlash(CFG)["mesh_rotor_deg"]) - 0.04 / r_mean   # 0.04 mm short
    cases = [dict(lag=half_b), dict(lag=-half_b)]
    cc = TL.crank_cases(CFG, margin=0.06)                  # 0.06: mesh chordal error
    for name in ("crank_up", "crank_down", "crank_side_plus", "tilt_spigot_up_out",
                 "tilt_spigot_down_in"):
        cases.append(TL.pose_kwargs(cc[name], CFG, margin=0.06))
    phis = np.linspace(0.0, K.repeat_period(CFG), 20, endpoint=False)    # every 90 deg
    for kw in cases:
        fc = FC.FastChecker(CFG, builder=lambda phi, lag=None, kw=kw: A.build(phi, CFG, **kw))
        fc.share(checker)
        r = fc.sweep(phis)
        assert r["collisions"] == [] and r["mating_hits"] == [], kw.keys()
        assert r["global_min"] >= 0.5, (r["global_min"], r["global_min_pair"])
        # at a clearance extreme the shaft bears on its bearing and the rotor
        # may rest on the notch: those pairs may close, never penetrate
        assert r["fits"]["min"] >= 0.0 and r["guards"]["min"] >= 0.0


def test_a_real_clash_is_detected(checker):
    """Negative control: push the rotor 6 mm down its axis into the stand."""
    parts = A.build(0.0, CFG, rotor_shift=[0, 0, -6.0])
    r = checker.check(0.0, parts=parts)
    assert r["collisions"] or r["mating_hits"]


def test_assembly_paths_are_clear(checker):
    """Every assembly step in order: rollers and their pins, rotor onto the
    rollers, crank from the rear and up the ramp into mesh (rotor riding up
    on the bearer), hood from the rear, hood key from above."""
    ap = FC.assembly_paths(checker, CFG, step=1.0)
    for key in ("roller_1_into_fork", "roller_1_pin", "roller_2_into_fork", "roller_2_pin",
                "rotor_lowering", "crank_approach", "crank_insertion", "hood_insertion",
                "key_insertion"):
        assert ap[key]["clear"], (key, ap[key].get("first_hit"))
    assert ap["crank_approach"]["lowest_point_above_desk_mm"] > 0.0
    assert ap["hood_insertion"]["lowest_point_above_desk_mm"] > 0.0


def test_blocked_assembly_paths_are_detected(checker):
    """Negative controls: a bevel pinion cannot be lifted straight up out of
    mesh, and the hood cannot leave while its key is in."""
    up = [np.array([0.0, 0.0, s_]) for s_ in np.arange(1.0, 30.1, 1.0)]
    assert not FC._walk(checker, CFG, "crank", up, absent=("CAP-01", "HKY-01"))["clear"]
    back = [np.array([0.0, s_, 0.0]) for s_ in np.arange(1.0, 10.1, 1.0)]
    assert not FC._walk(checker, CFG, ("CAP-01",), back)["clear"]


@pytest.mark.parametrize("name", ["crank_cap", "knob", "tusk_key", "key_hood", "pinion", "roller"])
def test_parts_print_without_support(tmp_path, name):
    from ouroboros import printability as PR
    shape = A.part_shape(name, CFG)
    EX.export_shape(name, shape, PP.print_pose(name, shape, CFG), tmp_path, CFG)
    r = PR.analyse_stl(tmp_path / "stl" / f"{name}.stl", layer=PP.plan(CFG)[name].layer, pixel=0.15)
    limit = 2.6 if name == "crank_cap" else PR.REACH_OK + 0.2   # the hood key's slot: a 5 mm bridge
    assert r["max_reach_mm"] <= limit, r["worst"][:2]
    assert r["overhangs"]["ok"], r["overhangs"]["cantilevers"][:2]
    if name != "crank_cap":                    # the hood keeps cut-intersection edges (listed)
        assert r["thin"]["ok"], r["thin"]["worst"][:2]


def test_an_unsupported_overhang_is_detected():
    """Negative controls: a mushroom (20 mm cap on a 6 mm stem) needs
    support; an inverted 79 deg cone is a drooping cantilever even though
    every layer reaches only ~0.8 mm."""
    import trimesh
    from ouroboros import printability as PR
    stem = trimesh.creation.cylinder(radius=3.0, height=10.0)
    stem.apply_translation([0, 0, 5.0])
    cap = trimesh.creation.cylinder(radius=10.0, height=2.0)
    cap.apply_translation([0, 0, 11.0])
    r = PR.analyse(trimesh.util.concatenate([stem, cap]), pixel=0.2)
    assert 6.0 < r["max_reach_mm"] < 8.0
    assert abs(r["worst"][0]["z"] - 10.1) < 0.21
    cone = trimesh.creation.cone(radius=8.0, height=8.0 / math.tan(math.radians(79.0)), sections=96)
    cone.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]))
    cone.apply_translation([0, 0, -cone.bounds[0][2] + 3.0])
    post = trimesh.creation.cylinder(radius=1.5, height=3.2)
    post.apply_translation([0, 0, 1.6])
    o = PR.overhangs(trimesh.util.concatenate([post, cone]), layer=0.2)
    assert not o["ok"] and o["largest_cantilever_mm2"] > 50.0


def test_exploded_view_is_honest(checker):
    """The exploded view keeps the stand in place, keeps every part above
    the desk, and still contains every part of the assembly."""
    base = {p.pid: p for p in A.build(0.0, CFG)}
    ex = {p.pid: p for p in A.build(0.0, CFG, explode=1.0)}
    assert set(ex) == set(base)
    assert np.allclose(ex["STD-01"].pose, np.eye(4))
    assert min(checker.lowest_z(p) for p in ex.values()) >= -1e-6
    moved = [pid for pid in ex if not np.allclose(ex[pid].pose, base[pid].pose)]
    assert len(moved) == len(ex) - 1                 # everything but the stand


def test_colours_match_the_print_plan():
    plan = PP.plan(CFG)
    for p in A.build(0.0, CFG):
        assert plan[p.part].color == p.color, p.pid


def test_stability_and_mass():
    st = M.stability(CFG)
    assert st["com_inside_footprint"] and st["min_edge_margin_mm"] > 40.0
    tq = M.torque_estimate(CFG)
    assert all(c["handle_force_N"] is not None for c in tq["cases"])
    assert max(c["handle_force_N"] for c in tq["cases"]) < 2.0
    # crank force never tips the sculpture at the estimated operating torque
    assert st["tip_force_down_on_knob_N"] > 3 * max(c["handle_force_N"] for c in tq["cases"])


@pytest.mark.parametrize("name", ["tusk_key", "pinion", "band_04"])
def test_stl_round_trip(tmp_path, name):
    shape = A.part_shape(name, CFG)
    e = EX.export_shape(name, shape, PP.print_pose(name, shape, CFG), tmp_path, CFG)
    m = e["mesh"]
    assert m["watertight"] and m["winding_consistent"] and m["nonmanifold_edges"] == 0
    assert m["bodies"] == 1
    assert m["volume_rel_err"] < 0.01               # no accidental scaling
    assert m["bbox_abs_err"] < 0.25
    assert abs(m["z_min"]) < 0.02                 # rests on the bed


def test_manifest_matches_assembly():
    mf = ROOT / "output" / "release" / "manifest.json"
    if not mf.exists():
        pytest.skip("run `ouroboros build` first")
    parts = json.loads(mf.read_text())["parts"]
    counts = A.part_counts(CFG)
    assert set(parts) == set(counts)
    for name, e in parts.items():
        assert e["quantity"] == counts[name], name
        assert e["mesh"]["watertight"] and e["valid_solid"] and e["solids"] == 1, name
        assert (ROOT / "output" / "release" / e["stl"]).exists()
    import csv
    with open(ROOT / "docs" / "BOM.csv", newline="") as fh:
        rows = list(csv.DictReader(fh))
    printed = {r["part_id"]: int(r["qty"]) for r in rows if r["source"] == "printed"}
    assert printed == counts


def test_crank_is_held_axially():
    """C1: the pinion end face stops 0.15 mm off the cheek (inwards); collar,
    sleeve flange and tower stop it 0.30 mm out.  Nothing else lets the
    crank slide along its axis."""
    from ouroboros import drive as D
    st, f = D.stations(CFG), CFG.fits
    assert abs((st["pin0"] - st["cheek1"]) - f.axial_play) < 1e-9
    assert abs((st["tower0"] - st["hub1"]) - (2 * f.axial_play + CFG.crank.flange_t)) < 1e-9
    assert st["arm0"] - st["sleeve1"] > f.axial_play          # the arm never becomes the stop


def test_rotor_stays_seated_both_ways():
    """M2: steady turning on the two rollers and the bearer exists in both
    crank directions up to mu 0.5 in the worst modelled case; the old three
    sliding shoes (negative control) lose their seat at mu 0.25."""
    from ouroboros import statics as ST
    r = ST.seating(CFG, quick=True)
    assert r["seated_to_target"], r["cases"]["service"]["worst"]
    m, com = ST.rotor_mass(CFG)
    w = m * 9.81e-3
    t = CFG.track
    # v0.3.0's sliding shoes on its 5.0 x 2.2 mm rim (the negative control keeps its geometry)
    nn = math.hypot(2.5, 2.2)
    nr, nf = np.array([-2.5, 2.2]) / nn, np.array([-2.5, -2.2]) / nn
    shoes = []
    for a in (-50.0, 0.0, 50.0):
        for dth in (-7.0, 0.0, 7.0):
            th = math.radians(-90.0 + a + dth)
            er = np.array([math.cos(th), math.sin(th), 0.0])
            for nn, dz in ((nr, -1.25), (nf, 1.25)):
                shoes.append(dict(p=(t.r_out + 1.1) * er + (CFG.rim_z + dz) * np.array([0, 0, 1.0]),
                                  n=nn[0] * er + nn[1] * np.array([0, 0, 1.0]), th=th, drag=1.0,
                                  kind="shoe"))
    assert ST.solve(shoes, w, com, 0.25, +1) is None
    assert ST.solve(ST.contacts(CFG), w, com, 0.25, +1) is not None


def test_rotor_seats_are_loaded_without_friction():
    """N2: at zero friction every roller flank and the bearer carry load at
    every rotor angle and centre-of-mass position (the far roller's front
    flank was nearly slack with the rollers at +/-45 deg)."""
    from ouroboros import statics as ST
    m, com = ST.rotor_mass(CFG)
    w = m * 9.81e-3
    cons = ST.contacts(CFG)
    worst = min(ST.min_seat_force(cons, w, ST._rot_com(com + np.array([0, 0, dz]), math.radians(p)), CFG)
                for dz in (-ST.COM_SHIFT, 0.0, ST.COM_SHIFT) for p in range(0, 360, 90))
    assert worst >= ST.MIN_SEAT_N, worst


def test_segment_sits_on_its_v_seat():
    """M5/T3: a segment touches the ring only through its V rib in the
    groove and its two seat pads (0.02 mm modelled), never by the rest of
    the foot or the shoulder; the key clamps between pads and rib, so both
    stay loaded."""
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    P = {p.pid: p for p in A.build(0.0, CFG)}
    ring = P["RNG-01"].shape_world(CFG)
    seg = P["BND-03"].shape_world(CFG)
    assert AN.interference_volume(seg, ring) < 1e-4
    d = BRepExtrema_DistShapeShape(seg.wrapped, ring.wrapped)
    d.Perform()
    assert 0.005 < d.Value() < 0.03, d.Value()
    from ouroboros import band as B
    pad, clamp = 0.5 * (B.PAD_Z[0] + B.PAD_Z[1]), -0.5 * CFG.strut.plate_t
    assert B.VSEAT_Z < clamp < pad            # joint frame: pads, then the key's pull, then the rib
    assert B.vseat_tilt_lever() > 9.0


def test_roller_pins_rest_on_their_floor():
    """N6: each roller pin enters from the front and rests on the floor of a
    blind hole in the rear cheek; the rotor axis leans back, so the floor is
    below the pin (its weight keeps it home)."""
    from ouroboros import frames as F
    from ouroboros import stand as S
    for k in range(len(CFG.roller.angles_deg)):
        m = S.roller_pin_pose(k, CFG)
        lower_end, axis = m[:3, 3], m[:3, 0]            # part frame: X from the floor end
        assert axis[2] > 0.5                            # the pin rises from its floor
        assert lower_end[2] < (m[:3, 3] + S.roller_pin_len(CFG) * axis)[2]
        front = F.rotor_to_world(CFG)[:3, 2]
        assert axis @ front > 0.999                     # it points to the front: entered from there


def test_band_joint_gap_is_constant():
    """M5: neighbouring segments are joint_gap apart at the inner and outer
    edge alike (offset planes, not radial planes)."""
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    a, b = A.part_shape("band_05", CFG), A.part_shape("band_06", CFG)
    d = BRepExtrema_DistShapeShape(a.wrapped, b.wrapped)
    d.Perform()
    assert abs(d.Value() - CFG.band.joint_gap) < 0.01


@pytest.mark.slow
def test_bevel_mesh_is_conjugate_on_solids():
    r = AN.bevel_mesh_check(CFG, n_phase=3)
    assert r["max_interference_mm3"] < 1e-3
    assert abs(r["play_mean_deg"] - r["design_backlash_crank_deg"]) < 0.1
    assert r["transmission_error_deg"] < 0.2
    b = AN.bearer_check(CFG, phis=(0.0,))
    assert b["max_distance_mm"] < 0.02 and b["max_interference_mm3"] < 1e-3


@pytest.mark.slow
def test_mesh_survives_the_crank_tolerances():
    """C1/M1/N4: at every extreme of the crank train's clearances (hex fits
    included, the hood clamped by its key), with the rotor resting on the bearer,
    the teeth never interfere (root lands included), keep free play on both
    flanks and tip clearance, and the rim clears the tower notch and the bottom
    catcher (rollers back in their fits)."""
    r = AN.mesh_tolerance_check(CFG, n_phase=1, refine=False)     # (the validation refines)
    assert r["max_interference_mm3"] < 1e-3, r["cases"]
    assert r["min_play_deg"] > 0.05, r["worst_case"]
    assert r["min_tip_clearance_mm"] >= AN.TIP_MIN
    assert r["min_notch_gap_mm"] >= 0.3 and not r["on_notch"]
    assert r["min_catcher_gap_mm"] >= 0.3


@pytest.mark.slow
def test_contact_pairs_keep_their_other_surfaces_clear():
    """M3: rollers, teeth and bearer touch only where they are meant to."""
    r = AN.surface_clearances(CFG, phis=(0.0, 0.11))
    assert r["ok"], (r["min_mm"], r["worst"])


@pytest.mark.slow
def test_pinion_body_clears_its_housing():
    """N5: the pinion's teeth, bearer, collar and hub keep 0.2 mm from the
    tower and the hood at every crank extreme (the spigot and end face are
    running fits, checked by the sweep)."""
    from ouroboros import tolerance as TL
    r = AN.housing_clearances(CFG, TL.crank_cases(CFG, margin=-0.05), phis=(0.0,))
    assert r["ok"], (r["min_mm"], r["worst"])


@pytest.mark.slow
def test_segments_are_held_by_their_v_seat(checker):
    """M5/N7/T3: a joint closes only beyond twice the yaw or the tilt a
    0.05 mm rib error gives; with neighbours turned or tilted the opposite
    ways by that error, the joints stay open."""
    r = AN.segment_play(checker, CFG, segments=(0, 5, 6))
    assert r["ok"], r
    alt = np.array([1.0 if k % 2 == 0 else -1.0 for k in range(CFG.band.n_seg)])
    for kw in (dict(segment_yaw=A.segment_fit_yaw(CFG) * alt),
               dict(segment_tilt=A.segment_fit_tilt(CFG) * alt)):
        c = checker.check(0.0, parts=A.build(0.0, CFG, **kw), joints=True)
        assert c["joints"] and min(d for _, _, d in c["joints"]) > 0.0


@pytest.mark.slow
def test_joints_do_not_interpenetrate():
    rows = AN.static_check(CFG)
    assert len(rows) >= 3 * CFG.band.n_seg
    assert all(r["interference_mm3"] < 1e-3 for r in rows)


def test_hood_key_drives_the_hood_home():
    """T1 / U1 / U2: the key's taper bears on the hood's band over the whole
    stroke; its back bears on the stand at the ramp's edge and its tail on a
    narrow channel below, and it never touches the hood behind it; the taper
    never reaches the channel; the head and its pull hole stay above the roof
    at the end of the stroke; the outer pad lies beyond the key."""
    from ouroboros import stand as S
    c = CFG.crank
    kg = S.key_geom(CFG)
    tb = S.tower_box(CFG)
    b0, b1 = kg["band"]
    assert kg["z_tip"] < kg["z_w"] < kg["z_edge"] < kg["z_ts"] < b0 < b1 < kg["z_te"]
    # the band is on the taper at the drawn position and at the end of the stroke
    for d in (0.0, S.KEY_STROKE):
        assert kg["z_ts"] - d <= b0 and b1 <= kg["z_te"] - d
    assert kg["z_ts"] - S.KEY_STROKE > kg["z_w"]          # the taper never enters the channel
    assert kg["z_tip"] - S.KEY_STROKE > kg["z_floor"]     # nor the tail the floor
    assert abs(kg["t"](kg["z_tip"]) - S.KEY_T_TAIL) < 1e-9 and abs(kg["t"](kg["z_te"]) - c.key_t) < 1e-6
    head_under = kg["z_head"] - S.KEY_HEAD_H - S.KEY_STROKE
    assert head_under - tb["z_top"] >= S.KEY_HEAD_GAP - 1e-9
    assert S.KEY_ROOF_GAP >= 1.0                          # the key never leans on the hood
    secs = S._hood_sections(CFG)
    assert secs[0][3] == S.HOOD_PAD and secs[-1][3] == S.HOOD_PAD
    assert all(g == S.HOOD_RELIEF for *_, g in secs[1:-1])
    assert secs[-1][0] > kg["x"] + 0.5 * c.key_w         # the outer pad lies beyond the key


def test_hood_key_tail_and_band_geometry_in_the_cad():
    """The CAD agrees with the key's bearings: the key's back 0.02 from the
    stand's slot wall, its tail 0.1 off the channel's front wall, the hood's
    band 0.02 off its taper, and 1.5 mm or more between its back and the
    hood (distances on the exact solids)."""
    import cadquery as cq
    from ouroboros import assembly as A, frames as F, stand as S
    kg = S.key_geom(CFG)
    parts = {p.pid: p for p in A.build(0.0, CFG)}
    key = A.part_shape("key_hood", CFG).moved(F.to_location(parts["HKY-01"].pose))
    stand = A.part_shape("stand", CFG).moved(F.to_location(parts["STD-01"].pose))
    hood = A.part_shape("crank_cap", CFG).moved(F.to_location(parts["CAP-01"].pose))
    d_stand = key.distance(stand)
    d_hood = key.distance(hood)
    assert 0.0 < d_stand < 0.05 and 0.0 < d_hood < 0.05, (d_stand, d_hood)
    # a thin probe slab just behind the key's back above the band: no hood within 1.4 mm
    # (1 mm either side of the key's mid-plane, so the slot's side walls stand 1.5 off)
    x0, x1 = kg["x"] - 1.0, kg["x"] + 1.0
    probe = cq.Solid.makeBox(x1 - x0, 0.01, 30.0, cq.Vector(x0, kg["y_r"], kg["band"][1] + 1.0))
    assert probe.distance(hood) > 1.4


def test_hood_seat_complete_statics():
    """U1: with the stand carrying the key's moment, the hood and key stand
    at rest with only the wedge's self-locking friction, and the complete
    rigid-body model holds ten times the cranking force on the knob in its
    worst direction at every friction in the range (an axial force with its
    couple about the crank arm, V3); with frictionless pads it still stands
    and holds most of it; the key self-locks and its stroke fits the
    budget."""
    from ouroboros import hoodkey as HK
    stx = {"forces_at_mu_0_3": {"ccw": {"gear_N": 0.45, "forces": {"bearer": 0.55}},
                                "cw": {"gear_N": 0.45, "forces": {"bearer": 0.55}}}}
    r = HK.hood_seat(CFG, stx)
    assert r["ok"], {k: v for k, v in r.items() if k != "cases"}
    assert r["rest_mu_max"] <= HK.REST_MU_MAX
    assert r["knob_force_limit_no_pad_friction_N"] > 0.75 * r["required_N"]
    for mu in HK.KEY_MU:
        k = HK.key_push(CFG, HK.KEY_PUSH_N, mu)
        assert k["lock_factor"] >= HK.KEY_LOCK_MIN and k["bending_MPa"] < 30.0
        assert k["tail_N"] > 0.0 and k["edge_N"] > k["band_N"]   # the stand carries the moment
    lo, hi = HK.key_push(CFG, 30.0, 0.4), HK.key_push(CFG, 30.0, 0.2)
    assert lo["band_N"] < hi["band_N"]            # more friction, less clamp for the same push


def test_hood_model_rejects_a_key_leaning_on_the_hood():
    """Negative control: with the key's tail contact removed (so its moment
    could only go into the hood through friction, as in v0.4.2's model) the
    seat cannot stand at rest without much more friction."""
    from ouroboros import hoodkey as HK
    stx = {"forces_at_mu_0_3": {"ccw": {"gear_N": 0.45, "forces": {"bearer": 0.55}},
                                "cw": {"gear_N": 0.45, "forces": {"bearer": 0.55}}}}
    hm = HK.HoodModel(CFG, stx)
    band = HK.key_push(CFG, HK.KEY_PUSH_N, 0.3)["band_N"]
    assert hm.rest_mu(band) <= HK.REST_MU_MAX
    hm.all = [c_ for c_ in hm.all if c_[0] != "tail"]
    hm.cons = hm.all
    assert hm.rest_mu(band) > 2.0 * HK.REST_MU_MAX


def test_roller_pin_holes_key_the_print_flat():
    """T2: the roller pins' print flats face along the ring (tangential), and
    the D hole holds them so, so the roller's radial load never meets the
    flat."""
    import cadquery as cq
    from ouroboros import frames as F
    from ouroboros import stand as S
    for k in range(len(CFG.roller.angles_deg)):
        th = S.roller_polar(k, CFG)
        m = np.linalg.inv(F.rotor_to_world(CFG)) @ S.roller_pin_pose(k, CFG)
        assert abs(m[:3, 2] @ F.e_t(th)) > 0.999           # pin -Z (its flat) along -e_t
        assert m[:3, 2] @ F.e_t(th) > 0.0
        hole = S._roller_pin_hole(k, CFG)
        c = S.roller_radius_rt(CFG) * F.e_r(th) + CFG.rim_z * F.E_Z
        d_flat = 0.5 * CFG.roller.pin_d - S.PIN_FLAT + CFG.fits.snug
        inside = hole.isInside(cq.Vector(*(c - (d_flat - 0.05) * F.e_t(th))))
        outside = hole.isInside(cq.Vector(*(c - (d_flat + 0.05) * F.e_t(th))))
        assert inside and not outside


def test_step_export_does_not_depend_on_the_export_order(tmp_path):
    """U8: OpenCascade names a single part's PRODUCT after a session
    counter; the canonical STEP names it after the part, so a part exported
    alone or twice in one session gives the same bytes."""
    shape = A.part_shape("key_hood", CFG)
    files = []
    for k in range(2):
        EX.export_shape("key_hood", shape, EX.drop_pose(shape), tmp_path / str(k), CFG)
        files.append((tmp_path / str(k) / "step" / "key_hood.step").read_bytes())
    assert files[0] == files[1]
    text = files[0].decode()
    assert "STEP translator" not in text
    assert re.search(r"PRODUCT\('key_hood',\s*'key_hood'", text)


def test_hood_free_play_without_preload_is_bounded():
    """U1: with no preload (the key resting at first touch and self-locking)
    the hood can move its bearings only within its relieved faces, the key's
    clearances and its steps: a few tenths of a millimetre, and less into
    the mesh than the 0.05 mm envelope the mesh checks allow."""
    import importlib.util
    path = Path(__file__).resolve().parents[1] / "scripts" / "hood_free_play.py"
    spec = importlib.util.spec_from_file_location("hood_free_play", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    r = mod.free_play(CFG)["points_mm"]
    for p in ("spigot", "journal"):
        assert all(v is not None for v in r[p].values()), r[p]
        assert max(r[p].values()) < 0.5, r[p]
        assert r[p]["into_mesh"] < 0.05 and r[p]["front"] < 0.01, r[p]
    # with the touching faces' 0.02 mm CAD offsets open (V5): still bounded, and far inside
    # the 0.3 mm towards the ring that the mesh check's crank extremes cover
    r = mod.free_play(CFG, offsets=True)["points_mm"]
    for p in ("spigot", "journal"):
        assert max(r[p].values()) < 0.8 and r[p]["into_mesh"] < 0.1, r[p]


def test_checkpoint_resumes_with_the_same_code_only(tmp_path):
    """``validate --checkpoint``: a saved stage is reused by a run of the same code and
    configuration, and a run with another fingerprint starts afresh."""
    from ouroboros import checkpoint as CK
    calls = []

    def work():
        calls.append(1)
        return {"value": (1.5, 2)}
    try:
        d = CK.open_dir(tmp_path, CFG, extra="test")
        assert CK.stage("stage", work) == {"value": (1.5, 2)} and len(calls) == 1
        CK.save("case mesh ('a', 3)", [0.25])
        CK.open_dir(tmp_path, CFG, extra="test")               # a second run of the same code
        assert CK.stage("stage", work) == {"value": (1.5, 2)} and len(calls) == 1
        assert CK.load("case mesh ('a', 3)") == (True, [0.25])
        s = CK.summary()
        assert s["runs"] == 2 and s["reused_stages"] == ["stage"] and s["reused_cases"] == 1
        assert len(json.loads((d / "sessions.json").read_text())) == 2
        CK.open_dir(tmp_path, CFG, extra="other")              # another fingerprint
        assert CK.load("case mesh ('a', 3)") == (False, None)
        assert CK.stage("stage", work) and len(calls) == 2
        CK._STATE["extra"] = "changed"                         # code changed during the run
        with pytest.raises(RuntimeError):
            CK.save("late", 1)
    finally:
        CK.close()
    assert not CK.active() and CK.load("stage") == (False, None)


def test_key_stroke_counts_the_gaps_it_closes_first():
    """V1: the stroke estimate closes the drawn gaps first (the band's and the
    back wall's offsets, the pads' on 45 deg faces, the tip-back through the
    tail's channel clearance), covers every friction's band force, and stays
    within a budget that lies short of the end of the taper and the channel;
    the head and the pull hole stay above the roof."""
    from ouroboros import hoodkey as HK, stand as S
    st = HK.key_stroke(CFG)
    kg = S.key_geom(CFG)
    k = HK._key_points(CFG)
    gap_min = (2 * S.VSEAT_OFFSET + S.HOOD_PAD * math.sqrt(2.0)
               + kg["tail_clear"] * (k["z_band"] - k["z_edge"]) / (k["z_edge"] - k["z_tail"] + 10.0))
    assert all(r["gaps_mm"] >= gap_min / CFG.crank.key_taper for r in st["rows"])
    assert {r["mu"] for r in st["rows"]} == set(HK.KEY_MU) and len(st["rows"]) == 2 * len(HK.KEY_MU)
    lo = min(st["rows"], key=lambda r: r["band_N"])
    hi = max(st["rows"], key=lambda r: r["band_N"])
    assert lo["travel_mm"] < hi["travel_mm"]                 # more band force, more travel
    assert st["ok"] and st["deepest_mm"] <= S.KEY_STROKE < kg["cover_mm"] < kg["channel_mm"] + 1.0
    assert st["hole_with_scatter_mm"][0] > 0.5 * S.KEY_HOLE_D and st["head_with_scatter_mm"][0] > 1.0


def test_key_fit_thickens_only_the_printed_keys_taper():
    """V2: ``crank.key_fit`` makes the printed key thicker from its taper's
    start up (the tail unchanged), so it stops key_fit / taper higher in the
    same hood and stand; the stand and hood geometry do not move."""
    import dataclasses
    import cadquery as cq
    from ouroboros import stand as S
    fit = dataclasses.replace(CFG, crank=dataclasses.replace(CFG.crank, key_fit=0.1))
    k0, k1 = S.key_geom(CFG), S.key_geom(fit)
    for key in ("x", "y_r", "z_tip", "z_ts", "z_w", "z_floor", "band", "z_edge"):
        assert k0[key] == k1[key], key
    assert abs((k1["z_key"] - k0["z_key"]) - 0.1 / CFG.crank.key_taper) < 1e-9

    def front(cfg, z):                                     # key-local: thickness at height z
        sol = S.hood_key(cfg)
        bb = sol.intersect(cq.Solid.makeBox(20.0, 20.0, 0.01, cq.Vector(-10.0, -15.0, z))).BoundingBox()
        return -bb.ymin
    zt = k0["z_ts"] - k0["z_tip"]
    for z in (zt + 2.0, zt + 6.0, zt + 20.0):              # on the taper and the body
        assert abs(front(fit, z) - front(CFG, z) - 0.1) < 1e-3, z
    assert abs(front(fit, 2.0) - front(CFG, 2.0)) < 1e-6   # the tail is unchanged


def test_axial_knob_force_has_its_couple_about_the_crank_arm():
    """V3: an axial knob force acts at the crank radius; its couple goes to the
    bearings, and the worst arm direction gives no more capacity than none."""
    from ouroboros import hoodkey as HK
    stx = {"forces_at_mu_0_3": {"ccw": {"gear_N": 0.45, "forces": {"bearer": 0.55}},
                                "cw": {"gear_N": 0.45, "forces": {"bearer": 0.55}}}}
    hm = HK.HoodModel(CFG, stx)
    band = HK.key_push(CFG, HK.KEY_PUSH_N, 0.4)["band_N"]
    u = np.array([math.sin(math.radians(30.0)), 0.0, math.cos(math.radians(30.0))])
    o = np.zeros(3)
    w = [hm._load_vec(o, u, True, math.radians(a)) for a in HK.ARM_DEG]
    # equal and opposite at the two bearings: the net force is the same, the moment is not
    assert max(np.linalg.norm(x[0:3] - w[0][0:3]) for x in w) < 1e-9
    assert max(np.linalg.norm(x[3:6] - w[0][3:6]) for x in w) > 1e-3
    worst = hm.max_force(u, band, 0.4, 0.4)
    assert worst <= hm.max_force(u, band, 0.4, 0.4, arm=None) + 1e-9
    assert worst > 0.0


def test_reports_carry_the_version_of_the_evidence():
    """V6: every report under output/reports belongs to the same version as the
    validation (skipped while the validation has not been regenerated)."""
    rep_dir = ROOT / "output" / "reports"
    v = json.loads((rep_dir / "validation.json").read_text())["version"]
    if v != CFG.version:
        pytest.skip(f"validation.json is {v}, the code {CFG.version}: evidence not regenerated yet")
    for f in sorted(rep_dir.glob("*.json")):
        assert json.loads(f.read_text()).get("version") == CFG.version, f.name
