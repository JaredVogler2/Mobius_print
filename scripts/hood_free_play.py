#!/usr/bin/env python
"""How far the hood and its key can move with no preload (a bound, not a gate).

The key has been pushed down until its taper touches the hood's band, and no
further: nothing is clamped.  Hood and key are rigid; every face that can
touch is a set of corner points with its drawn gap (linear, small motions):

* the hood's four V sections on the stand's ramp and upper jaw (the seat pads
  touching, the relieved sections 0.48 mm off), its axial steps (0.15 mm);
* the band on the key's taper (touching), the key's back on the stand's back
  wall (touching), its tail in the channel (``Fits.snug``), its front above
  the channel (``KEY_SLACK``), its back under the hood's roof (``KEY_ROOF_GAP``),
  its sides in both slots (``Fits.snug``).

The touching faces are drawn 0.02 mm apart (CAD offsets).  The bound is given
with those offsets closed (the key resting on its band, the pads on the jaws)
and, as a sensitivity, open (fifth review, V5).

The key is self-locking, so it does not rise.  The linear programme gives the
largest motion of the crank's two bearings (the spigot's cheek bearing and the
journal) in each direction, and of the hood's roof at the key.

    python scripts/hood_free_play.py

Writes ``output/reports/hood_free_play.json``.
"""
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import linprog

from ouroboros import drive as D, frames as F, hoodkey as HK, stand as S
from ouroboros.config import CFG

OUT = Path(__file__).resolve().parents[1] / "output" / "reports" / "hood_free_play.json"


def contacts(cfg=CFG, offsets: bool = False) -> list:
    """(name, body_a, body_b, point, normal on a, gap); ``offsets``: the touching
    faces keep their 0.02 mm CAD offsets as gaps."""
    c, f = cfg.crank, cfg.fits
    tb, kg = S.tower_box(cfg), S.key_geom(cfg)
    yc, zc = tb["yc"], tb["zc"]
    r2 = math.sqrt(2.0)
    y_tip = yc - 0.8
    out = []
    secs = S._hood_sections(cfg)
    for i, (xa, xb, r, gap) in enumerate(secs):
        pad = gap == S.HOOD_PAD
        if i == 0:
            xb -= S.CHEEK_RELIEF
        off = (r - gap) * r2
        y_rear = tb["y1"] - (S.HOOD_BED_RELIEF if pad else 0.0)
        z_roof = tb["z_top"] - (S.HOOD_ROOF_RELIEF if pad else 0.0)
        ramp = [(y, zc + yc - y - off) for y in (y_tip, y_rear)]
        y_roof = z_roof - zc + yc - off
        jaw = [(y, zc - yc + y + off) for y in (y_tip, y_roof)]
        g = (S.HOOD_PAD if offsets else 0.0) if pad else gap - (0.0 if offsets else S.HOOD_PAD)
        for name, pts, n in (("ramp", ramp, (0.0, 1.0, 1.0)), ("jaw", jaw, (0.0, 1.0, -1.0))):
            for x in (xa, xb):
                for y, z in pts:
                    out.append((f"sec{i}_{name}", "H", "S", np.array([x, y, z]), np.array(n) / r2, g))
    a = math.atan(c.key_taper)
    nb = np.array([0.0, math.cos(a), math.sin(a)])
    hw = 0.5 * c.key_w - 0.3
    xk = kg["x"]
    ze = kg["z_edge"] - S.KEY_EDGE_LAND
    b0, b1 = kg["band"]
    off = S.VSEAT_OFFSET if offsets else 0.0
    for x in (xk - hw, xk + hw):
        for z in (b0, b1):
            out.append(("band", "K", "H", np.array([x, kg["y_r"] - kg["t"](z), z]), nb, off))
        for z in (ze, kg["z_key"]):
            out.append(("back", "K", "S", np.array([x, kg["y_r"], z]), np.array([0.0, -1.0, 0.0]), off))
        out.append(("tail", "K", "S", np.array([x, kg["y_r"] - S.KEY_T_TAIL, kg["z_key"]]),
                    np.array([0.0, 1.0, 0.0]), kg["tail_clear"]))
        out.append(("front_slack", "K", "S", np.array([x, kg["y_r"] - kg["t"](ze), ze]),
                    np.array([0.0, 1.0, 0.0]), S.KEY_SLACK))
        for z in (b1, tb["z_top"]):
            out.append(("roof", "K", "H", np.array([x, kg["y_r"], z]), np.array([0.0, -1.0, 0.0]),
                        S.KEY_ROOF_GAP))
    for sgn in (1.0, -1.0):                            # the key's sides in both slots
        x = xk - sgn * 0.5 * c.key_w
        for z, other in ((kg["z_key"], "S"), (ze, "S"), (b0, "H"), (tb["z_top"], "H")):
            for y in (kg["y_r"] - 1.0, kg["y_r"] - 3.5):
                out.append(("side", "K", other, np.array([x, y, z]), np.array([sgn, 0.0, 0.0]), f.snug))
    for name, a_, b_, P, n in HK.contacts(cfg):          # the hood's axial steps
        if name.startswith("step"):
            out.append((name, a_, b_, P, n, S.HOOD_FIT))
    return out


