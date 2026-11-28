"""Engraved 7-segment numbers (no font dependency)."""
from __future__ import annotations

import cadquery as cq

SEG = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc",
       "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abfgcd"}


def seven_seg(text: str, h: float = 5.0, depth: float = 0.6) -> cq.Workplane:
    """Cutter for a number.  Origin at the lower-left corner of the first
    digit, digits advance along +X, the engraved face is Z = 0 (cutter
    occupies -depth <= z <= 0)."""
    w, t = 0.5 * h, 0.14 * h
    segs = dict(a=(0.5 * w, h, w, t), d=(0.5 * w, 0, w, t), g=(0.5 * w, 0.5 * h, w, t),
                f=(0, 0.75 * h, t, 0.5 * h), b=(w, 0.75 * h, t, 0.5 * h),
                e=(0, 0.25 * h, t, 0.5 * h), c=(w, 0.25 * h, t, 0.5 * h))
    out = None
    for k, ch in enumerate(text):
        for name in SEG[ch]:
            cx, cy, sx, sy = segs[name]
            b = (cq.Workplane("XY").box(max(sx, t), max(sy, t), depth,
                                        centered=(True, True, False))
                 .translate((cx + k * (w + 2 * t + 0.6), cy, -depth)))
            out = b if out is None else out.union(b)
    return out


def text_width(text: str, h: float = 5.0) -> float:
    w, t = 0.5 * h, 0.14 * h
    return len(text) * (w + 2 * t + 0.6)
