"""Coverage check of the hood-seat gate's knob directions (a check, not a gate).

`hoodkey.hood_seat` takes the knob force in 62 directions: square to the crank every 10 deg,
tilted 30 deg towards and away from its axis every 30 deg, and along it.  The largest force the
clamped hood carries along a direction is the radial function of a convex set, which can dip
between the sampled directions.  For each friction (key and pads alike) and with frictionless
pads, this script starts from the sampled worst direction and refines it: every 1 deg about the
crank over +-12 deg and every 3 deg of axial tilt over +-36 deg, then every 0.25 / 0.75 deg
round the best.  It uses the validation's own statics (`output/reports/validation.json`) and
writes `output/reports/knob_directions.json`.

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


def refine(hm, band, mu_pad, mu_key) -> dict:
    lims = [(hm.max_force(u, band, mu_pad, mu_key), u) for u in HK.knob_directions()]
    f0, u0 = min(lims, key=lambda t: t[0])
    th0, ph0 = math.atan2(u0[2], u0[1]), math.asin(max(-1.0, min(1.0, float(u0[0]))))
    best = (f0, th0, ph0)
    for dth in np.radians(np.arange(-12.0, 12.01, 1.0)):
        for ph in np.radians(np.arange(-36.0, 36.01, 3.0)):
            f = hm.max_force(u_of(th0 + dth, ph), band, mu_pad, mu_key)
            if f < best[0]:
                best = (f, th0 + dth, ph)
    f1, th1, ph1 = best
    for dth in np.radians(np.arange(-1.0, 1.01, 0.25)):
        for dph in np.radians(np.arange(-3.0, 3.01, 0.75)):
            f = hm.max_force(u_of(th1 + dth, ph1 + dph), band, mu_pad, mu_key)
            if f < best[0]:
                best = (f, th1 + dth, ph1 + dph)
    return dict(sampled_N=f0, sampled_deg=[math.degrees(th0), math.degrees(ph0)],
                refined_N=best[0], refined_deg=[math.degrees(best[1]), math.degrees(best[2])],
                change_pct=100.0 * (best[0] / f0 - 1.0))


def main() -> None:
    rep = json.loads((ROOT / "output" / "reports" / "validation.json").read_text())
    assert rep["version"] == CFG.version, (rep["version"], CFG.version)
    hm = HK.HoodModel(CFG, rep["statics"])
    t0 = time.time()
    out = dict(method=__doc__.split("\n\n")[1].replace("\n", " "), cases={})
    for mu in HK.KEY_MU:
        band = rep["hood_seat"]["cases"][f"{mu:.1f}"]["key"]["band_N"]
        for label, mp in (("pads", mu), ("frictionless_pads", 0.0)):
            r = refine(hm, band, mp, mu)
            out["cases"][f"{mu:.1f}_{label}"] = r
            print(f"mu {mu:.1f} {label:17s}: sampled {r['sampled_N']:6.3f} N at "
                  f"({r['sampled_deg'][0]:6.1f}, {r['sampled_deg'][1]:5.1f}) deg; refined "
                  f"{r['refined_N']:6.3f} N at ({r['refined_deg'][0]:6.2f}, {r['refined_deg'][1]:6.2f}) deg "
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
