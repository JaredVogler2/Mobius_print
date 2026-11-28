"""Solid validity, assembly completeness, envelope and print-orientation
tests on the real CadQuery parts."""
import math

import numpy as np
import pytest

from ouroboros import assembly as A
from ouroboros import band as B
from ouroboros import coupons as C
from ouroboros import frames as F
from ouroboros import metrics as M
from ouroboros import printplan as PP
from ouroboros import rig as RG
from ouroboros.config import CFG


@pytest.fixture(scope="module")
def parts():
    return A.build(0.0, CFG)


@pytest.mark.parametrize("name", list(A.PART_BUILDERS))
def test_part_is_one_valid_solid(name):
    s = A.part_shape(name, CFG)
    assert s.isValid()
    assert len(s.Solids()) == 1
    assert s.Volume() > 1.0


def test_assembly_is_complete(parts):
    counts = A.part_counts(CFG)
    assert sum(counts.values()) == len(parts) == 37
    assert len(counts) == 24
    assert counts["roller"] == 2 and counts["pin_roller"] == 2
    assert counts["tusk_key"] == CFG.band.n_seg
    assert all(counts[A.band_name(k)] == 1 for k in range(CFG.band.n_seg))
    assert len({p.pid for p in parts}) == len(parts)                 # stable unique ids
    assert set(counts) == set(A.PART_BUILDERS)                       # every design is used
    assert {p.group for p in parts} == {"base", "rotor", "crank"}


def test_units_and_scale():
    """Millimetres: the band spans 2 * (R + tip radius) across."""
    v = np.vstack([M.part_vertices(A.band_name(k), CFG) for k in range(CFG.band.n_seg)])
    r = np.hypot(v[:, 0], v[:, 1])
    assert abs(r.max() - CFG.sweep_r_max) < 0.2
    assert abs(r.max() - 86.18) < 0.2


def test_band_segments_fill_the_loop():
    vol = sum(A.part_shape(A.band_name(k), CFG).Volume() for k in range(CFG.band.n_seg))
    b = CFG.band
    section = 2 * b.half_w * b.t - (4 - math.pi) * b.corner_r ** 2
    ideal = section * 2 * math.pi * b.r
    assert 0.90 * ideal < vol < 1.15 * ideal        # grooves remove; webs, tenons, feet and step bevels add


def test_orientation_matches_reference_surface():
    r = M.orientation_fidelity(CFG, fracs=(0.2, 0.5, 0.8))
    assert r["samples"] >= 3 * CFG.band.n_slats - 2 * CFG.band.n_seg   # web plate excluded
    assert r["max_abs_error_deg"] <= 5.0            # release criterion
    # flat slats: at most half a slat step (the facet limit) at the edges.  At
    # mid slat the bare bar is exact; the step bevels under each slat (sized
    # for the print bed, up to 3.8 mm deep) fatten the outline near the
    # band's edges and shift the measured long side by up to ~1.1 deg
    assert r["max_abs_error_deg"] <= r["facet_limit_deg"] + 0.5
    mid = [abs(row["error_deg"]) for row in r["rows"] if row["frac"] == 0.5]
    assert len(mid) == CFG.band.n_slats - CFG.band.n_seg and max(mid) < 1.3
    # the bevel under slat k+1 reaches into slat k's mid-section (hidden in
    # the seam) and widens its convex hull a little
    assert float(np.median(mid)) < 0.35


def test_envelope_including_crank_sweep():
    e = M.envelope(CFG, step_deg=30.0)
    assert e["within_target"], e["size"]
    assert e["min"][2] >= -1e-6                     # nothing below the desk


@pytest.mark.parametrize("name", list(A.PART_BUILDERS))
def test_print_orientation_rests_on_bed_and_fits(name):
    shape = A.part_shape(name, CFG)
    bb = F.exact_bbox(shape.moved(F.to_location(PP.print_pose(name, shape, CFG))))
    assert abs(bb.zmin) < 1e-6
    lim = CFG.prn.bed_x - 2 * CFG.prn.brim
    assert bb.xlen <= lim and bb.ylen <= lim and bb.zlen <= CFG.prn.bed_z


def test_segment_first_layer_is_the_joint_face():
    """The web/tenon plate lies on the bed: a large flat first layer."""
    for k in (0, 5):
        s = A.part_shape(A.band_name(k), CFG).moved(F.to_location(B.segment_print_matrix(k, CFG)))
        v = np.array([p.toTuple() for p in s.tessellate(0.05, 0.2)[0]])
        on_bed = v[np.abs(v[:, 2] - v[:, 2].min()) < 1e-3]     # the joint face, whatever its offset
        assert len(on_bed) > 20
        assert np.ptp(on_bed[:, 0]) > 40.0          # the whole slat end is down


def test_rig_and_coupons_are_valid():
    for name in RG.part_counts(CFG):
        s = A.part_shape(name, CFG)
        assert s.isValid() and len(s.Solids()) == 1
    assert len(RG.rig_segments(CFG)) == 3
    for name, fn in C.COUPONS.items():
        s = fn(CFG)
        assert s.isValid() and len(s.Solids()) == 1, name
