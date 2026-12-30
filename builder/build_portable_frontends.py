#!/usr/bin/env python3
"""
Local Windows portable frontend builder for HeyPuter/everything.

Replaces the Google Colab notebook with a standalone local Python script that
requires NO Google services or Drive mount.

It extracts (or reads) a local copy of HeyPuter/everything, discovers apps from
amplify.yml, builds selected apps with Node.js/npm, fetches official Caddy for
Windows x64 (or reuses a local caddy.exe), and packages each built app into a
portable Windows ZIP containing dist/, caddy.exe, Caddyfile, a .bat launcher,
and README-Windows.txt.

Examples:
  python build_portable_frontends.py --repo-zip everything-main.zip --apps vector-studio
  python build_portable_frontends.py --repo-dir C:\\src\\everything --apps pdf spreadsheet
  python build_portable_frontends.py --repo-zip everything-main.zip --all --output-dir ./out
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

try:
    import yaml
except ImportError as exc:
    raise SystemExit(
        "PyYAML is required. Install it with: pip install -r requirements.txt"
    ) from exc


def safe_extract(zip_path: Path, dest: Path) -> None:
    dest = dest.resolve()
    with zipfile.ZipFile(zip_path, "r") as z:
        for info in z.infolist():
            target = (dest / info.filename).resolve()
            if target != dest and dest not in target.parents:
                raise ValueError(f"Unsafe ZIP path detected: {info.filename}")
        z.extractall(dest)


def check_node() -> None:
    for tool in ("node", "npm"):
        exe = shutil.which(tool)
        if not exe:
            raise SystemExit(
                f"ERROR: '{tool}' not found in PATH. Install Node.js 22+ from https://nodejs.org/"
            )
    node_ver = subprocess.check_output(["node", "--version"], text=True, shell=(sys.platform == "win32")).strip()
    npm_ver = subprocess.check_output(["npm", "--version"], text=True, shell=(sys.platform == "win32")).strip()
    print(f"Node: {node_ver} | npm: {npm_ver}")


def discover_apps(repo_root: Path) -> list[str]:
    amplify_path = repo_root / "amplify.yml"
    if not amplify_path.is_file():
        raise FileNotFoundError(f"amplify.yml not found in {repo_root}")
    with amplify_path.open("r", encoding="utf-8") as f:
        amplify = yaml.safe_load(f) or {}

    return sorted({
        item.get("appRoot")
        for item in (amplify.get("applications", []) or [])
        if isinstance(item, dict)
        and isinstance(item.get("appRoot"), str)
        and item["appRoot"].startswith("src/")
    })


def run_logged(command: str, cwd: Path) -> None:
    print(f"\n[{cwd}] $ {command}")
    p = subprocess.run(
        command,
        cwd=str(cwd),
        shell=True,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    output = p.stdout or ""
    print(output[-8000:])
    if p.returncode != 0:
        raise RuntimeError(f"Command failed ({p.returncode}): {command}\n{output[-4000:]}")


def detect_git_sha(repo_root: Path) -> str:
    """Return HEAD commit SHA if repo_root is a Git checkout, else empty string."""
    if not (repo_root / ".git").exists():
        return ""
    try:
        p = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            timeout=10,
        )
        return p.stdout.strip() if p.returncode == 0 else ""
    except Exception:
        return ""


def copy_app_licenses(
    app_dir: Path,
    repo_root: Path,
    dest_dir: Path,
    caddy_license: Path | None,
    upstream_sha: str,
    caddy_tag: str,
) -> None:
    """Bundle app license, third-party notices, Caddy Apache-2.0 text, and source SHA."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    app_lic = app_dir / "LICENSE"
    root_lic = repo_root / "LICENSE"
    if app_lic.is_file():
        shutil.copy2(app_lic, dest_dir / "LICENSE.txt")
    elif root_lic.is_file():
        shutil.copy2(root_lic, dest_dir / "LICENSE.txt")

    tp_dir = dest_dir / "third_party"
    for p in sorted(app_dir.rglob("*")):
        if not p.is_file():
            continue
        rel = str(p.relative_to(app_dir)).replace("\\", "/")
        if rel == "LICENSE":
            continue
        if "/tmp/" in "/" + rel or "/tests/" in "/" + rel or "/node_modules/" in "/" + rel:
            continue
        if p.suffix.lower() in {".js", ".mjs", ".ts", ".py", ".json", ".css", ".html", ".svg", ".png"}:
            continue
        low = p.name.lower()
        if any(k in low for k in ("license", "copying", "notice", "third_party", "third-party", "ofl")):
            target = tp_dir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, target)

    if caddy_license and caddy_license.is_file():
        shutil.copy2(caddy_license, dest_dir / "Apache-2.0-Caddy.txt")
    else:
        fallback = Path(__file__).resolve().parent.parent / "LICENSES" / "Apache-2.0-Caddy.txt"
        if fallback.is_file():
            shutil.copy2(fallback, dest_dir / "Apache-2.0-Caddy.txt")

    info_lines = [
        "Upstream repository: https://github.com/HeyPuter/everything",
        f"Upstream commit SHA: {upstream_sha or 'unknown (not a Git checkout)'}",
        f"Source path: {app_dir.relative_to(repo_root)}",
        f"Caddy version: {caddy_tag or 'local/unspecified'}",
        "Caddy source/license (Apache-2.0): https://github.com/caddyserver/caddy",
    ]
    (dest_dir / "SOURCE-COMMIT.txt").write_text("\n".join(info_lines) + "\n", encoding="utf-8")


