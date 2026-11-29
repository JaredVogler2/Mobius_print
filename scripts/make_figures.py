#!/usr/bin/env python
"""Documentation figures computed from the configuration and the real
profile functions (no hand-drawn geometry).  Writes docs/images/*.png."""
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon

from ouroboros import band as B, drive as D, frames as F, gears as G, kinematics as K, track as T
from ouroboros.config import CFG

OUT = Path(__file__).resolve().parents[1] / "docs" / "images"
OUT.mkdir(parents=True, exist_ok=True)
c = CFG
b = c.band

# ---- 1. reference surface and orientation field ---------------------------
fig = plt.figure(figsize=(12, 5.2))
ax = fig.add_subplot(1, 2, 1, projection="3d")
th = np.linspace(0, 2 * np.pi, 241)
for s in np.linspace(-b.half_w, b.half_w, 9):
    p = np.array([F.band_point(t, s) for t in th])
    ax.plot(p[:, 0], p[:, 1], p[:, 2], color="#5b3fd0", lw=0.6)
for k in range(b.n_slats):
    t = 2 * np.pi * k / b.n_slats
    p0, p1 = F.band_point(t, -b.half_w), F.band_point(t, b.half_w)
    ax.plot(*zip(p0, p1), color="#1f4fd8" if k < b.n_slats // 2 else "#7a2fc9", lw=1.0)
ax.plot(b.r * np.cos(th), b.r * np.sin(th), 0 * th, "k--", lw=0.8)
ax.set_box_aspect((1, 1, 0.45))
ax.set_title(f"Reference surface  C(θ) + s·u(θ),  R = {b.r:.0f}, |s| ≤ {b.half_w:.0f} mm\n"
             f"{b.n_slats} slat lines, half twist per turn", fontsize=10)
ax.set_xlabel("x (mm)"); ax.set_ylabel("y (mm)"); ax.set_zlabel("z (mm)")
ax.view_init(elev=38, azim=-60)
ax2 = fig.add_subplot(1, 2, 2)
thd = np.linspace(0, 360, 361)
period = K.repeat_period(c)
for frac, col in zip((0, 0.25, 0.5, 0.75), ("#1f4fd8", "#5b3fd0", "#7a2fc9", "#c9a53f")):
    a = np.degrees(K.alpha_field(np.radians(thd), frac * period, c)) % 180.0
    a[np.abs(np.diff(a, prepend=a[0])) > 90] = np.nan
    ax2.plot(thd, a, color=col, label=f"{frac * period / (2 * np.pi):.2f} crank turns "
                                      f"(rotor {abs(math.degrees(K.rotor_angle(frac * period, c))):.0f}°)")
ax2.set_xlabel("position on the loop θ (deg)"); ax2.set_ylabel("band orientation α mod 180 (deg)")
ax2.set_title("Orientation field at fixed places: α = (θ − ψ)/2 + α₀\nthe pattern shifts with the rotor angle ψ", fontsize=10)
ax2.legend(fontsize=8); ax2.grid(alpha=0.3); ax2.set_xlim(0, 360); ax2.set_ylim(0, 180)
fig.tight_layout(); fig.savefig(OUT / "fig_reference_surface.png", dpi=120); plt.close(fig)

# ---- 2. dimensioned cross-section through the drive (radial plane) ----------
fig, ax = plt.subplots(figsize=(11, 7.2))
# band section at the 3 o'clock joint plane (theta = 0, segment 1 bed face)
a0 = F.alpha(B.first_slat_angle(0, c), 0.0, c)
u = np.array([math.cos(a0), math.sin(a0)]); n = np.array([-math.sin(a0), math.cos(a0)])
c0 = np.array([b.r, 0.0])
rect = [c0 + s * u + t * n for s, t in ((-b.half_w, -b.t / 2), (b.half_w, -b.t / 2),
                                         (b.half_w, b.t / 2), (-b.half_w, b.t / 2))]
ax.add_patch(Polygon(rect, fc="#3b62e0", ec="k", lw=0.8, alpha=0.85, label="band slat (segment 01, bed face)"))
ax.add_patch(Polygon(B.web_polygon(0, c), fc="#3b62e0", ec="k", lw=0.8, alpha=0.55, label="web"))
ax.add_patch(Polygon(B.tenon_polygon(c), fc="#3b62e0", ec="k", lw=0.8, alpha=0.55, label="tusk tenon"))
r0, r1, z0, z1 = B.key_hole(c)
ax.add_patch(Polygon([(r0, z0), (r1, z0), (r1, z1), (r0, z1)], fc="#c9a53f", ec="k", lw=0.8, label="tusk key window"))
ax.add_patch(Polygon(T.ring_profile(c), fc="#555b63", ec="k", lw=0.8, label="track ring (body)"))
ax.add_patch(Polygon(T.lip_profile(c), fc="#7d848c", ec="k", lw=0.8, label="ring lip (on the ring pitch cone)"))
gr, gp = G.ring_geom(c), G.pinion_geom(c)
def pol(a, t): return (a * math.sin(t), c.apex_z + a * math.cos(t))
ra_in, ra_out = c.gear.ring_a_in, c.gear.ring_a_out          # trimmed short of the pinion's ends
ax.add_patch(Polygon([pol(ra_in, gr.gamma_f), pol(ra_out, gr.gamma_f),
                      pol(ra_out, gr.gamma_a), pol(ra_in, gr.gamma_a)],
                     fc="#9aa0a8", ec="k", lw=0.8, label="ring gear teeth (80)"))
# pinion: axis is the horizontal line z = apex_z in this view (radius along +r)
st = D.stations(c)
def ppol(a, t): return (a * math.cos(t), c.apex_z + a * math.sin(t))
ax.add_patch(Polygon([ppol(gp.a_inner, gp.gamma_f), ppol(gp.a_outer, gp.gamma_f),
                      ppol(gp.a_outer, gp.gamma_a), ppol(gp.a_inner, gp.gamma_a)],
                     fc="#c8ccd2", ec="k", lw=0.8, label="pinion teeth (16), upper half"))
br = c.bearer
ax.plot(*zip(ppol(br.pinion_a0, gp.gamma), ppol(br.pinion_a1, gp.gamma)), color="#2f8f5b", lw=3.0,
        solid_capstyle="butt", label="pinion bearer cone (on its pitch cone)")
ax.annotate("bearer: the ring's lip rests on the pinion\n(pitch cones roll; mesh depth set by the gears)",
            ppol(0.5 * (br.pinion_a0 + br.pinion_a1), gp.gamma), (st["pin0"] - 6, c.apex_z - 14),
            fontsize=8, arrowprops=dict(arrowstyle="->", lw=0.6))
ax.add_patch(Polygon([(st["pin0"], c.apex_z - 3.46), (st["arm0"], c.apex_z - 3.46),
                      (st["arm0"], c.apex_z + 3.46), (st["pin0"], c.apex_z + 3.46)],
                     fc="#e3e5e8", ec="k", lw=0.6, label="hex crank shaft"))
ax.plot([0, st["arm0"] + 6], [c.apex_z, c.apex_z], "k-.", lw=0.7)
ax.plot([0, 0], [c.apex_z - 16, 40], "k-.", lw=0.7)
ax.plot(*zip((0, c.apex_z), pol(gr.a_outer * 1.02, gr.gamma)), "r:", lw=0.9, label="pitch cone generator")
ax.plot(0, c.apex_z, "ro", ms=4)
ax.annotate("common apex\n(crank axis ∩ rotor axis)", (0, c.apex_z), (6, c.apex_z - 11), fontsize=8,
            arrowprops=dict(arrowstyle="->", lw=0.6))
tw = c.track
ax.annotate(f"V rim r = {tw.r_out + tw.rim_h:.1f}", (tw.r_out + tw.rim_h, c.rim_z), (tw.r_out + 10, c.rim_z + 9),
            fontsize=8, arrowprops=dict(arrowstyle="->", lw=0.6))
ax.annotate(f"ring pitch r = {c.gear.r_ring:.0f} (m = {c.gear.m_outer})", pol(gr.a_outer, gr.gamma),
            (tw.r_out + 8, c.apex_z + 6), fontsize=8, arrowprops=dict(arrowstyle="->", lw=0.6))
ax.annotate(f"band centreline R = {b.r:.0f}", (b.r, 0), (b.r + 10, 12), fontsize=8,
            arrowprops=dict(arrowstyle="->", lw=0.6))
ax.annotate(f"front face z = {c.ring_front_z:.1f}\nland z = {c.ring_land_z:.1f}\napex z = {c.apex_z:.1f}",
            (tw.r_in, c.ring_front_z), (8, -30), fontsize=8, arrowprops=dict(arrowstyle="->", lw=0.6))
ax.set_aspect("equal"); ax.set_xlim(-6, st["arm0"] + 10); ax.set_ylim(c.apex_z - 18, 42)
ax.set_xlabel("radius from the rotor axis r (mm)"); ax.set_ylabel("rotor axis coordinate z (mm)")
ax.set_title("Section through the drive in the radial plane of the crank axis (rotor frame)\n"
             f"bevel {c.gear.z_pinion}:{c.gear.z_ring}, pitch cones {math.degrees(gp.gamma):.2f}° + {math.degrees(gr.gamma):.2f}° = 90°", fontsize=10)
ax.legend(fontsize=7.5, loc="upper left", ncol=2); ax.grid(alpha=0.25)
fig.tight_layout(); fig.savefig(OUT / "fig_drive_section.png", dpi=120); plt.close(fig)

# ---- 3. candidate comparison ---------------------------------------------------
import json
study = json.loads((OUT.parent / "study" / "vane_ring_prototype.json").read_text())["candidates"]
fig, ax = plt.subplots(figsize=(9, 3.6))
names = ["A  annular spur +\npinions + miters (m 1.5)", "A  (m 1.0)", "C  bevel ring of\npivoting vanes", "E  knot band rotor\n(selected)"]
cov = [study["A_m15"]["coverage"], study["A_m10"]["coverage"], study["C"]["coverage"],
       1.0 - b.groove_w * 0 - b.joint_gap * b.n_seg / (2 * math.pi * b.r)]
bars = ax.bar(names, [100 * v for v in cov], color=["#b9bdc4", "#b9bdc4", "#8d95a0", "#5b3fd0"])
for r_, v in zip(bars, cov):
    ax.text(r_.get_x() + r_.get_width() / 2, 100 * v + 1.5, f"{100 * v:.0f}%", ha="center", fontsize=9)
ax.set_ylabel("band coverage along the centreline (%)"); ax.set_ylim(0, 112)
ax.set_title("How much of the loop each architecture can cover with band (same ring size)", fontsize=10)
fig.tight_layout(); fig.savefig(OUT / "fig_architecture_coverage.png", dpi=120); plt.close(fig)
# ---- 4. crank tower: sections of the real solids at the journal and the pinion --
import trimesh
from matplotlib.collections import LineCollection
from ouroboros import assembly as A, stand as S

tb = S.tower_box(c)
parts = {p_.pid: p_ for p_ in A.build(0.0, c)}


def cut(pid, x):
    """Outline of a part instance in the plane x = const (world y, z)."""
    p_ = parts[pid]
    v, f = A.part_shape(p_.part, c).moved(F.to_location(p_.pose)).tessellate(0.03, 0.12)
    m = trimesh.Trimesh(np.array([q.toTuple() for q in v]), np.array(f), process=False)
    seg = trimesh.intersections.mesh_plane(m, plane_normal=[1, 0, 0], plane_origin=[x, 0, 0])
    return seg[:, :, 1:] if len(seg) else np.zeros((0, 2, 2))


style = {"STD-01": ("#22252a", 1.6, "stand (tower, ramp, upper jaw)"),
         "CAP-01": ("#c9742f", 1.6, "crank hood"),
         "HKY-01": ("#c9a53f", 1.2, "hood key"),
         "SLV-01": ("#6f7782", 1.2, "journal sleeve"),
         "CRK-01": ("#9aa0a8", 1.0, "hex crank shaft"),
         "PNN-01": ("#6f7782", 1.0, "pinion"),
         "RNG-01": ("#3b62e0", 1.0, "track ring (teeth, rim)")}
fig, axes = plt.subplots(1, 2, figsize=(12.5, 6.4))
kx = S.key_geom(c)["x"]
panels = [(kx, "journal wall, through the hood key  (x = %.0f mm)" % kx,
           ("STD-01", "CAP-01", "HKY-01", "SLV-01", "CRK-01")),
          (0.5 * (tb["xc"] + tb["xt"]), "pinion tray  (x = %.0f mm)"
           % (0.5 * (tb["xc"] + tb["xt"])), ("STD-01", "CAP-01", "PNN-01", "RNG-01"))]
d = S.load_dir(c)
for ax, (x, title, pids) in zip(axes, panels):
    for pid in pids:
        col, lw, lab = style[pid]
        ax.add_collection(LineCollection(cut(pid, x), colors=col, linewidths=lw, label=lab))
    a0 = np.array([tb["yc"], tb["zc"]])
    ax.plot(*a0, "k+", ms=9)
    e = a0 + 15.0 * d[1:] + np.array([0, 0])
    ax.annotate("", xy=a0 + 3.0 * d[1:], xytext=a0 + 3.0 * d[1:] + 22.0 * d[1:],
                arrowprops=dict(arrowstyle="->", color="#0a7d3b", lw=1.6))
    ax.text(*(a0 + 27.0 * d[1:] + np.array([1.5, -1.0])), "crank: up the ramp,\nalong the rotor axis",
            color="#0a7d3b", fontsize=8, va="top")
    ax.annotate("", xy=(tb["y1"] + 2.0, tb["zc"] + 12.0), xytext=(tb["y1"] + 26.0, tb["zc"] + 12.0),
                arrowprops=dict(arrowstyle="->", color="#c9742f", lw=1.6))
    ax.text(tb["y1"] + 27.0, tb["zc"] + 12.0, "hood: level,\nfrom behind", color="#c9742f",
            fontsize=8, va="center")
    ax.set_aspect("equal"); ax.set_xlim(tb["y0"] - 16, tb["y1"] + 46); ax.set_ylim(-2, tb["z_top"] + 16)
    ax.axhline(0, color="k", lw=0.6); ax.grid(alpha=0.25)
    ax.set_xlabel("y (mm)  →  rear"); ax.set_ylabel("height above the desk z (mm)")
    ax.set_title(title, fontsize=10); ax.legend(fontsize=7.5, loc="upper left")
kg_ = S.key_geom(c)
y_key = kg_["y_r"] - 0.5 * c.crank.key_t          # the key's mid-thickness (its back is at y_r)
axes[0].annotate("", xy=(y_key, tb["z_top"] + 1.5), xytext=(y_key, tb["z_top"] + 13.0),
                 arrowprops=dict(arrowstyle="->", color="#8a6d1a", lw=1.6))
axes[0].text(kg_["y_r"] + 1.5, tb["z_top"] + 2.0, "hood key: from above", color="#8a6d1a", fontsize=8)
fig.suptitle("Crank tower, seen from the crank side: sections of the CAD solids. "
             "The V-mouth opens to the rear; the hood fills it from behind and the wedge key drives it home.", fontsize=10)
fig.tight_layout(); fig.savefig(OUT / "fig_tower_section.png", dpi=120); plt.close(fig)
print("figures written to", OUT)
