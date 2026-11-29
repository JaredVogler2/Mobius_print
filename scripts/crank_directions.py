#!/usr/bin/env python
"""Extra crank extremes at any tilt/yaw direction (a coverage tool, not a gate).

``tolerance.crank_cases`` drives the crank train to 34 extremes, among them a
tilt/yaw mix every 30 deg (``COMB_DEG``), and the validation then refines the
direction with the least play to 5 deg (``analysis.mesh_tolerance_check``).
This script takes the same programme (``tolerance.crank_pose``: the
``dir_<a>`` mixes, free float, and ``dir_<a>_out``, full outward float first;
same probes, hex plays, hood play, bounds and 0.05 mm envelope) at other
directions and runs the same exact mesh check on them (``analysis._mesh_case``:
interference with the root lands, free play both ways, tip clearance, the
rotor's rest pose and its gaps to the notch and the catcher).

    python scripts/crank_directions.py 285 315          # degrees, tilt -> yaw
    python scripts/crank_directions.py 285 315 --lp-only

Writes ``output/reports/crank_directions.json``.
"""
import json
import sys
import time
from pathlib import Path

from ouroboros import analysis as AN, tolerance as TL
from ouroboros.config import CFG

ENVELOPE = 0.05
N_PHASE = 3
OUT = Path(__file__).resolve().parents[1] / "output" / "reports" / "crank_directions.json"


def main(argv) -> None:
    angles = [float(a) for a in argv if not a.startswith("--")]
    names = [f"dir_{a:03.0f}{s}" for a in angles for s in ("", "_out")]
    if "--lp-only" in argv:
        for n in names:
            i = TL.crank_pose(n, CFG, margin=-ENVELOPE).info
            print(f"{n:14s} tilt {i['tilt_deg']:+.3f} yaw {i['yaw_deg']:+.3f} "
                  f"float {i['end_float_mm']:+.3f} hood {i['hood_shift_mm']:+.3f}")
        return
    out = {}
    for n in names:
        t0 = time.time()
        e = AN._mesh_case(n, CFG, N_PHASE, True, ENVELOPE)
        out[n] = {k: e[k] for k in ("tilt_deg", "yaw_deg", "end_float_mm", "hood_shift_mm", "tip_deg",
                                    "max_interference_mm3", "min_play_deg", "mean_total_play_deg",
                                    "play_by_phase_deg", "tip_clearance_mm", "notch_gap_mm",
                                    "catcher_gap_mm", "lip_interference_mm3")}
        print(f"{n:14s} tilt {e['tilt_deg']:+.3f} yaw {e['yaw_deg']:+.3f} float {e['end_float_mm']:+.3f}  "
              f"interference {e['max_interference_mm3']:.4f}  play {e['min_play_deg']:.3f}  "
              f"tip {e['tip_clearance_mm']:.3f}  notch {e['notch_gap_mm']:.3f}  "
              f"catcher {e['catcher_gap_mm']:.3f}  ({time.time() - t0:.0f} s)", flush=True)
    OUT.write_text(json.dumps(dict(version=CFG.version, envelope_mm=ENVELOPE, n_phase=N_PHASE,
                                   cases=out), indent=1))
    print("wrote", OUT)


if __name__ == "__main__":
    main(sys.argv[1:])
