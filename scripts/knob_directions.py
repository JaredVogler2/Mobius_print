"""Coverage check of the hood-seat gate's knob directions (a check, not a gate).

`hoodkey.hood_seat` takes the knob force in 62 directions: square to the crank every 10 deg,
tilted 30 deg towards and away from its axis every 30 deg, and along it; an axial force acts at
the crank radius, so its couple depends on where the crank arm stands, taken every 30 deg.  The
largest force the clamped hood carries along a direction is the radial function of a convex
set, which can dip between the sampled directions.  For each friction (key and pads alike) and
with frictionless pads, this script starts from the three sampled worst (direction, arm) pairs
and refines each: every 3 deg about the crank over +-12 deg, every 6 deg of axial tilt over
+-24 deg and every 15 deg of the arm over +-30 deg, then every 1 / 2 / 5 deg round the best.
It uses the validation's own statics (`output/reports/validation.json`) and writes
`output/reports/knob_directions.json`.

    uv run python scripts/knob_directions.py
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ouroboros import hoodkey as HK  # noqa: E402
from ouroboros.config import CFG  # noqa: E402


def u_of(th: float, ph: float) -> np.ndarray:
    """Unit knob force: ``th`` about the crank axis (0 = +y), ``ph`` towards +x (the crank)."""
    return np.array([math.sin(ph), math.cos(ph) * math.cos(th), math.cos(ph) * math.sin(th)])


def _grid(hm, band, mu_pad, mu_key, start, steps):
    """Best (force, th, ph, arm) on a grid of offsets round ``start`` (radians)."""
    f0, th0, ph0, ar0 = start
    best = start
    (dth, nth), (dph, nph), (dar, nar) = steps
    for i in range(-nth, nth + 1):
        for j in range(-nph, nph + 1):
            ph = ph0 + j * dph
            u = u_of(th0 + i * dth, ph)
            arms = [None] if abs(u[0]) <= 1e-12 else [ar0 + k * dar for k in range(-nar, nar + 1)]
            for ar in arms:
                f = hm.max_force(u, band, mu_pad, mu_key, arm=ar)
                if f < best[0]:
                    best = (f, th0 + i * dth, ph, ar0 if ar is None else ar)
    return best


def refine(hm, band, mu_pad, mu_key) -> dict:
    starts = []
    for u in HK.knob_directions():
        f, arm = hm.max_force_arm(u, band, mu_pad, mu_key)
        th, ph = math.atan2(u[2], u[1]), math.asin(max(-1.0, min(1.0, float(u[0]))))
        starts.append((f, th, ph, math.radians(arm) if arm is not None else 0.0))
    starts.sort(key=lambda t: t[0])
    r = math.radians
    best = starts[0]
    for st in starts[:3]:
        b = _grid(hm, band, mu_pad, mu_key, st, ((r(3.0), 4), (r(6.0), 4), (r(15.0), 2)))
        if b[0] < best[0]:
            best = b
    best = _grid(hm, band, mu_pad, mu_key, best, ((r(1.0), 3), (r(2.0), 3), (r(5.0), 3)))
    f0, th0, ph0, ar0 = starts[0]
    return dict(sampled_N=f0, sampled_deg=[math.degrees(th0), math.degrees(ph0), math.degrees(ar0)],
                refined_N=best[0],
                refined_deg=[math.degrees(best[1]), math.degrees(best[2]), math.degrees(best[3])],
                change_pct=100.0 * (best[0] / f0 - 1.0))


def main() -> None:
    rep = json.loads((ROOT / "output" / "reports" / "validation.json").read_text())
    assert rep["version"] == CFG.version, (rep["version"], CFG.version)
    hm = HK.HoodModel(CFG, rep["statics"])
    t0 = time.time()
    out = dict(version=CFG.version, method=__doc__.split("\n\n")[1].replace("\n", " "),
               cases={})
    for mu in HK.KEY_MU:
        band = rep["hood_seat"]["cases"][f"{mu:.1f}"]["key"]["band_N"]
        for label, mp in (("pads", mu), ("frictionless_pads", 0.0)):
            r = refine(hm, band, mp, mu)
            out["cases"][f"{mu:.1f}_{label}"] = r
            print(f"mu {mu:.1f} {label:17s}: sampled {r['sampled_N']:6.3f} N at "
                  f"({r['sampled_deg'][0]:6.1f}, {r['sampled_deg'][1]:5.1f}; arm {r['sampled_deg'][2]:5.0f}) "
                  f"deg; refined {r['refined_N']:6.3f} N at ({r['refined_deg'][0]:6.2f}, "
                  f"{r['refined_deg'][1]:6.2f}; arm {r['refined_deg'][2]:5.1f}) deg "
                  f"({r['change_pct']:+.1f} %)", flush=True)
    pads = [v for k, v in out["cases"].items() if k.endswith("_pads") and "frictionless" not in k]
    out["refined_min_N"] = min(v["refined_N"] for v in pads)
    out["refined_min_frictionless_N"] = min(v["refined_N"] for k, v in out["cases"].items()
                                            if "frictionless" in k)
    out["largest_change_pct"] = min(v["change_pct"] for v in out["cases"].values())
    out["required_N"] = rep["hood_seat"]["required_N"]
    out["seconds"] = time.time() - t0
    p = ROOT / "output" / "reports" / "knob_directions.json"
    p.write_text(json.dumps(out, indent=1))
    print(f"refined minimum {out['refined_min_N']:.3f} N (frictionless pads "
          f"{out['refined_min_frictionless_N']:.3f} N; required {out['required_N']:.3f} N) -> {p}")


if __name__ == "__main__":
    main()