def free_play(cfg=CFG, offsets: bool = False) -> dict:
    cs = contacts(cfg, offsets)
    st = D.stations(cfg)
    ax = F.crank_axis_world(cfg)
    O = np.array([0.5 * (st["cheek0"] + st["tower1"]), ax[1], ax[2]])   # reference point
    idx = {"H": 0, "K": 6}
    rows, rhs = [], []
    for name, A, B, P, n, gap in cs:
        r = np.zeros(12)
        for body, sgn in ((A, 1.0), (B, -1.0)):
            if body == "S":
                continue
            k = idx[body]
            r[k:k + 3] += sgn * n
            r[k + 3:k + 6] += sgn * np.cross(P - O, n)
        rows.append(-r)                                   # n . (u_a - u_b) >= -gap
        rhs.append(gap)
    A_ub, b_ub = np.array(rows), np.array(rhs)
    bounds = [(-3.0, 3.0)] * 3 + [(-0.1, 0.1)] * 3 + [(-3.0, 3.0)] * 2 + [(-3.0, 0.0)] + [(-0.1, 0.1)] * 3

    def disp(Q):                                          # rows: hood displacement of Q
        M = np.zeros((3, 12))
        M[:, 0:3] = np.eye(3)
        d = Q - O
        M[:, 3:6] = np.array([[0.0, d[2], -d[1]], [-d[2], 0.0, d[0]], [d[1], -d[0], 0.0]])
        return M
    points = {"spigot": np.array([0.5 * (st["cheek0"] + st["cheek1"]), ax[1], ax[2]]),
              "journal": np.array([0.5 * (st["tower0"] + st["tower1"]), ax[1], ax[2]]),
              "roof_at_key": np.array([S.key_geom(cfg)["x"], S.key_geom(cfg)["y_r"] + S.KEY_ROOF_GAP,
                                       S.tower_box(cfg)["z_top"]])}
    dirs = {"rear": (0, 1, 0), "front": (0, -1, 0), "up": (0, 0, 1), "down": (0, 0, -1),
            "rear_up": (0, 1, 1), "rear_down": (0, 1, -1), "out": (1, 0, 0), "in": (-1, 0, 0),
            "out_of_mesh": tuple(np.asarray(S.load_dir(cfg))),     # along the rotor axis, away from the ring
            "into_mesh": tuple(-np.asarray(S.load_dir(cfg)))}
    out = {}
    for pn, Q in points.items():
        M = disp(Q)
        res = {}
        for dn, d in dirs.items():
            d = np.asarray(d, float)
            d /= np.linalg.norm(d)
            r = linprog(-(d @ M), A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs")
            res[dn] = round(float(-r.fun), 4) if r.status == 0 else None
        out[pn] = res
    return dict(points_mm=out, n_contacts=len(cs))


def main() -> None:
    closed, opened = free_play(offsets=False), free_play(offsets=True)
    for label, r in (("offsets closed", closed), ("offsets open", opened)):
        print(label)
        for pn, res in r["points_mm"].items():
            print(f"  {pn:12s} " + "  ".join(f"{k} {v:.3f}" for k, v in res.items()))
    rep = dict(version=CFG.version, points_mm=closed["points_mm"],
               points_mm_offsets_open=opened["points_mm"], n_contacts=closed["n_contacts"],
               note="no preload; rigid hood and key; the key does not rise (self-locking); linear in "
                    "small motions; drawn gaps, the touching faces' 0.02 mm CAD offsets closed "
                    "(points_mm) or open (points_mm_offsets_open)")
    OUT.write_text(json.dumps(rep, indent=1))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
