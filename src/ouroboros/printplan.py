"""Per-part manufacturing data: print orientation, colour group, starting
slicer settings and mass estimates.  Settings are INITIAL SUGGESTIONS for
PLA+ on a 0.4 mm nozzle -- not measured values."""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import band as B
from . import frames as F
from .config import CFG, Config

RX180 = F.rot([1, 0, 0], math.pi)
X_UP = F.rot([0, 1, 0], -0.5 * math.pi)       # part +X -> print +Z
X_DOWN = F.rot([0, 1, 0], 0.5 * math.pi)      # part +X -> print -Z
Y_UP = F.rot([1, 0, 0], 0.5 * math.pi)        # part +Y -> print +Z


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
    entries = []
    for k in range(cfg.band.n_seg):
        col = cfg.colors.band_groups[k % len(cfg.colors.band_groups)]
        entries.append(E(f"band_{k + 1:02d}", f"Band segment {k + 1:02d}",
                         B.segment_print_matrix(k, cfg), col, std, 3, 15, "none", True, False,
                         0.72, "Stand on the numbered joint face (web + tenon are the first "
                               "3 mm). Seam on the inner face."))
    entries += [
        E("track_ring", "Track ring (bevel ring gear + V rim)", RX180, "gray", fine, 4, 40,
          "none", True, True, 0.80,
          "Teeth UP, plain front face on the bed. Slow outer walls 25-30 mm/s."),
        E("tusk_key", "Tusk key (wedge)", np.eye(4), "accent", fine, 4, 100, "none", False, True,
          1.0, "Lying on its flat face. Print 3 spares."),
        E("stand", "Stand (plinth, roller forks, catcher post, tower)", np.eye(4), "charcoal", std,
          4, 40, "none", False, False, 0.50,
          "As modelled. Fork cheeks, notch and catcher grooves and legs lean <= 45 deg "
          "(no support). 40 % infill: the stand is the sculpture's ballast."),
        E("roller", "V roller", np.eye(4), "gray", fine, 4, 100, "none", False, True, 1.0,
          "Flat, chamfered face down. The groove's upper flank overhangs 41 deg (no support). "
          "Print 1 spare."),
        E("pin_roller", "Roller pin d2.5", np.eye(4), "accent", fine, 4, 100, "none", False, True,
          1.0, "Lying on its flat. Print 2 spares."),
        E("crank_cap", "Crank hood (rear bearing half + pinion guard)",
          F.rot([1, 0, 0], -0.5 * math.pi), "charcoal", std, 4, 25, "none", True, False, 0.55,
          "Flat rear face on the bed, cavities open upwards (no support); the key's slot "
          "runs across the plate (a 5.0 mm bridge)."),
        E("pinion", "Bevel pinion 16T", X_DOWN, "gray", fine, 4, 100, "none", True, True, 1.0,
          "Collar on the bed, spigot up: collar, 45 deg cone and bearer carry the teeth "
          "(tip relief at the heel). Designated weak link; print 2 spares."),
        E("crank_sleeve", "Crank journal sleeve", X_UP, "gray", fine, 4, 100, "none", False, True,
          1.0, "Flat flange on the bed, conical flange up."),
        E("crankshaft", "Crankshaft (hex bar + arm + post)", Y_UP, "gray", std, 4, 100, "none",
          True, False, 1.0, "Lying flat on a hex flat: layers run along the bar."),
        E("knob", "Crank knob", X_UP, "accent", std, 3, 30, "none", False, False, 0.80,
          "Open (bore) end on the bed."),
        E("key_hood", "Hood key (wedge)", X_UP, "accent", fine, 4, 100, "none", False, True, 1.0,
          "On its side: the taper lies in the bed plane, layers run along the key. "
          "Print 1 spare."),
        E("pin_shaft", "Shaft cross pin d2.2", np.eye(4), "accent", fine, 4, 100, "none", False,
          True, 1.0, "Lying on its flat. Print 2 spares."),
        # ---- stage-02 sector rig (crops of production parts) ----
        E("rig_ring", "Rig: track ring sector", RX180, "any", fine, 4, 40, "none", True, True,
          0.80, "Teeth UP."),
        E("rig_stand", "Rig: stand (crop)", np.eye(4), "any", std, 3, 15, "none", False, False,
          0.30, "As modelled."),
    ]
    return {e.part: e for e in entries}


def print_pose(part: str, shape, cfg: Config = CFG) -> np.ndarray:
    """4x4 that puts the part in its print orientation, resting on Z = 0 and
    centred on the origin in XY."""
    m = plan(cfg)[part].orient
    bb = F.exact_bbox(shape.moved(F.to_location(m)))
    shift = F.trans([-0.5 * (bb.xmin + bb.xmax), -0.5 * (bb.ymin + bb.ymax), -bb.zmin])
    return shift @ m


def mass_g(part: str, volume_mm3: float, cfg: Config = CFG) -> float:
    return volume_mm3 * 1e-3 * cfg.prn.density_g_cm3 * plan(cfg)[part].solidity


SPARES = {"tusk_key": 3, "pinion": 2, "key_hood": 1, "pin_shaft": 2, "roller": 1, "pin_roller": 2}
