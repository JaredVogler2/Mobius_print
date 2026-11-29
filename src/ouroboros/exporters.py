"""Manufacturing exports: STEP, oriented STL, manifest, BOM, plate layouts."""
from __future__ import annotations

import csv
import re
import hashlib
import json
import math
from pathlib import Path

import cadquery as cq
import numpy as np
import trimesh

from . import assembly as A
from . import frames as F
from . import printplan as PP
from .config import CFG, Config


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def export_stl(shape: cq.Shape, path: Path, cfg: Config = CFG) -> None:
    cq.exporters.export(cq.Workplane("XY").add(shape), str(path),
                        tolerance=cfg.prn.stl_linear_tol,
                        angularTolerance=cfg.prn.stl_angular_tol)


def mesh_report(path: Path, cad_volume: float, cad_bbox) -> dict:
    """Round-trip checks of an exported STL against the CAD solid."""
    m = trimesh.load(str(path), force="mesh")
    ext = (m.bounds[1] - m.bounds[0]).tolist()
    # edges shared by exactly two faces <=> manifold, closed surface
    edges = np.sort(m.edges_sorted, axis=1)
    _, counts = np.unique(edges, axis=0, return_counts=True)
    return dict(
        triangles=int(len(m.faces)), watertight=bool(m.is_watertight),
        winding_consistent=bool(m.is_winding_consistent),
        nonmanifold_edges=int(np.count_nonzero(counts != 2)),
        bodies=int(m.body_count), volume_mm3=float(m.volume),
        volume_rel_err=float(abs(m.volume - cad_volume) / cad_volume),
        bbox_mm=[round(v, 3) for v in ext],
        bbox_abs_err=float(np.max(np.abs(np.array(ext) - np.array(cad_bbox)))),
        z_min=float(m.bounds[0][2]))


_STEP_TOKEN = re.compile(r"'(?:[^']|'')*'|#\d+")
_STEP_ENTITY = re.compile(r"#(\d+)\s*=\s*((?:[^;']|'(?:[^']|'')*')*);", re.S)


def canonicalize_step(path: Path, product: str | None = None) -> None:
    """Make a STEP file byte-for-byte reproducible.  OpenCascade writes the
    colour-style records of an assembly in a memory-dependent order, puts
    the clock in FILE_NAME and names a single part's PRODUCT after a
    session counter ("Open CASCADE STEP translator 7.9 <n>").  The entities
    are renumbered top-down from the roots, taken in the order of a content
    hash of each root and everything it references (a Merkle hash), the
    time stamp is fixed, and the PRODUCT takes the name ``product`` (else
    the counter is dropped).  Same geometry, same bytes, in any export
    order."""
    path = Path(path)
    text = re.sub(r"'Open CASCADE STEP translator ([\d.]+) \d+'",
                  (lambda m: f"'{product}'") if product else (lambda m: f"'Open CASCADE STEP translator {m.group(1)}'"),
                  path.read_text())
    head, data = text.split("DATA;", 1)
    data, tail = data.rsplit("ENDSEC;", 1)
    head = re.sub(r"(FILE_NAME\('(?:[^']|'')*',\s*)'[^']*'", r"\1'2000-01-01T00:00:00'", head, count=1)
    body = {int(m.group(1)): m.group(2).strip() for m in _STEP_ENTITY.finditer(data)}
    for i, b in body.items():          # an occurrence's id is a session counter: use its name
        body[i] = re.sub(r"^NEXT_ASSEMBLY_USAGE_OCCURRENCE\('[^']*','([^']*)'",
                         r"NEXT_ASSEMBLY_USAGE_OCCURRENCE('\1','\1'", b)
    refs = {i: [int(t[1:]) for t in _STEP_TOKEN.findall(b) if t.startswith("#")] for i, b in body.items()}
    key: dict = {}

    def canon(i):
        return _STEP_TOKEN.sub(lambda m: m.group(0) if m.group(0).startswith("'")
                               else "#" + key.get(int(m.group(0)[1:]), m.group(0)), body[i])
    for root in body:                                   # depth first, children before parents
        if root in key:
            continue
        stack, on_path = [(root, iter(refs[root]))], {root}
        while stack:
            i, it = stack[-1]
            for j in it:
                if j in key or j not in body or j in on_path:      # (a cycle stays raw)
                    continue
                stack.append((j, iter(refs[j])))
                on_path.add(j)
                break
            else:
                key[i] = hashlib.sha1(canon(i).encode()).hexdigest()
                stack.pop()
                on_path.discard(i)
    # number top-down: roots (entities nothing refers to) in hash order, then
    # depth first through each entity's arguments in their written order
    referenced = {j for i in body for j in refs[i]}
    roots = sorted((i for i in body if i not in referenced), key=lambda i: (key[i], i))
    order, seen = [], set()
    for root in roots + sorted(body, key=lambda i: (key[i], i)):   # (+ anything a cycle hid)
        if root in seen:
            continue
        stack = [root]
        while stack:
            i = stack.pop()
            if i in seen or i not in body:
                continue
            seen.add(i)
            order.append(i)
            stack.extend(reversed(refs[i]))
    new = {old: k + 1 for k, old in enumerate(order)}
    lines = []
    for old in order:
        b = _STEP_TOKEN.sub(lambda m: m.group(0) if m.group(0).startswith("'")
                            else f"#{new.get(int(m.group(0)[1:]), int(m.group(0)[1:]))}", body[old])
        lines.append(f"#{new[old]} = {b};")
    path.write_text(head + "DATA;\n" + "\n".join(lines) + "\nENDSEC;" + tail)


