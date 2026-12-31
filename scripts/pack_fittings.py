"""Rebuild the hand-selected Sanctuary atlas from the original pack archives."""
import csv
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as folder:
    base = Path(folder)
    target = Path("assets/ui/fittings.png")
    (base / target).parent.mkdir(parents=True)
    with (ROOT / "scripts/interior_sources.csv").open(encoding="utf-8-sig", newline="") as data:
        for index, archive, entry in csv.reader(data):
            if int(index) not in {2, 4, 5, 9, 10, 12, 13, 14, 15, 16}:
                continue
            with zipfile.ZipFile(ROOT / "downloads" / archive) as z:
                (base / f"house{int(index)}.png").write_bytes(z.read(entry))
    subprocess.run(["pwsh", "-NoProfile", "-File", ROOT / "scripts/pack_fittings.ps1"], cwd=base, check=True)
    shutil.copyfile(base / target, ROOT / target)
