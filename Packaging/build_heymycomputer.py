#!/usr/bin/env python3
"""
Build a single self-contained Packaging/dist/HeyMyComputer.exe.

Step 1: Compile heymycomputer.py with PyInstaller (--onefile --noconsole),
        bundling apps_catalog.json, icons/, and licenses/.
Step 2: Append every .exe installer from ../Built exe files/ directly onto
        HeyMyComputer.exe as an uncompressed ZIP overlay (ZIP_STORED).
        Because installers are already LZMA2-compressed, ZIP_STORED avoids
        wasted CPU and lets HeyMyComputer.exe launch instantly while
        extracting only the single clicked installer on demand.

Options:
  --no-bundle-installers   Build only the thin launcher EXE without embedding
                           "Built exe files/*.exe".
"""
import argparse
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BUILT_DIR = ROOT.parent / "Built exe files"
SEP = os.pathsep


def build_base_exe() -> Path:
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--noconsole",
        "--onefile",
        "--name", "HeyMyComputer",
        "--distpath", str(ROOT / "dist"),
        "--workpath", str(ROOT / "build"),
        "--specpath", str(ROOT / "build"),
        "--add-data", f"{ROOT / 'apps_catalog.json'}{SEP}.",
        "--add-data", f"{ROOT / 'icons'}{SEP}icons",
        "--add-data", f"{ROOT / 'licenses'}{SEP}licenses",
        str(ROOT / "heymycomputer.py"),
    ]
    print("Step 1/2: Building base HeyMyComputer.exe with PyInstaller...")
    subprocess.run(cmd, check=True)
    exe = ROOT / "dist" / "HeyMyComputer.exe"
    if not exe.exists():
        raise SystemExit("ERROR: HeyMyComputer.exe was not produced.")
    print(f"  Base EXE: {exe} ({exe.stat().st_size / (1024 * 1024):.1f} MB)")
    return exe


def append_installers(exe: Path, installers_dir: Path) -> None:
    catalog = json.loads((ROOT / "apps_catalog.json").read_text(encoding="utf-8"))
    allowed = {entry["installer"] for entry in catalog}
    all_exes = sorted(installers_dir.glob("*.exe"))
    installers = [p for p in all_exes if p.name in allowed]
    skipped = [p.name for p in all_exes if p.name not in allowed]
    if skipped:
        print(f"\nSkipping non-catalog installer(s): {', '.join(skipped)}")
    if not installers:
        raise SystemExit(f"ERROR: No cataloged .exe installers found in {installers_dir}")
    print(f"\nStep 2/2: Embedding {len(installers)} installers from {installers_dir} ...")
    with zipfile.ZipFile(exe, "a", compression=zipfile.ZIP_STORED, allowZip64=True) as z:
        for i, path in enumerate(installers, 1):
            print(f"  [{i:2d}/{len(installers)}] {path.name} ({path.stat().st_size / (1024 * 1024):.1f} MB)")
            z.write(path, arcname=path.name)
    print(f"\nSUCCESS: Self-contained {exe} ({exe.stat().st_size / (1024 * 1024):.1f} MB)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-bundle-installers", action="store_true")
    ap.add_argument("--installers-dir", type=Path, default=BUILT_DIR)
    args = ap.parse_args()

    exe = build_base_exe()
    if not args.no_bundle_installers:
        append_installers(exe, args.installers_dir)
    else:
        print(f"\nSUCCESS (thin launcher only): {exe} ({exe.stat().st_size / (1024 * 1024):.1f} MB)")


if __name__ == "__main__":
    main()