def export_shape(name: str, shape: cq.Shape, pose: np.ndarray, outdir: Path,
                 cfg: Config = CFG) -> dict:
    """STEP (design frame) + STL (print pose) + round-trip report."""
    outdir = Path(outdir)
    (outdir / "step").mkdir(parents=True, exist_ok=True)
    (outdir / "stl").mkdir(parents=True, exist_ok=True)
    step = outdir / "step" / f"{name}.step"
    cq.exporters.export(cq.Workplane("XY").add(shape), str(step))
    canonicalize_step(step, product=name)
    oriented = shape.moved(F.to_location(pose))
    stl = outdir / "stl" / f"{name}.stl"
    export_stl(oriented, stl, cfg)
    bb = oriented.BoundingBox()
    vol = float(shape.Volume())
    return dict(part=name, valid_solid=bool(shape.isValid()), solids=len(shape.Solids()),
                volume_mm3=round(vol, 2),
                print_bbox_mm=[round(bb.xlen, 3), round(bb.ylen, 3), round(bb.zlen, 3)],
                orientation_matrix=[[round(float(v), 6) for v in row] for row in pose],
                step=str(step.relative_to(outdir)), stl=str(stl.relative_to(outdir)),
                stl_sha256=sha256(stl), step_sha256=sha256(step),
                mesh=mesh_report(stl, vol, [bb.xlen, bb.ylen, bb.zlen]))


def drop_pose(shape: cq.Shape, m: np.ndarray | None = None) -> np.ndarray:
    """Pose that rests the (optionally re-oriented) shape on Z = 0, centred."""
    m = np.eye(4) if m is None else m
    bb = F.exact_bbox(shape.moved(F.to_location(m)))
    return F.trans([-0.5 * (bb.xmin + bb.xmax), -0.5 * (bb.ymin + bb.ymax), -bb.zmin]) @ m


def export_parts(outdir: Path, cfg: Config = CFG, parts=None, counts=None, log=print) -> dict:
    """Export unique parts in their print orientation with full metadata."""
    counts = A.part_counts(cfg) if counts is None else counts
    plan = PP.plan(cfg)
    manifest = {}
    for name in (parts or A.PART_BUILDERS):
        shape = A.part_shape(name, cfg)
        entry = export_shape(name, shape, PP.print_pose(name, shape, cfg), outdir, cfg)
        e = plan[name]
        entry.update(title=e.title, quantity=counts.get(name, 0), spares=PP.SPARES.get(name, 0),
                     color=e.color, material=cfg.prn.material,
                     mass_est_g=round(PP.mass_g(name, entry["volume_mm3"], cfg), 2),
                     layer_mm=e.layer, walls=e.walls, infill_pct=e.infill, support=e.support,
                     brim=e.brim, precision=e.precision, notes=e.notes)
        manifest[name] = entry
        log(f"  exported {name:14s} qty {counts.get(name, 0):2d}  "
            f"watertight={entry['mesh']['watertight']}")
    return manifest


def export_assembly_step(path: Path, phi: float = 0.0, cfg: Config = CFG) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    A.to_cq_assembly(phi, cfg).save(str(path))
    canonicalize_step(path)
    return path


