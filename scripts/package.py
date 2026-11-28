#!/usr/bin/env python
"""Versioned release archive: printable files, documents and evidence."""
import json
import zipfile
from pathlib import Path

from ouroboros.config import CFG

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"


def main() -> None:
    rep = OUT / "reports" / "validation.json"
    status = "UNVALIDATED"
    if rep.exists():
        status = json.loads(rep.read_text())["verdict"]["status"]
    name = f"OUROBOROS-v{CFG.version}-{CFG.release_label.replace(' ', '-')}"
    target = OUT / f"{name}.zip"
    include = [OUT / "release", OUT / "rig", OUT / "reports", OUT / "renders",
               ROOT / "calibration", ROOT / "docs"]
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for base in include:
            for f in sorted(base.rglob("*")):
                if f.is_file() and f.suffix != ".zip":
                    z.write(f, Path(name) / f.relative_to(ROOT))
        z.writestr(f"{name}/STATUS.txt",
                   f"OUROBOROS {CFG.version}\n{CFG.release_label} - never printed.\n"
                   f"Digital validation: {status}\nStart with docs/FINAL_REPORT.md\n")
    print(f"wrote {target} ({target.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
