"""Support-free printability, measured on the exported STLs.

No slicer is available in the build environment, so this module does the
one check a slicer preview is most needed for: *does every layer rest on
the layer below?*

Method (per part, in its print orientation):
  1. cut the mesh at the middle of every layer (``layer`` mm apart);
  2. rasterise each cut to a mask (even-odd scanline fill, ``pixel`` mm);
  3. a pixel of layer k is *unsupported* when layer k-1 has no material
     within ``allow`` mm of it (45 deg overhang at this layer height plus a
     small tolerance);
  4. for every unsupported pixel take its horizontal distance to the
     nearest material of layer k-1: the *reach*.  A bridge of span L has
     reach L/2 at mid span; a cantilevered ledge of depth D has reach D.

The reach is what decides whether an FDM printer can lay the strand: short
reaches are covered by the neighbouring perimeters, long ones need support.
This is a geometric screen, not a slicer: it knows nothing about cooling,
speeds or bridging direction.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import trimesh
from scipy import ndimage

# Decision thresholds (mm of reach)
REACH_OK = 1.0          # covered by ordinary perimeters
REACH_LIMIT = 3.0       # short bridge (<= 6 mm span) / short ledge: printable, may sag
MIN_AREA = 0.5          # mm^2: ignore specks smaller than this per layer


def _fill(segs: np.ndarray, x0: float, y0: float, nx: int, ny: int, px: float) -> np.ndarray:
    """Even-odd scanline fill of closed contours given as unordered line
    segments (n, 2, 2).  Row j samples y = y0 + (j + 0.5) px."""
    mask = np.zeros((ny, nx), dtype=bool)
    if len(segs) == 0:
        return mask
    a, b = segs[:, 0, :], segs[:, 1, :]
    ya, yb = (a[:, 1] - y0) / px - 0.5, (b[:, 1] - y0) / px - 0.5
    lo, hi = np.minimum(ya, yb), np.maximum(ya, yb)
    j0 = np.maximum(np.ceil(lo).astype(np.int64), 0)
    j1 = np.minimum(np.floor(hi - 1e-12).astype(np.int64), ny - 1)     # half-open: [lo, hi)
    cnt = np.maximum(j1 - j0 + 1, 0)
    keep = cnt > 0
    if not keep.any():
        return mask
    idx = np.repeat(np.nonzero(keep)[0], cnt[keep])
    start = np.repeat(j0[keep], cnt[keep])
    offs = np.arange(len(idx)) - np.repeat(np.cumsum(cnt[keep]) - cnt[keep], cnt[keep])
    rows = start + offs
    t = (rows - ya[idx]) / (yb[idx] - ya[idx])
    xs = (a[idx, 0] + t * (b[idx, 0] - a[idx, 0]) - x0) / px
    cols = np.clip(np.ceil(xs - 0.5).astype(np.int64), 0, nx)          # first pixel centre right of x
    toggles = np.zeros((ny, nx + 1), dtype=np.int32)
    np.add.at(toggles, (rows, cols), 1)
    return (np.cumsum(toggles, axis=1)[:, :nx] & 1).astype(bool)


def analyse(mesh: trimesh.Trimesh, layer: float = 0.2, pixel: float = 0.1,
            allow: float | None = None, top: int = 6) -> dict:
    """Layer-on-layer support analysis of a mesh standing on z = 0."""
    allow = (layer + 0.08) if allow is None else allow     # 45 deg + tolerance
    lo, hi = mesh.bounds
    pad = 1.0
    x0, y0 = lo[0] - pad, lo[1] - pad
    nx = int(math.ceil((hi[0] - lo[0] + 2 * pad) / pixel))
    ny = int(math.ceil((hi[1] - lo[1] + 2 * pad) / pixel))
    zs = np.arange(0.5 * layer, hi[2], layer) + 1e-4
    r_allow = max(1, int(round(allow / pixel)))
    yy, xx = np.ogrid[-r_allow:r_allow + 1, -r_allow:r_allow + 1]
    disk = (xx * xx + yy * yy) <= r_allow * r_allow + 1
    prev = None
    regions = []
    max_reach, area_over_ok, area_over_limit = 0.0, 0.0, 0.0
    lines, _, _ = trimesh.intersections.mesh_multiplane(
        mesh, plane_origin=[0, 0, 0], plane_normal=[0, 0, 1], heights=zs)
    for z, segs in zip(zs, lines):
        cur = _fill(np.asarray(segs)[:, :, :2] if len(segs) else np.zeros((0, 2, 2)),
                    x0, y0, nx, ny, pixel)
        if prev is not None and cur.any():
            un = cur & ~ndimage.binary_dilation(prev, structure=disk)
            if un.any():
                dist = ndimage.distance_transform_edt(~prev) * pixel
                lab, n = ndimage.label(un)
                if n:
                    idxs = np.arange(1, n + 1)
                    areas = ndimage.sum(un, lab, idxs) * pixel * pixel
                    reach = ndimage.maximum(dist, lab, idxs)
                    for i in np.nonzero(areas >= MIN_AREA)[0]:
                        r_, a_ = float(reach[i]), float(areas[i])
                        if r_ > REACH_OK:
                            area_over_ok += a_
                        if r_ > REACH_LIMIT:
                            area_over_limit += a_
                        if r_ > max_reach:
                            max_reach = r_
                        if r_ > REACH_OK:
                            cy, cx = ndimage.center_of_mass(lab == (i + 1))
                            regions.append(dict(z=float(z), reach_mm=r_, area_mm2=a_,
                                                x=float(x0 + (cx + 0.5) * pixel),
                                                y=float(y0 + (cy + 0.5) * pixel)))
        prev = cur
    regions.sort(key=lambda r: -r["reach_mm"])
    return dict(layers=int(len(zs)), layer_mm=layer, pixel_mm=pixel, allow_mm=allow,
                max_reach_mm=max_reach, area_reach_over_1mm_mm2=area_over_ok,
                area_reach_over_3mm_mm2=area_over_limit, worst=regions[:top],
                n_regions_over_1mm=len(regions))


def analyse_stl(path: Path, **kw) -> dict:
    return analyse(trimesh.load(str(path), force="mesh"), **kw)