def write_bom(manifest: dict, path: Path, cfg: Config = CFG) -> None:
    rows = [["part_id", "description", "qty", "spares", "colour_group", "material",
             "mass_each_g_est", "mass_total_g_est", "file", "source"]]
    for name, m in manifest.items():
        rows.append([name, m["title"], m["quantity"], m["spares"], m["color"],
                     m["material"], m["mass_est_g"],
                     round(m["mass_est_g"] * m["quantity"], 1), m["stl"], "printed"])
    rows.append(["bumper_pad", "Self-adhesive silicone bumper d12 (OPTIONAL, owner supplied)",
                 4, 0, "-", "silicone", "-", "-", "-", "optional purchase"])
    with open(path, "w", newline="") as fh:
        csv.writer(fh).writerows(rows)


# ---- plate layout -----------------------------------------------------------
def plates(manifest: dict, cfg: Config = CFG, with_spares: bool = True) -> list[dict]:
    """Shelf-pack print footprints into batches grouped by colour and
    precision.  Bed target ``bed_x`` x ``bed_y`` incl. brim margin."""
    prn = cfg.prn
    usable_x, usable_y = prn.bed_x - 2 * prn.brim, prn.bed_y - 2 * prn.brim
    groups: dict = {}
    for name, m in manifest.items():
        qty = m["quantity"] + (m["spares"] if with_spares else 0)
        big = max(m["print_bbox_mm"][:2]) > 110
        key = (m["color"], name if big else ("precision" if m["precision"] else "standard"))
        groups.setdefault(key, []).extend([name] * qty)
    out = []
    for (col, cls), names in sorted(groups.items()):
        names = sorted(names, key=lambda n: -manifest[n]["print_bbox_mm"][1])
        plate_no, items, x, y, row_h = 1, [], 0.0, 0.0, 0.0

        def flush():
            nonlocal items, plate_no
            if items:
                out.append(dict(color=col, cls=cls, index=plate_no, items=items,
                                max_z=max(i["h"] for i in items)))
                plate_no += 1
                items = []

        for n in names:
            w, d, h = manifest[n]["print_bbox_mm"]
            gap = 2 * prn.brim if manifest[n]["brim"] else 5.0
            if x + w > usable_x:
                x, y = 0.0, y + row_h + gap
                row_h = 0.0
            if y + d > usable_y:
                flush()
                x, y, row_h = 0.0, 0.0, 0.0
            items.append(dict(part=n, x=x + prn.brim, y=y + prn.brim, w=w, d=d, h=h))
            x += w + gap
            row_h = max(row_h, d)
        flush()
    for k, p in enumerate(out):
        p["plate"] = f"P{k + 1:02d}"
        p["fits_target_bed"] = all(i["x"] + i["w"] <= prn.bed_x - prn.brim + 1e-6 and
                                   i["y"] + i["d"] <= prn.bed_y - prn.brim + 1e-6 and
                                   i["h"] <= prn.bed_z for i in p["items"])
    return out


def draw_plates(plate_list: list[dict], path: Path, cfg: Config = CFG) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    n = len(plate_list)
    cols = 4
    rows = math.ceil(n / cols)
    fig, axes = plt.subplots(rows, cols, figsize=(4.2 * cols, 4.2 * rows))
    axes = np.atleast_1d(axes).ravel()
    cmap = dict(blue="#2a5ad8", purple="#7a33cc", charcoal="#33363b", gray="#9aa0a8",
                accent="#c9a53f")
    for ax, p in zip(axes, plate_list):
        ax.add_patch(Rectangle((0, 0), cfg.prn.bed_x, cfg.prn.bed_y, fill=False, lw=1.5))
        for it in p["items"]:
            ax.add_patch(Rectangle((it["x"], it["y"]), it["w"], it["d"],
                                   fc=cmap.get(p["color"], "#888"), ec="k", lw=0.6, alpha=0.85))
        ax.set_xlim(-5, cfg.prn.bed_x + 5)
        ax.set_ylim(-5, cfg.prn.bed_y + 5)
        ax.set_aspect("equal")
        ax.set_title(f"{p['plate']}  {p['color']} / {p['cls']}\n{len(p['items'])} parts, "
                     f"max Z {p['max_z']:.0f} mm", fontsize=9)
        ax.tick_params(labelsize=7)
    for ax in axes[n:]:
        ax.axis("off")
    fig.suptitle(f"Print batches on a {cfg.prn.bed_x:.0f} x {cfg.prn.bed_y:.0f} mm bed "
                 f"(footprint boxes incl. {cfg.prn.brim:.0f} mm brim margin)", fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def write_json(obj, path: Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, indent=1, default=float))
