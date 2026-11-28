"""Offscreen rendering of the real CAD assembly with VTK.

Every frame is produced from ``assembly.build(phi)``: CadQuery solids are
tessellated once per unique part and placed with the same 4x4 transforms
used for export and collision analysis.  No hand-animated geometry.
Run under ``xvfb-run`` on headless machines (see scripts/).
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import vtk
from vtk.util import numpy_support as vnp

from . import assembly as A
from .config import CFG, Config

_MESH_CACHE: dict = {}


def raw_polydata(name: str, cfg: Config = CFG, tol: float = 0.04,
                 ang: float = 0.18) -> vtk.vtkPolyData:
    """Tessellated CAD solid of one part, in its design frame."""
    key = ("raw", name, id(cfg), tol)
    if key in _MESH_CACHE:
        return _MESH_CACHE[key]
    verts, tris = A.part_shape(name, cfg).tessellate(tol, ang)
    pts = vtk.vtkPoints()
    pts.SetData(vnp.numpy_to_vtk(np.array([v.toTuple() for v in verts], dtype=float), deep=True))
    cells = vtk.vtkCellArray()
    arr = np.hstack([np.full((len(tris), 1), 3, dtype=np.int64),
                     np.asarray(tris, dtype=np.int64)]).ravel()
    cells.SetCells(len(tris), vnp.numpy_to_vtkIdTypeArray(arr, deep=True))
    pd = vtk.vtkPolyData()
    pd.SetPoints(pts)
    pd.SetPolys(cells)
    _MESH_CACHE[key] = pd
    return pd


def part_polydata(name: str, cfg: Config = CFG, tol: float = 0.04,
                  ang: float = 0.18) -> vtk.vtkPolyData:
    key = (name, id(cfg), tol)
    if key in _MESH_CACHE:
        return _MESH_CACHE[key]
    pd = raw_polydata(name, cfg, tol, ang)
    nrm = vtk.vtkPolyDataNormals()
    nrm.SetInputData(pd)
    nrm.SetFeatureAngle(32.0)
    nrm.SplittingOn()
    nrm.ConsistencyOff()
    nrm.Update()
    _MESH_CACHE[key] = nrm.GetOutput()
    return _MESH_CACHE[key]


def _matrix(m: np.ndarray) -> vtk.vtkMatrix4x4:
    out = vtk.vtkMatrix4x4()
    for i in range(4):
        for j in range(4):
            out.SetElement(i, j, float(m[i, j]))
    return out


CAMERAS = {
    # name: (eye, target, view-up, view angle deg)
    "hero":    ((250, -470, 330), (6, 8, 78), (0, 0, 1), 24),
    "front":   ((0, -600, 250), (6, 8, 80), (0, 0, 1), 23),
    "three_q": ((380, -430, 290), (6, 8, 78), (0, 0, 1), 24),
    "rear":    ((-300, 470, 260), (6, 8, 72), (0, 0, 1), 24),
    "side":    ((640, 30, 170), (6, 8, 78), (0, 0, 1), 22),
    "mech":    ((210, 250, 150), (45, 30, 55), (0, 0, 1), 26),
    "top":     ((0, -80, 680), (6, 8, 60), (0, 1, 0), 24),
}


class Scene:
    def __init__(self, size=(1280, 960), cfg: Config = CFG, ground: bool = True,
                 background=((0.93, 0.94, 0.96), (0.70, 0.73, 0.78))):
        self.cfg = cfg
        self.ren = vtk.vtkRenderer()
        self.ren.SetBackground(*background[1])
        self.ren.SetBackground2(*background[0])
        self.ren.GradientBackgroundOn()
        self.win = vtk.vtkRenderWindow()
        self.win.SetOffScreenRendering(1)
        self.win.SetMultiSamples(0)
        self.win.AddRenderer(self.ren)
        self.win.SetSize(*size)
        self.ren.UseFXAAOn()
        try:                                       # ambient occlusion (VTK>=9.1)
            self.ren.UseSSAOOn()
            self.ren.SetSSAORadius(18.0)
            self.ren.SetSSAOBias(0.6)
            self.ren.SetSSAOKernelSize(128)
            self.ren.SSAOBlurOn()
        except AttributeError:
            pass
        self.ren.RemoveAllLights()
        for pos, inten, col in (((250, -500, 520), 0.95, (1.0, 0.98, 0.95)),
                                ((-420, -260, 260), 0.45, (0.92, 0.95, 1.0)),
                                ((60, 480, 380), 0.40, (1.0, 1.0, 1.0)),
                                ((0, -200, -150), 0.12, (1.0, 1.0, 1.0))):
            lt = vtk.vtkLight()
            lt.SetLightTypeToSceneLight()
            lt.SetPosition(*pos)
            lt.SetFocalPoint(0, 0, 80)
            lt.SetIntensity(inten)
            lt.SetColor(*col)
            self.ren.AddLight(lt)
        self.actors: dict[str, vtk.vtkActor] = {}
        if ground:
            pl = vtk.vtkPlaneSource()
            pl.SetOrigin(-900, -900, -0.05)
            pl.SetPoint1(900, -900, -0.05)
            pl.SetPoint2(-900, 900, -0.05)
            mp = vtk.vtkPolyDataMapper()
            mp.SetInputConnection(pl.GetOutputPort())
            ga = vtk.vtkActor()
            ga.SetMapper(mp)
            ga.GetProperty().SetColor(0.80, 0.81, 0.83)
            ga.GetProperty().SetAmbient(0.35)
            ga.GetProperty().SetDiffuse(0.65)
            self.ren.AddActor(ga)

    def set_parts(self, parts: list, hide: tuple = (), opacity: dict | None = None):
        """Create/update one actor per part instance."""
        seen = set()
        for p in parts:
            if p.pid in hide or p.part in hide or p.group in hide:
                continue
            seen.add(p.pid)
            act = self.actors.get(p.pid)
            if act is None:
                mp = vtk.vtkPolyDataMapper()
                mp.SetInputData(part_polydata(p.part, self.cfg))
                act = vtk.vtkActor()
                act.SetMapper(mp)
                pr = act.GetProperty()
                pr.SetColor(*getattr(self.cfg.colors, p.color))
                pr.SetInterpolationToPhong()
                pr.SetAmbient(0.22)
                pr.SetDiffuse(0.78)
                pr.SetSpecular(0.22)
                pr.SetSpecularPower(22.0)
                self.ren.AddActor(act)
                self.actors[p.pid] = act
            act.SetUserMatrix(_matrix(p.pose))
            if opacity:
                o = opacity.get(p.pid, opacity.get(p.part, opacity.get(p.group, 1.0)))
                act.GetProperty().SetOpacity(o)
        for pid in list(self.actors):
            if pid not in seen:
                self.ren.RemoveActor(self.actors.pop(pid))

    def camera(self, name_or_spec="front"):
        eye, tgt, up, ang = CAMERAS[name_or_spec] if isinstance(name_or_spec, str) else name_or_spec
        cam = self.ren.GetActiveCamera()
        cam.SetPosition(*eye)
        cam.SetFocalPoint(*tgt)
        cam.SetViewUp(*up)
        cam.SetViewAngle(ang)
        self.ren.ResetCameraClippingRange()

    def clip(self, origin, normal):
        """Open section view: clip every part actor with a plane (no caps)."""
        plane = vtk.vtkPlane()
        plane.SetOrigin(*origin)
        plane.SetNormal(*normal)
        for act in self.actors.values():
            act.GetMapper().RemoveAllClippingPlanes()
            act.GetMapper().AddClippingPlane(plane)

    def set_section(self, parts: list, origin, normal, hide: tuple = ()):
        """Capped section: every part is cut by the plane and the cut is
        closed with a lighter face, so solid material reads as solid.
        Keeps the side the normal points to."""
        for act in self.actors.values():
            self.ren.RemoveActor(act)
        self.actors = {}
        plane = vtk.vtkPlane()
        plane.SetOrigin(*origin)
        plane.SetNormal(*normal)
        planes = vtk.vtkPlaneCollection()
        planes.AddItem(plane)
        for p in parts:
            if p.pid in hide or p.part in hide or p.group in hide:
                continue
            tf = vtk.vtkTransform()
            tf.SetMatrix(_matrix(p.pose))
            tr = vtk.vtkTransformPolyDataFilter()
            tr.SetTransform(tf)
            tr.SetInputData(raw_polydata(p.part, self.cfg))
            cl = vtk.vtkCleanPolyData()                 # weld the per-face vertices
            cl.SetInputConnection(tr.GetOutputPort())
            cl.ToleranceIsAbsoluteOn()
            cl.SetAbsoluteTolerance(1e-4)
            cut = vtk.vtkClipClosedSurface()
            cut.SetInputConnection(cl.GetOutputPort())
            cut.SetClippingPlanes(planes)
            cut.SetScalarModeToColors()
            rgb = np.array(getattr(self.cfg.colors, p.color), dtype=float)
            cut.SetBaseColor(*rgb)
            cut.SetClipColor(*(0.45 * rgb + 0.55))      # cut faces: same hue, lighter
            nrm = vtk.vtkPolyDataNormals()
            nrm.SetInputConnection(cut.GetOutputPort())
            nrm.SetFeatureAngle(32.0)
            nrm.SplittingOn()
            nrm.ConsistencyOff()
            nrm.Update()
            if nrm.GetOutput().GetNumberOfCells() == 0:
                continue
            mp = vtk.vtkPolyDataMapper()
            mp.SetInputData(nrm.GetOutput())
            mp.SetScalarModeToUseCellData()
            mp.ScalarVisibilityOn()
            act = vtk.vtkActor()
            act.SetMapper(mp)
            pr = act.GetProperty()
            pr.SetInterpolationToPhong()
            pr.SetAmbient(0.30)
            pr.SetDiffuse(0.72)
            pr.SetSpecular(0.10)
            pr.SetSpecularPower(18.0)
            self.ren.AddActor(act)
            self.actors[p.pid] = act

    def image(self) -> np.ndarray:
        self.win.Render()
        w2i = vtk.vtkWindowToImageFilter()
        w2i.SetInput(self.win)
        w2i.ReadFrontBufferOff()
        w2i.Update()
        img = w2i.GetOutput()
        w, h, _ = img.GetDimensions()
        arr = vnp.vtk_to_numpy(img.GetPointData().GetScalars()).reshape(h, w, -1)
        return arr[::-1, :, :3].copy()

    def save(self, path) -> Path:
        from PIL import Image
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(self.image()).save(path)
        return path


def render_view(path, phi: float = 0.0, view="three_q", size=(1280, 960),
                cfg: Config = CFG, explode: float = 0.0, hide: tuple = (),
                opacity: dict | None = None, section=None) -> Path:
    sc = Scene(size=size, cfg=cfg)
    sc.set_parts(A.build(phi, cfg, explode=explode), hide=hide, opacity=opacity)
    sc.camera(view)
    if section:
        sc.clip(*section)
    return sc.save(path)


def section_plane(cfg: Config = CFG):
    """Plane through the crank axis and the rotor axis (both pass through
    the common cone apex): the classic bevel-pair section.  Returns
    (point on the crank axis at the mesh, in-plane rotor 'up' direction,
    rotor axis direction)."""
    from . import frames as F
    RW = F.rotor_to_world(cfg)
    ax = np.array(F.crank_axis_world(cfg), dtype=float)
    return ax + np.array([cfg.gear.r_ring, 0.0, 0.0]), RW[:3, 1], RW[:3, 2]


def render_section(path, phi: float = 0.0, size=(1280, 960), cfg: Config = CFG,
                   dist: float = 300.0, angle: float = 24.0) -> Path:
    """Capped section through the crank and rotor axes, seen square-on from
    above and behind: the material behind/above the plane is removed."""
    mesh_pt, up_rt, n_rt = section_plane(cfg)
    sc = Scene(size=size, cfg=cfg)
    hl = vtk.vtkLight()                              # the cut faces look at the camera
    hl.SetLightTypeToHeadlight()
    hl.SetIntensity(0.35)
    sc.ren.AddLight(hl)
    sc.set_section(A.build(phi, cfg), origin=mesh_pt, normal=-up_rt)
    tgt = mesh_pt + np.array([-14.0, 0.0, 0.0]) + 8.0 * n_rt
    sc.camera((tuple(tgt + dist * up_rt), tuple(tgt), tuple(n_rt), angle))
    return sc.save(path)
