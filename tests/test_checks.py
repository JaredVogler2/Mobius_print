"""Collision, gear-mesh, joint and export round-trip tests."""
import json
import math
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
    half_b = 0.5 * math.radians(K.backlash(CFG)["mesh_rotor_deg"])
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
    on the bearer), hood from the rear, cap pin from above."""
    ap = FC.assembly_paths(checker, CFG, step=1.0)
    for key in ("roller_1_into_fork", "roller_1_pin", "roller_2_into_fork", "roller_2_pin",
                "rotor_lowering", "crank_approach", "crank_insertion", "hood_insertion",
                "pin_insertion"):
        assert ap[key]["clear"], (key, ap[key].get("first_hit"))
    assert ap["crank_approach"]["lowest_point_above_desk_mm"] > 0.0
    assert ap["hood_insertion"]["lowest_point_above_desk_mm"] > 0.0


def test_blocked_assembly_paths_are_detected(checker):
    """Negative controls: a bevel pinion cannot be lifted straight up out of
    mesh, and the hood cannot leave while the cap pin is in."""
    up = [np.array([0.0, 0.0, s_]) for s_ in np.arange(1.0, 30.1, 1.0)]
    assert not FC._walk(checker, CFG, "crank", up, absent=("CAP-01", "PIN-C1"))["clear"]
    back = [np.array([0.0, s_, 0.0]) for s_ in np.arange(1.0, 10.1, 1.0)]
    assert not FC._walk(checker, CFG, ("CAP-01",), back)["clear"]


@pytest.mark.parametrize("name", ["crank_cap", "knob", "tusk_key", "pin_cap", "pinion", "roller"])
def test_parts_print_without_support(tmp_path, name):
    from ouroboros import printability as PR
    shape = A.part_shape(name, CFG)
    EX.export_shape(name, shape, PP.print_pose(name, shape, CFG), tmp_path, CFG)
    r = PR.analyse_stl(tmp_path / "stl" / f"{name}.stl", layer=PP.plan(CFG)[name].layer, pixel=0.15)
    assert r["max_reach_mm"] <= PR.REACH_OK + 0.2, r["worst"][:2]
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
    nr, nf = ST._flank_normals(CFG)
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
    """C1/M1: at every extreme of the crank's bearing clearances, with the
    rotor resting on the bearer (or the notch), the teeth never interfere
    and keep free play on both flanks."""
    r = AN.mesh_tolerance_check(CFG, n_phase=1)
    assert r["max_interference_mm3"] < 1e-3, r["cases"]
    assert r["min_play_deg"] > 0.05, r["worst_case"]


@pytest.mark.slow
def test_contact_pairs_keep_their_other_surfaces_clear():
    """M3: rollers, teeth and bearer touch only where they are meant to."""
    r = AN.surface_clearances(CFG, phis=(0.0, 0.11))
    assert r["ok"], (r["min_mm"], r["worst"])


@pytest.mark.slow
def test_joints_do_not_interpenetrate():
    rows = AN.static_check(CFG)
    assert len(rows) >= 3 * CFG.band.n_seg
    assert all(r["interference_mm3"] < 1e-3 for r in rows)
