"""Per-part manufacturing data: print orientation, colour group, starting
slicer settings and mass estimates.  Settings are INITIAL SUGGESTIONS for
PLA+ on a 0.4 mm nozzle -- not measured values."""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import frames as F
from .config import CFG, Config

RX180 = F.rot([1, 0, 0], math.pi)
X_UP = F.rot([0, 1, 0], -0.5 * math.pi)       # part +X -> print +Z
Y_UP = F.rot([1, 0, 0], 0.5 * math.pi)        # part +Y -> print +Z
RZ45 = F.rot([0, 0, 1], 0.25 * math.pi)


@dataclass(frozen=True)
class PlanEntry:
    part: str
    title: str
    orient: np.ndarray          # part-local -> print frame (before z-drop)
    color: str                  # physical colour group
    layer: float                # mm
    walls: int
    infill: int                 # percent
    support: str
    brim: bool
    precision: bool             # print slowly, on a "precision" plate
    solidity: float             # effective mass fraction of the solid volume
    notes: str


def plan(cfg: Config = CFG) -> dict[str, PlanEntry]:
    fine, std = cfg.prn.layer_fine, cfg.prn.layer
    E = PlanEntry
    entries = [
        E("vane", "Twisted ribbed vane", X_UP, "blue/purple", std, 3, 20, "none", True, False, 0.85,
          "Stand on one end (twisted lens is the XY contour); 5 blue + 6 purple."),
        E("vane_drive", "Drive vane (station 0)", X_UP, "blue", std, 3, 20, "none", True, False, 0.85,
          "Notched end UP. The bottom-station blade; fits inside the spur ring."),
        E("insert", "Winged gear insert (crown bevel + slat)", RX180, "blue/purple", fine, 4, 60, "none", False, True, 0.95,
          "Teeth UP, slat cuff and vane pocket on the bed (5 mm bridge). Slow outer walls 25-30 mm/s."),
        E("insert_drive", "Drive insert (bevel + spur ring)", RX180, "gray", fine, 4, 60, "none", False, True, 0.95,
          "Teeth UP. Sacrificial spur stage partner of the pinion."),
        E("hoop_front", "Hoop front half", RZ45 @ RX180, "charcoal", std, 4, 40, "none", True, True, 0.80,
          "Visible front face on the bed, split face up; pegs print on top. Lug towards a bed corner."),
        E("hoop_rear", "Hoop rear half", RZ45, "charcoal", std, 4, 40, "none", True, True, 0.80,
          "Rear face on the bed, split face up."),
        E("bowtie_key", "Bow-tie key", np.eye(4), "accent", fine, 4, 100, "none", False, True, 1.0,
          "Outline is the XY contour. Print 2 spares."),
        E("pedestal", "Pedestal", np.eye(4), "charcoal", std, 4, 15, "none", False, False, 0.33,
          "As modelled. Saddle walls lean 20 deg (no support). Higher infill adds stabilising mass."),
        E("drive_cover", "Drive cover / guard", RX180, "gray", std, 3, 20, "none", False, False, 0.60,
          "Upside down: flat top on the bed, tunnel open upward."),
        E("pinion_sleeve", "Pinion + journal sleeve", X_UP, "gray", fine, 4, 100, "none", True, True, 1.0,
          "Pinion on the bed, sleeve up. Designated weak link; print 2 spares."),
        E("crankshaft", "Crankshaft (hex bar + arm + post)", Y_UP, "gray", std, 4, 100, "none", True, False, 1.0,
          "Lying flat on a hex flat: layers run along the bar (torsion/bending strength)."),
        E("side_sleeve", "Side journal sleeve", X_UP, "gray", fine, 4, 100, "none", False, True, 1.0,
          "Flat flange on the bed, conical flange up."),
        E("knob", "Crank knob", X_UP, "accent", std, 3, 30, "none", False, False, 0.80,
          "Open (bore) end on the bed."),
        E("pin_lug", "Lug cross pin d5", np.eye(4), "gray", std, 4, 100, "none", False, False, 1.0,
          "Lying on its flat."),
        E("pin_cover", "Cover pin d3", np.eye(4), "accent", fine, 4, 100, "none", False, True, 1.0,
          "Lying on its flat. Print 2 spares."),
        E("pin_shaft", "Shaft cross pin d2.2", np.eye(4), "accent", fine, 4, 100, "none", False, True, 1.0,
          "Lying on its flat. Print 3 spares (small part)."),
        # ---- stage-02 sector rig (crops of the production parts) ----
        E("rig_hoop_front", "Rig: hoop front sector", RX180, "any", std, 4, 40, "none", True, True, 0.80,
          "Front face on the bed, split face up."),
        E("rig_hoop_rear", "Rig: hoop rear sector", np.eye(4), "any", std, 4, 40, "none", True, True, 0.80,
          "Rear face on the bed, split face up."),
        E("rig_base", "Rig: base (pedestal crop)", np.eye(4), "any", std, 3, 15, "none", False, False, 0.33,
          "As modelled."),
        E("rig_cover", "Rig: cover (crop)", RX180, "any", std, 3, 20, "none", False, False, 0.60,
          "Upside down."),
        E("rig_crank", "Rig: short crankshaft", Y_UP, "any", std, 4, 100, "none", True, False, 1.0,
          "Lying flat."),
        E("rig_knob", "Rig: knob", X_UP, "any", std, 3, 30, "none", False, False, 0.80,
          "Open end on the bed."),
    ]
    return {e.part: e for e in entries}


def print_pose(part: str, shape, cfg: Config = CFG) -> np.ndarray:
    """4x4 that puts the part in its print orientation, resting on Z = 0 and
    centred on the origin in XY."""
    m = plan(cfg)[part].orient
    bb = shape.moved(F.to_location(m)).BoundingBox()
    shift = F.trans([-0.5 * (bb.xmin + bb.xmax), -0.5 * (bb.ymin + bb.ymax), -bb.zmin])
    return shift @ m


def mass_g(part: str, volume_mm3: float, cfg: Config = CFG) -> float:
    return volume_mm3 * 1e-3 * cfg.prn.density_g_cm3 * plan(cfg)[part].solidity


SPARES = {"bowtie_key": 2, "pinion_sleeve": 2, "pin_cover": 2, "pin_shaft": 3,
          "insert": 1, "vane": 0}
