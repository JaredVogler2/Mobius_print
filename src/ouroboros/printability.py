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
The reach alone cannot see a steep CONTINUOUS overhang (a slope of 79 deg
adds only ~0.8 mm per layer), so a second screen looks at the surface
itself: ``overhangs`` collects the down-facing facets steeper than
``OVERHANG_MAX_DEG`` from vertical, groups them into connected regions and
calls a region a *cantilever* when it rises over more than two layers (a
sagging, drooping edge), as opposed to the crown of a small horizontal
hole or a flat bridge roof (left to the reach test).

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
OVERHANG_MAX_DEG = 60.0 # steepest cantilevered slope accepted, from vertical
ANGLE_TOL_DEG = 0.5     # a facet modelled at exactly the limit (a hex flat at 60 deg) is not steeper
ROOF_DEG = 85.0         # flatter down-facing facets are roofs / bridges (reach test)
CANTILEVER_MAX_MM2 = 3.0  # largest cantilever region accepted (small step undersides only)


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


def overhangs(mesh: trimesh.Trimesh, layer: float = 0.2, top: int = 6) -> dict:
    """Steep down-facing surface of a mesh standing on z = 0."""
    nz = mesh.face_normals[:, 2]
    cz = mesh.triangles_center[:, 2]
    area = mesh.area_faces
    ov = 90.0 - np.degrees(np.arccos(np.clip(-nz, -1.0, 1.0)))     # 0 = wall, 90 = ceiling
    steep = (nz < 0) & (cz > layer) & (ov > OVERHANG_MAX_DEG + ANGLE_TOL_DEG)
    slope = steep & (ov <= ROOF_DEG)
    bins = {f"{a}-{b}": float(area[(nz < 0) & (cz > layer) & (ov > a) & (ov <= b)].sum())
            for a, b in ((45, 55), (55, 60), (60, 75), (75, 85), (85, 90))}
    regions = []
    idx = np.nonzero(slope)[0]
    if len(idx):
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        adj = mesh.face_adjacency
        keep = slope[adj[:, 0]] & slope[adj[:, 1]]
        a_, b_ = adj[keep, 0], adj[keep, 1]
        nf = len(mesh.faces)
        graph = coo_matrix((np.ones(len(a_)), (a_, b_)), shape=(nf, nf))
        _, label = connected_components(graph, directed=False)
        tri_z = mesh.triangles[:, :, 2]
        for lab in np.unique(label[idx]):
            f = idx[label[idx] == lab]
            zr = float(tri_z[f].max() - tri_z[f].min())
            a_ = float(area[f].sum())
            c = (mesh.triangles_center[f] * area[f, None]).sum(0) / max(a_, 1e-12)
            regions.append(dict(area_mm2=a_, rise_mm=zr, max_deg=float(ov[f].max()),
                                cantilever=zr > 2.0 * layer,
                                x=float(c[0]), y=float(c[1]), z=float(c[2])))
    cant = [r for r in regions if r["cantilever"]]
    cant.sort(key=lambda r: -r["area_mm2"])
    return dict(area_by_deg_mm2=bins, steep_area_mm2=float(area[steep].sum()),
                cantilever_area_mm2=float(sum(r["area_mm2"] for r in cant)),
                largest_cantilever_mm2=(cant[0]["area_mm2"] if cant else 0.0),
                cantilevers=cant[:top], n_cantilevers=len(cant),
                ok=(not cant) or cant[0]["area_mm2"] <= CANTILEVER_MAX_MM2)


THIN_MM = 0.60            # thinner than ~1.5 extrusion widths (0.4 nozzle) is a sliver
THIN_AREA_MAX_MM2 = 1.0   # thin surface allowed per part (edge tips, chamfer ends)
BED_FEATHER = 0.3         # thin features this close to the bed are first-layer feather edges


def thin_walls(m: trimesh.Trimesh, limit: float = THIN_MM, spacing: float = 0.35) -> dict:
    """Wall thickness on the exported mesh: from points spread over every
    face (about one per ``spacing``^2) a ray goes into the part along the
    inward normal to the opposite surface (VTK OBB tree).  Surface where
    the wall is thinner than ``limit`` is a sliver the nozzle cannot lay
    down (the overhang screen above cannot see it)."""
    import vtk
    from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
    V = np.asarray(m.vertices, dtype=float)
    Fc = np.asarray(m.faces, dtype=np.int64)
    pts = vtk.vtkPoints()
    pts.SetData(numpy_to_vtk(V, deep=True))
    cells = vtk.vtkCellArray()
    cells.SetData(numpy_to_vtkIdTypeArray(np.arange(0, 3 * len(Fc) + 1, 3, dtype=np.int64), deep=True),
                  numpy_to_vtkIdTypeArray(Fc.ravel().copy(), deep=True))
    poly = vtk.vtkPolyData()
    poly.SetPoints(pts)
    poly.SetPolys(cells)
    tree = vtk.vtkOBBTree()
    tree.SetDataSet(poly)
    tree.BuildLocator()
    area = m.area_faces
    n_per = np.maximum(1, np.round(area / spacing ** 2)).astype(int)
    n_per = np.minimum(n_per, 400)
    rng = np.random.default_rng(0)
    face_id = np.repeat(np.arange(len(Fc)), n_per)
    r1, r2 = rng.random(len(face_id)), rng.random(len(face_id))
    s1 = np.sqrt(r1)
    a, b, c = V[Fc[face_id, 0]], V[Fc[face_id, 1]], V[Fc[face_id, 2]]
    P = (1 - s1)[:, None] * a + (s1 * (1 - r2))[:, None] * b + (s1 * r2)[:, None] * c
    N = m.face_normals[face_id]
    w = (area / n_per)[face_id]
    hit_pts, ids = vtk.vtkPoints(), vtk.vtkIdList()
    thick = np.full(len(P), np.inf)
    reach = 3.0 * limit
    fn = m.face_normals
    for i in range(len(P)):
        if tree.IntersectWithLine(P[i], P[i] - reach * N[i], hit_pts, ids):
            for j in range(hit_pts.GetNumberOfPoints()):
                d = float(np.linalg.norm(np.array(hit_pts.GetPoint(j)) - P[i]))
                # a wall: the far face looks the other way (> 120 deg); skips the
                # start face and grazing hits on the next face round an edge
                if d > 0.005 and float(fn[ids.GetId(j)] @ N[i]) < -0.5:
                    thick[i] = min(thick[i], d)
    thin = (thick < limit) & (P[:, 2] > BED_FEATHER)   # feather edges on the bed print as the first layer
    worst = []
    for i in np.argsort(np.where(thin, thick, np.inf))[:5]:
        if thin[i]:
            worst.append(dict(thickness_mm=float(thick[i]), at=[round(float(x), 2) for x in P[i]]))
    tt = thick[P[:, 2] > BED_FEATHER]
    return dict(limit_mm=limit, min_mm=float(tt.min()) if len(tt) and np.isfinite(tt.min()) else float(reach),
                thin_area_mm2=float(w[thin].sum()), samples=int(len(P)), worst=worst,
                ok=bool(w[thin].sum() <= THIN_AREA_MAX_MM2))


def analyse_stl(path: Path, thin: bool = True, **kw) -> dict:
    m = trimesh.load(str(path), force="mesh")
    r = analyse(m, **kw)
    r["overhangs"] = overhangs(m, layer=kw.get("layer", 0.2))
    if thin:
        r["thin"] = thin_walls(m)
    return r
