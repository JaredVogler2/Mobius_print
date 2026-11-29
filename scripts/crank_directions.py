#!/usr/bin/env python
"""Extra crank extremes between the validated ones (a coverage check, not a gate).

``tolerance.crank_cases`` drives the crank train to 34 extremes, among them a
tilt/yaw mix every 30 deg (``COMB_DEG``).  This script solves the same linear
programme (same probes, hex plays, bounds and 0.05 mm envelope) for other
tilt/yaw directions, at free float and at full outward float, and runs the
same exact mesh check on them (``analysis._mesh_case``: interference with
the root lands, free play both ways, tip clearance, the rotor's rest pose and
its gaps to the notch and the catcher).

    python scripts/crank_directions.py 285 315          # degrees, tilt -> yaw
    python scripts/crank_directions.py 285 315 --lp-only

Writes ``output/reports/crank_directions.json``.
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

from ouroboros import analysis as AN, drive as D, frames as F, gears as G, tolerance as TL
from ouroboros.config import CFG

ENVELOPE = 0.05
N_PHASE = 3
OUT = Path(__file__).resolve().parents[1] / "output" / "reports" / "crank_directions.json"


def extra_cases(angles, cfg=CFG, envelope=ENVELOPE) -> list:
    """Add ``mix_<a>`` and ``mix_<a>_out`` crank poses to the cached case set
    the mesh check reads; returns their names."""
    margin = -envelope
    cases = TL.crank_cases(cfg, margin=margin)
    pr = TL.bearing_probes(cfg)
    st, f = D.stations(cfg), cfg.fits
    L = TL.crank_frame(cfg)
    Li = np.linalg.inv(L)
    lx = L[0, 3]
    IX, N = TL.IX, TL.NVAR
    cp = np.array([0.5 * (st["spig0"] + st["hub1"]) - lx, 0.0, 0.0])
    cq = np.array([0.5 * (st["sleeve0"] + st["sleeve1"]) - lx, 0.0, 0.0])
    Ab = TL._rows_moving(pr["P"], pr["N"], pr["body"].astype(int), cp, cq)
    bb = pr["G"] - margin
    for ends, centre, iu, ir in (((st["spig0"], st["hub1"]), cp[0] + lx, IX["u"], IX["p"]),
                                 ((st["sleeve0"], st["sleeve1"]), cq[0] + lx, IX["v"], IX["q"])):
        rows, rhs = TL._hex_rows(ends, centre, iu, ir, f.hex, min(margin, 0.0))
        Ab = np.vstack([Ab, rows])
        bb = np.concatenate([bb, rhs])
    bounds = [(None, None)] * N
    bounds[IX["s"]] = (margin - (st["sleeve0"] - st["hub1"]), (st["arm0"] - st["sleeve1"]) - margin)
    WY = np.zeros(N); WY[IX["wy"]] = 1; WY[IX["p"]] = 1
    WZ = np.zeros(N); WZ[IX["wz"]] = 1; WZ[IX["p"] + 1] = 1
    TX = np.zeros(N); TX[0] = 1

    def pose(T, W):
        ang = float(np.linalg.norm(W))
        R = F.rot(W / ang, ang) if ang > 1e-12 else np.eye(4)
        return L @ F.trans(T) @ R @ Li
    names = []
    for a in angles:
        mix = math.cos(math.radians(a)) * WY + math.sin(math.radians(a)) * WZ
        for name, stages in ((f"mix_{a:03d}", [(mix, .999)]),
                             (f"mix_{a:03d}_out", [(TX, .999), (mix, .999)])):
            v, _ = TL._solve_pose(stages, Ab, bb, bounds, cfg)
            t = v[0:3]
            w = np.array([0.0, v[IX["wy"]], v[IX["wz"]]])
            u = np.array([0.0, v[IX["u"]], v[IX["u"] + 1]])
            ph = np.array([0.0, v[IX["p"]], v[IX["p"] + 1]])
            vv = np.array([v[IX["s"]], v[IX["v"]], v[IX["v"] + 1]])
            ps = np.array([0.0, v[IX["q"]], v[IX["q"] + 1]])
            cases[name] = TL.CrankPose(
                pose(t + u - np.cross(ph, cp), w + ph), pose(t + vv - np.cross(ps, cq), w + ps),
                np.eye(4), dict(end_float_mm=round(float(t[0]), 4),
                                tilt_deg=round(math.degrees(w[1] + ph[1]), 4),
                                yaw_deg=round(math.degrees(w[2] + ph[2]), 4),
                                pinion_rock_deg=round(math.degrees(float(np.hypot(ph[1], ph[2]))), 4),
                                limited_by=[]), pose(t, w))
            names.append(name)
    return names


def main(argv) -> None:
    angles = [int(a) for a in argv if not a.startswith("--")]
    names = extra_cases(angles)
    cases = TL.crank_cases(CFG, margin=-ENVELOPE)
    if "--lp-only" in argv:
        for n in names:
            i = cases[n].info
            print(f"{n:14s} tilt {i['tilt_deg']:+.3f} yaw {i['yaw_deg']:+.3f} float {i['end_float_mm']:+.3f}")
        return
    out = {}
    for n in names:
        t0 = time.time()
        e = AN._mesh_case(n, CFG, N_PHASE, True, ENVELOPE)
        out[n] = {k: e[k] for k in ("tilt_deg", "yaw_deg", "end_float_mm", "tip_deg",
                                    "max_interference_mm3", "min_play_deg", "mean_total_play_deg",
                                    "tip_clearance_mm", "notch_gap_mm", "catcher_gap_mm",
                                    "lip_interference_mm3")}
        print(f"{n:14s} tilt {e['tilt_deg']:+.3f} yaw {e['yaw_deg']:+.3f} float {e['end_float_mm']:+.3f}  "
              f"interference {e['max_interference_mm3']:.4f}  play {e['min_play_deg']:.3f}  "
              f"tip {e['tip_clearance_mm']:.3f}  notch {e['notch_gap_mm']:.3f}  "
              f"catcher {e['catcher_gap_mm']:.3f}  ({time.time() - t0:.0f} s)", flush=True)
    OUT.write_text(json.dumps(dict(envelope_mm=ENVELOPE, n_phase=N_PHASE, cases=out), indent=1))
    print("wrote", OUT)


if __name__ == "__main__":
    main(sys.argv[1:])
