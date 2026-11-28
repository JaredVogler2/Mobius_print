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
    parts = {p.pid: p for p in A.build(0.0, CFG)}
    assert AN.classify(parts["PNN-01"], parts["RNG-01"]) == "mesh"
    assert AN.classify(parts["RNG-01"], parts["STD-01"]) == "bearing"
    assert AN.classify(parts["SLV-01"], parts["CAP-01"]) == "bearing"
    assert AN.classify(parts["BND-01"], parts["RNG-01"]) == "rigid"
    assert AN.classify(parts["BND-01"], parts["STD-01"]) is None       # must stay clear
    assert AN.classify(parts["PNN-01"], parts["STD-01"]) is None
    assert AN.classify(parts["CRK-01"], parts["BND-07"]) is None


def test_full_cycle_sweep_coarse(checker):
    """Whole repeat cycle (5 crank turns) at 30 deg of crank: no collision,
    no penetration at the running fits, >= 1 mm everywhere else."""
    phis = np.linspace(0.0, K.repeat_period(CFG), 60, endpoint=False)   # every 30 deg
    r = checker.sweep(phis)
    assert r["n_poses"] == 60
    assert r["collisions"] == [] and r["mating_hits"] == []
    assert r["global_min"] >= 1.0, (r["global_min"], r["global_min_pair"])


def test_sweep_with_backlash_and_running_clearance(checker):
    b = math.radians(K.backlash(CFG)["mesh_rotor_deg"])
    c = 1.4 * CFG.fits.sliding
    phis = np.linspace(0.0, K.repeat_period(CFG), 20, endpoint=False)    # every 90 deg
    for kw in (dict(lag=b), dict(lag=-b), dict(rotor_shift=[0, 0, c]),
               dict(rotor_shift=[0, 0, -c]), dict(rotor_shift=[0, -c, 0])):
        fc = FC.FastChecker(CFG, builder=lambda phi, lag=None, kw=kw: A.build(phi, CFG, **kw))
        fc.share(checker)
        r = fc.sweep(phis)
        assert r["collisions"] == [], kw
        assert r["global_min"] >= 0.5, (kw, r["global_min"], r["global_min_pair"])


def test_a_real_clash_is_detected(checker):
    """Negative control: push the rotor 6 mm down its axis into the stand."""
    parts = A.build(0.0, CFG, rotor_shift=[0, 0, -6.0])
    r = checker.check(0.0, parts=parts)
    assert r["collisions"] or r["mating_hits"]


def test_assembly_paths_are_clear(checker):
    """Every assembly step in order: rotor into the shoes, crank from the
    rear and up the ramp into mesh, hood from the rear, cap pin from above."""
    ap = FC.assembly_paths(checker, CFG, step=1.0)
    for key in ("rotor_lowering", "crank_approach", "crank_insertion", "hood_insertion",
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


@pytest.mark.parametrize("name", ["crank_cap", "knob", "tusk_key", "pin_cap"])
def test_parts_print_without_support(tmp_path, name):
    from ouroboros import printability as PR
    shape = A.part_shape(name, CFG)
    EX.export_shape(name, shape, PP.print_pose(name, shape, CFG), tmp_path, CFG)
    r = PR.analyse_stl(tmp_path / "stl" / f"{name}.stl", pixel=0.15)
    assert r["max_reach_mm"] <= PR.REACH_OK + 0.2, r["worst"][:2]


def test_an_unsupported_overhang_is_detected():
    """Negative control: a mushroom (20 mm cap on a 6 mm stem) needs support."""
    import trimesh
    from ouroboros import printability as PR
    stem = trimesh.creation.cylinder(radius=3.0, height=10.0)
    stem.apply_translation([0, 0, 5.0])
    cap = trimesh.creation.cylinder(radius=10.0, height=2.0)
    cap.apply_translation([0, 0, 11.0])
    r = PR.analyse(trimesh.util.concatenate([stem, cap]), pixel=0.2)
    assert 6.0 < r["max_reach_mm"] < 8.0
    assert abs(r["worst"][0]["z"] - 10.1) < 0.21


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
    assert max(c["handle_force_N"] for c in tq["cases"]) < 5.0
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


@pytest.mark.slow
def test_bevel_mesh_is_conjugate_on_solids():
    r = AN.bevel_mesh_check(CFG, n_phase=3)
    assert r["max_interference_mm3"] < 1e-3
    assert abs(r["play_mean_deg"] - r["design_backlash_crank_deg"]) < 0.08
    assert r["transmission_error_deg"] < 0.2


@pytest.mark.slow
def test_joints_do_not_interpenetrate():
    rows = AN.static_check(CFG)
    assert len(rows) >= 3 * CFG.band.n_seg
    assert all(r["interference_mm3"] < 1e-3 for r in rows)