def download_caddy(dest_dir: Path) -> tuple[Path, Path | None, str]:
    dest_dir.mkdir(parents=True, exist_ok=True)
    api_url = "https://api.github.com/repos/caddyserver/caddy/releases/latest"
    req = urllib.request.Request(api_url, headers={"User-Agent": "HeyMyComputer-Local-Builder"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        release = json.loads(resp.read().decode("utf-8"))

    asset = next(
        (
            a for a in release.get("assets", [])
            if "windows_amd64" in a["name"].lower() and a["name"].lower().endswith(".zip")
        ),
        None,
    )
    if not asset:
        raise RuntimeError("Official Caddy release has no windows_amd64 ZIP asset.")

    tag = release.get("tag_name") or ""
    archive = dest_dir / asset["name"]
    print(f"Downloading Caddy {tag} ({asset['name']})...")
    req = urllib.request.Request(asset["browser_download_url"], headers={"User-Agent": "HeyMyComputer-Local-Builder"})
    with urllib.request.urlopen(req, timeout=120) as resp, archive.open("wb") as out:
        shutil.copyfileobj(resp, out)

    caddy_license: Path | None = None
    with zipfile.ZipFile(archive, "r") as z:
        member = next((name for name in z.namelist() if name.lower().endswith("caddy.exe")), None)
        if not member:
            raise RuntimeError("caddy.exe missing from official Caddy archive.")
        caddy_exe = dest_dir / "caddy.exe"
        caddy_exe.write_bytes(z.read(member))

        lic_member = next((name for name in z.namelist() if Path(name).name.lower() == "license"), None)
        if lic_member:
            caddy_license = dest_dir / "Apache-2.0-Caddy.txt"
            caddy_license.write_bytes(z.read(lic_member))

    print(f"Caddy ready: {caddy_exe} ({tag})")
    return caddy_exe, caddy_license, tag


def package_app(
    slug: str,
    dist: Path,
    rel: str,
    repo_root: Path,
    caddy_exe: Path,
    caddy_license: Path | None,
    caddy_tag: str,
    upstream_sha: str,
    staging_root: Path,
    output_dir: Path,
) -> Path:
    display = slug.replace("-", " ").title()
    folder = staging_root / slug
    folder.mkdir(parents=True, exist_ok=True)
    shutil.copytree(dist, folder / "dist")
    shutil.copy2(caddy_exe, folder / "caddy.exe")
    copy_app_licenses(repo_root / rel, repo_root, folder / "licenses", caddy_license, upstream_sha, caddy_tag)

    (folder / "Caddyfile").write_text(
        ":8080 {\n    root * ./dist\n    try_files {path} {path}/ /index.html\n    file_server\n}\n",
        encoding="utf-8",
    )

    bat_name = f"Start {display}.bat"
    bat_text = (
        "@echo off\r\n"
        'cd /d "%~dp0"\r\n'
        f"echo Starting {display} at http://localhost:8080\r\n"
        'start "" http://localhost:8080\r\n'
        'caddy.exe run --config "%~dp0Caddyfile"\r\n'
        "pause\r\n"
    )
    (folder / bat_name).write_bytes(bat_text.encode("utf-8"))

    readme = (
        f"{display} - Windows portable frontend\n\n"
        "START\n"
        f'1. Extract this ZIP to a folder.\n2. Double-click "{bat_name}".\n'
        "3. If needed, open http://localhost:8080 in your browser.\n"
        "4. Keep the command window open while using the app.\n"
        "5. Close the command window to stop the server.\n\n"
        "REQUIREMENTS\n64-bit Windows x86-64. No Node.js/npm needed to serve this static frontend.\n\n"
        "LIMITATIONS\n"
        "This is not a native desktop app or complete backend. Puter login, APIs, cloud storage, "
        "and other remote services may still need internet access. Build success does not guarantee "
        "runtime compatibility. Some apps need special server configuration or environment variables.\n\n"
        f"Source folder: {rel}\n"
        f"Upstream commit SHA: {upstream_sha or 'unknown (not a Git checkout)'}\n"
        "Upstream repo: https://github.com/HeyPuter/everything\n"
        "Licenses & notices: see the licenses/ folder in this archive.\n"
        f"Caddy version: {caddy_tag or 'local/unspecified'}\n"
        "Caddy source/license (Apache-2.0): https://github.com/caddyserver/caddy\n"
    )
    (folder / "README-Windows.txt").write_text(readme, encoding="utf-8")

    zip_base = output_dir / f"{slug}-windows-portable"
    zip_path = Path(shutil.make_archive(str(zip_base), "zip", root_dir=folder))
    print(f"Created: {zip_path} ({zip_path.stat().st_size / (1024 * 1024):.1f} MB)")
    return zip_path


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src_group = ap.add_mutually_exclusive_group(required=True)
    src_group.add_argument("--repo-zip", type=Path, help="Path to downloaded HeyPuter/everything ZIP file")
    src_group.add_argument("--repo-dir", type=Path, help="Path to local extracted/cloned HeyPuter/everything folder")

    sel_group = ap.add_mutually_exclusive_group()
    sel_group.add_argument("--apps", nargs="+", help="App folder names under src/ (e.g. vector-studio pdf)")
    sel_group.add_argument("--all", action="store_true", help="Build every app listed in amplify.yml")
    sel_group.add_argument("--list", action="store_true", help="List discovered apps from amplify.yml and exit")

    ap.add_argument("--output-dir", type=Path, default=Path("./heyputer-windows-packages"), help="Output folder for ZIPs")
    ap.add_argument("--work-dir", type=Path, default=Path("./heyputer-work"), help="Temporary working folder")
    ap.add_argument("--caddy-exe", type=Path, help="Use an existing local caddy.exe instead of downloading")
    ap.add_argument("--keep-work", action="store_true", help="Keep extracted/staging work folder after completion")
    args = ap.parse_args()

    work = args.work_dir.resolve()
    if args.repo_zip:
        if not args.repo_zip.is_file():
            raise SystemExit(f"ERROR: ZIP not found: {args.repo_zip}")
        if work.exists():
            shutil.rmtree(work)
        work.mkdir(parents=True)
        print(f"Extracting {args.repo_zip} to {work} ...")
        safe_extract(args.repo_zip, work)
        configs = list(work.rglob("amplify.yml"))
        if not configs:
            raise SystemExit("ERROR: amplify.yml not found in ZIP. Use the full HeyPuter/everything repo ZIP.")
        repo_root = configs[0].parent
    else:
        repo_root = args.repo_dir.resolve()
        if not (repo_root / "amplify.yml").is_file():
            raise SystemExit(f"ERROR: amplify.yml not found in {repo_root}")

    print(f"Repository root: {repo_root}")
    app_paths = discover_apps(repo_root)

    if args.list:
        print(f"\nDiscovered {len(app_paths)} apps in amplify.yml:")
        for p in app_paths:
            print(f"  - {Path(p).name}  ({p})")
        return 0

    if not args.all and not args.apps:
        ap.error("Specify --apps <name...>, --all, or --list")

    if args.all:
        target_paths = app_paths
    else:
        wanted = set(args.apps)
        target_paths = [p for p in app_paths if Path(p).name in wanted]
        missing = wanted - {Path(p).name for p in target_paths}
        if missing:
            raise SystemExit(f"ERROR: App(s) not found in amplify.yml: {sorted(missing)}")

    check_node()
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    built = []
    for rel in target_paths:
        app_dir = repo_root / rel
        result = {"app_root": rel, "status": "failed", "details": ""}
        print("\n" + "=" * 70 + f"\nBUILD: {rel}\n" + "=" * 70)
        try:
            pkg_file = app_dir / "package.json"
            if not pkg_file.is_file():
                raise FileNotFoundError(f"Missing {pkg_file}")
            pkg = json.loads(pkg_file.read_text(encoding="utf-8"))
            if "build" not in (pkg.get("scripts") or {}):
                raise RuntimeError("No scripts.build in package.json")

            install_cmd = "npm ci" if (app_dir / "package-lock.json").is_file() else "npm install"
            run_logged(install_cmd, app_dir)
            run_logged("npm run build", app_dir)

            dist = app_dir / "dist"
            if not dist.is_dir() or not any(dist.iterdir()):
                raise RuntimeError("Build completed but dist/ is missing or empty.")
            built.append((Path(rel).name, dist, rel))
            result["status"] = "success"
            result["details"] = str(dist)
        except Exception as exc:
            result["details"] = str(exc)
            print(f"FAILED: {exc}")
        results.append(result)

    packaged = []
    if built:
        upstream_sha = detect_git_sha(repo_root)
        if args.caddy_exe:
            if not args.caddy_exe.is_file():
                raise SystemExit(f"ERROR: --caddy-exe not found: {args.caddy_exe}")
            caddy_exe = args.caddy_exe.resolve()
            sibling_lic = caddy_exe.parent / "LICENSE"
            caddy_license = sibling_lic if sibling_lic.is_file() else None
            caddy_tag = ""
            print(f"Using local Caddy: {caddy_exe}")
        else:
            caddy_exe, caddy_license, caddy_tag = download_caddy(work / "caddy-win")

        staging_root = work / "packages"
        if staging_root.exists():
            shutil.rmtree(staging_root)
        staging_root.mkdir(parents=True, exist_ok=True)
        for slug, dist, rel in built:
            packaged.append(
                package_app(
                    slug, dist, rel, repo_root, caddy_exe, caddy_license, caddy_tag, upstream_sha, staging_root, output_dir
                )
            )

    print("\n=== BUILD REPORT ===")
    for r in results:
        print(f"  {r['status'].upper():7} | {r['app_root']} | {r['details'][:200]}")
    print(f"\nCreated {len(packaged)} package(s) in: {output_dir}")

    if args.repo_zip and not args.keep_work and work.exists():
        shutil.rmtree(work, ignore_errors=True)

    return 0 if all(r["status"] == "success" for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
