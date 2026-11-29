"""Resumable long runs (``ouroboros validate --checkpoint DIR``).

The full validation takes about three hours.  With a checkpoint directory every stage, and
every case of the long mesh and tolerance stages, is saved as it finishes, under a key that
includes a fingerprint of the package's source code, the configuration and the versions of
the libraries it uses.  A run that was stopped part-way then continues where it stopped,
with exactly the same code; a change to any source file, setting or library version starts
a fresh directory.  The report records how many runs it was assembled from and what was
carried over.
"""
from __future__ import annotations

import hashlib
import json
import pickle
import time
from pathlib import Path

_STATE: dict = {}


LIBRARIES = ("cadquery", "cadquery-ocp", "numpy", "scipy", "trimesh", "python-fcl", "vtk")


def fingerprint(cfg, extra: str = "") -> str:
    """SHA-256 of every source file of the package, the configuration, the versions of the
    geometry and numerics libraries, the Python version and ``extra``."""
    import platform
    from importlib.metadata import PackageNotFoundError, version
    h = hashlib.sha256()
    for f in sorted(Path(__file__).resolve().parent.glob("*.py")):
        h.update(f.name.encode() + b"\0" + f.read_bytes() + b"\0")
    h.update(json.dumps(cfg.as_dict(), sort_keys=True, default=str).encode())
    for lib in LIBRARIES:
        try:
            v = version(lib)
        except PackageNotFoundError:
            v = "-"
        h.update(f"{lib}=={v};".encode())
    h.update(platform.python_version().encode())
    h.update(extra.encode())
    return h.hexdigest()


def open_dir(root, cfg, extra: str = "") -> Path:
    """Use ``root/<fingerprint>`` for this run, and start a new session in its log."""
    fp = fingerprint(cfg, extra)
    d = Path(root) / fp[:16]
    d.mkdir(parents=True, exist_ok=True)
    log = d / "sessions.json"
    sessions = json.loads(log.read_text()) if log.exists() else []
    now = time.time()
    sessions.append([now, now])
    _STATE.clear()
    _STATE.update(dir=d, fingerprint=fp, sessions=sessions, reused=[], cfg=cfg, extra=extra)
    _write_sessions()
    return d


def close() -> None:
    _STATE.clear()


def active() -> bool:
    return "dir" in _STATE


def _write_sessions() -> None:
    p = _STATE["dir"] / "sessions.json"
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(_STATE["sessions"]))
    tmp.replace(p)


def _path(key: str) -> Path:
    return _STATE["dir"] / (hashlib.sha256(key.encode()).hexdigest()[:24] + ".pkl")


def load(key: str):
    """``(True, value)`` if ``key`` was saved in this checkpoint, else ``(False, None)``."""
    if not active():
        return False, None
    p = _path(key)
    if not p.exists():
        return False, None
    k, value = pickle.loads(p.read_bytes())
    if k != key:
        return False, None
    _STATE["reused"].append(key)
    return True, value


def save(key: str, value) -> None:
    if not active():
        return
    if fingerprint(_STATE["cfg"], _STATE["extra"]) != _STATE["fingerprint"]:
        raise RuntimeError("the source code, the configuration or a library changed during the run; "
                           "its results would be filed under the old fingerprint")
    p = _path(key)
    tmp = p.with_suffix(".tmp")
    tmp.write_bytes(pickle.dumps((key, value)))
    tmp.replace(p)
    _STATE["sessions"][-1][1] = time.time()
    _write_sessions()


def stage(key: str, fn):
    """``fn()``, or its value saved by an earlier run of the same code."""
    found, value = load(key)
    if found:
        return value
    value = fn()
    save(key, value)
    return value


def summary() -> dict | None:
    """What the report records: runs, their total time, what was carried over."""
    if not active():
        return None
    _STATE["sessions"][-1][1] = time.time()
    _write_sessions()
    reused = _STATE["reused"]
    return dict(fingerprint=_STATE["fingerprint"][:16], runs=len(_STATE["sessions"]),
                seconds_all_runs=sum(b - a for a, b in _STATE["sessions"]),
                reused_stages=sorted(k for k in reused if not k.startswith("case ")),
                reused_cases=sum(1 for k in reused if k.startswith("case ")))
