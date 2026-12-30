#!/usr/bin/env python3
"""
Build Windows installers for browser-based apps (Caddy + dist/ + launcher).

  python tools/build_app.py pdf-editor            build one app (folder name under apps/)
  python tools/build_app.py apps/pdf-editor       same, by path
  python tools/build_app.py --all                 build every app in apps/
  options:
    --dry-run        stage + patch + render files only (no PyInstaller / Inno Setup)
    --no-installer   build the app folder with PyInstaller but skip the installer

Your original dist/ is NEVER modified: it is copied to build/<id>/stage/ first.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS, APPS, BUILD, RELEASE = ROOT / "tools", ROOT / "apps", ROOT / "build", ROOT / "release"

DEFAULTS = {
    "publisher": "",
    "extensions": [],                 # file types to associate, e.g. [".pdf"]
    "set_default_association": True,  # also make this app the default class handler for them
    "icon": "",                       # path relative to the app folder, e.g. "icon.ico"
    "spa": False,                     # true = unknown paths fall back to /index.html
    "extra_caddy": [],                # extra Caddy directives for the app's handler
    "patches": [],                    # see README: [{"file", "find", "replace"}]
}


class BuildError(Exception):
    pass


def read_text(p) -> str:
    return Path(p).read_bytes().decode("utf-8")


def write_text(p, s: str, bom: bool = False) -> None:
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_bytes(s.encode("utf-8-sig" if bom else "utf-8"))   # no newline translation


# ----------------------------------------------------------------- config
def all_app_dirs():
    return sorted(d for d in APPS.iterdir()
                  if d.is_dir() and not d.name.startswith("_") and (d / "app.json").exists())


def check_fleet() -> None:
    """ids, ports and GUIDs must be unique across ALL apps (two apps on one port = conflict)."""
    seen = {"id": {}, "port": {}, "app_guid": {}}
    for d in all_app_dirs():
        raw = json.loads(read_text(d / "app.json"))
        for key, table in seen.items():
            v = raw.get(key)
            if v is None:
                continue
            if v in table:
                raise BuildError(f"duplicate {key} {v!r}: apps/{table[v]} and apps/{d.name}")
            table[v] = d.name


def load_config(app_dir: Path) -> dict:
    path = app_dir / "app.json"
    raw = json.loads(read_text(path))
    for k in ("name", "id", "version", "port"):
        if k not in raw:
            raise BuildError(f"{path}: missing \"{k}\"")
    if "app_guid" not in raw:                         # stable installer identity, created once
        raw["app_guid"] = str(uuid.uuid4()).upper()
        write_text(path, json.dumps(raw, indent=2, ensure_ascii=False) + "\n")
        print(f"  generated app_guid {raw['app_guid']} (saved to app.json - keep it!)")
    cfg = {**DEFAULTS, **raw}

    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,40}", cfg["id"]):
        raise BuildError('"id" must be lowercase letters, digits and dashes (e.g. "pdf-editor")')
    if not (isinstance(cfg["port"], int) and 1024 <= cfg["port"] <= 65535):
        raise BuildError('"port" must be an integer between 1024 and 65535')
    if not re.fullmatch(r"\d+(\.\d+){0,3}", str(cfg["version"])):
        raise BuildError('"version" must look like 1.0.0')
    for e in cfg["extensions"]:
        if not re.fullmatch(r"\.[A-Za-z0-9_-]+", e):
            raise BuildError(f'bad extension {e!r} (expected something like ".pdf")')

    cfg["exe_name"] = re.sub(r'[<>:"/\\|?*;]', "", cfg["name"]).strip()
    cfg["server_exe"] = f"{cfg['id']}-server.exe"     # unique name: easy to spot, safe to target
    return cfg


# --------------------------------------------------------------- staging
def apply_patches(dist: Path, cfg: dict) -> None:
    helper = read_text(TOOLS / "open_helper.js").strip()
    for i, p in enumerate(cfg["patches"], 1):
        for k in ("file", "find", "replace"):
            if k not in p:
                raise BuildError(f"patch #{i}: missing \"{k}\"")
        files = sorted(dist.glob(p["file"]))
        if len(files) != 1:
            raise BuildError(f"patch #{i}: \"{p['file']}\" matched {len(files)} files in dist/ (need exactly 1)")
        f = files[0]
        text = read_text(f)
        want, got = p.get("count", 1), text.count(p["find"])
        if got != want:
            raise BuildError(
                f"patch #{i}: expected {want} occurrence(s) of the \"find\" text in {f.name}, found {got}.\n"
                f"    The web app was probably rebuilt - run tools/inspect_bundle.py again and update the patch.")
        write_text(f, text.replace(p["find"], p["replace"].replace("{{OPEN_HELPER}}", helper)))
        print(f"  patched {f.name}")


def inject_open_handler(dist: Path) -> None:
    index_file = dist / "index.html"
    if not index_file.exists():
        return
    html = read_text(index_file)
    if "[open-with]" in html or "/__opened/" in html:
        return

    script_path = TOOLS / "open_with.html"
    if not script_path.exists():
        return
    script = read_text(script_path).strip()

    pattern = re.compile(r"</body>", re.IGNORECASE)
    match = pattern.search(html)
    if match:
        idx = match.start()
        html = html[:idx] + "  " + script + "\n" + html[idx:]
    else:
        html_end = re.search(r"</html>", html, re.IGNORECASE)
        if html_end:
            idx = html_end.start()
            html = html[:idx] + "  " + script + "\n" + html[idx:]
        else:
            html = html + "\n" + script + "\n"

    write_text(index_file, html)
    print("  injected open-with handler into index.html")


def render_caddyfile(cfg: dict) -> str:
    lines = (["try_files {path} /index.html"] if cfg["spa"] else []) + list(cfg["extra_caddy"])
    return (read_text(TOOLS / "Caddyfile.template")
            .replace("@@PORT@@", str(cfg["port"]))
            .replace("@@EXTRA@@", "\n\t\t".join(lines)))


def stage_licenses(app_dir: Path, cfg: dict, st: Path) -> Path:
    """Copy app license, third-party notices, Caddy Apache-2.0, and psutil BSD-3-Clause."""
    lic_dir = st / "licenses"
    lic_dir.mkdir(parents=True, exist_ok=True)
    repo_licenses = ROOT.parent / "LICENSES"

    # Copy any per-app licenses/ folder prepared alongside dist/
    app_lics = app_dir / "licenses"
    if app_lics.is_dir():
        shutil.copytree(app_lics, lic_dir, dirs_exist_ok=True)

    # Ensure core license texts are always present
    app_lic_text = cfg.get("license", "")
    if not (lic_dir / "LICENSE.txt").is_file() and repo_licenses.is_dir():
        if "AGPL" in app_lic_text and (repo_licenses / "AGPL-3.0.txt").is_file():
            shutil.copy2(repo_licenses / "AGPL-3.0.txt", lic_dir / "LICENSE.txt")
        elif (repo_licenses / "MIT-HeyPuter-Everything.txt").is_file():
            shutil.copy2(repo_licenses / "MIT-HeyPuter-Everything.txt", lic_dir / "LICENSE.txt")

    for core in ("Apache-2.0-Caddy.txt", "BSD-3-Clause-psutil.txt"):
        src_core = repo_licenses / core
        if src_core.is_file() and not (lic_dir / core).is_file():
            shutil.copy2(src_core, lic_dir / core)

    # Record modification disclosure and upstream commit SHA (if provided in app.json)
    upstream_sha = cfg.get("upstream_commit", "")
    lines = [
        f"App: {cfg['name']} ({cfg['id']}) v{cfg['version']}",
        f"License: {app_lic_text or 'see LICENSE.txt'}",
        f"Upstream repository: https://github.com/HeyPuter/everything",
        f"Upstream source path: {cfg.get('source_path', '') or 'not specified'}",
        f"Upstream commit SHA: {upstream_sha or 'not recorded'}",
        "Modifications: open_with.html injected into staged dist/index.html (plus any app.json patches).",
        "Local server: Caddy (Apache-2.0) bound to 127.0.0.1; psutil (BSD-3-Clause) process monitor.",
        "Build pipeline: https://github.com/heymycomputer/heymycomputer",
    ]
    write_text(lic_dir / "BUILD-INFO.txt", "\n".join(lines) + "\n")
    return lic_dir


def stage(app_dir: Path, cfg: dict, dry_run: bool) -> Path:
    src = app_dir / "dist"
    if not (src / "index.html").exists():
        raise BuildError(f"{src}\\index.html not found - copy the built web app into apps/{app_dir.name}/dist/")
    st = BUILD / cfg["id"] / "stage"
    shutil.rmtree(st, ignore_errors=True)
    st.mkdir(parents=True)
    shutil.copytree(src, st / "dist")
    apply_patches(st / "dist", cfg)
    inject_open_handler(st / "dist")
    stage_licenses(app_dir, cfg, st)

    shutil.copy2(TOOLS / "launcher.py", st / "launcher.py")
    caddy = TOOLS / "caddy.exe"
    if caddy.exists():
        shutil.copy2(caddy, st / cfg["server_exe"])
    elif dry_run:
        print("  (dry run) tools/caddy.exe missing - skipped")
    else:
        raise BuildError("tools/caddy.exe not found - download it from https://caddyserver.com/download")
    write_text(st / "Caddyfile", render_caddyfile(cfg))
    write_text(st / "config.json", json.dumps(
        {k: cfg[k] for k in ("name", "id", "port", "server_exe")}, indent=2) + "\n")
    return st


# ------------------------------------------------------------ pyinstaller
def run_pyinstaller(st: Path, cfg: dict, app_dir: Path) -> Path:
    base = BUILD / cfg["id"]
    out = base / "out"
    sep = os.pathsep                                   # ';' on Windows
    # Verify required launcher dependencies before packaging
    try:
        import psutil
    except ImportError:
        import importlib
        import site

        print(f"psutil is missing from {sys.executable}. Installing automatically...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "psutil"])
        except subprocess.CalledProcessError as e:
            raise BuildError(
                f"Failed to automatically install psutil into {sys.executable}.\n"
                f"Please run manually: {sys.executable} -m pip install -r requirements.txt"
            ) from e

        # Explicitly register the user site-packages folder in the running process
        user_site = site.getusersitepackages()
        if user_site not in sys.path:
            site.addsitedir(user_site)
        importlib.invalidate_caches()

        import psutil

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--noconsole",
        "--onedir",
        "--collect-all", "psutil",
        "--name", cfg["exe_name"], "--distpath", str(out), "--workpath", str(base / "work"),
        "--specpath", str(base),
        "--add-data", f"{st / 'config.json'}{sep}.",
        "--add-data", f"{st / 'Caddyfile'}{sep}.",
        "--add-data", f"{st / cfg['server_exe']}{sep}.",
        "--add-data", f"{st / 'dist'}{sep}dist"
    ]
    icon = app_dir / cfg["icon"] if cfg["icon"] else None
    if icon and icon.exists():
        cmd += ["--icon", str(icon)]
    elif cfg["icon"]:
        print(f"  warning: icon {cfg['icon']} not found - using the default icon")
    cmd.append(str(st / "launcher.py"))
    subprocess.run(cmd, check=True)
    result = out / cfg["exe_name"]
    if not (result / f"{cfg['exe_name']}.exe").exists():
        raise BuildError("PyInstaller finished but the exe was not produced")
    return result


# --------------------------------------------------------------- installer
def registry_lines(cfg: dict) -> str:
    if not cfg["extensions"]:
        return ""
    exe, prog, base = cfg["exe_name"] + ".exe", cfg["id"] + ".File", r"Software\Classes"
    r = [f'Root: HKA; Subkey: "{base}\\{prog}"; ValueType: string; ValueName: ""; ValueData: "{cfg["name"]} file"; Flags: uninsdeletekey',
         f'Root: HKA; Subkey: "{base}\\{prog}\\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{{app}}\\{exe},0"',
         f'Root: HKA; Subkey: "{base}\\{prog}\\shell\\open\\command"; ValueType: string; ValueName: ""; ValueData: """{{app}}\\{exe}"" ""%1"""']
    for ext in cfg["extensions"]:
        if cfg["set_default_association"]:
            r.append(f'Root: HKA; Subkey: "{base}\\{ext}"; ValueType: string; ValueName: ""; ValueData: "{prog}"; Flags: uninsdeletevalue')
        r.append(f'Root: HKA; Subkey: "{base}\\{ext}\\OpenWithProgids"; ValueType: string; ValueName: "{prog}"; ValueData: ""; Flags: uninsdeletevalue')
        r.append(f'Root: HKA; Subkey: "{base}\\Applications\\{exe}\\SupportedTypes"; ValueType: string; ValueName: "{ext}"; ValueData: ""')
    return "\n".join(r)


def render_iss(cfg: dict, app_dir: Path, src_dir: Path) -> Path:
    exe = cfg["exe_name"] + ".exe"
    icon = app_dir / cfg["icon"] if cfg["icon"] else None
    values = {
        "NAME": cfg["name"], "ID": cfg["id"], "GUID": cfg["app_guid"], "VERSION": str(cfg["version"]),
        "PUBLISHER_LINE": f"AppPublisher={cfg['publisher']}" if cfg["publisher"] else "",
        "EXE": exe, "OUTDIR": str(RELEASE), "SRCDIR": str(src_dir),
        "LICENSESDIR": str(BUILD / cfg["id"] / "stage" / "licenses"),
        "SETUP_NAME": re.sub(r"\s+", "-", cfg["exe_name"]) + f"-Setup-{cfg['version']}",
        "ICON_LINE": f"SetupIconFile={icon}" if icon and icon.exists() else "",
        "REGISTRY": registry_lines(cfg),
    }
    text = read_text(TOOLS / "installer.iss.template")
    for k, v in values.items():
        text = text.replace(f"@@{k}@@", v)
    iss = BUILD / cfg["id"] / "installer.iss"
    write_text(iss, text, bom=True)                    # BOM so Inno reads non-ASCII names correctly
    return iss


def find_iscc() -> str:
    cands = [os.environ.get("ISCC")]
    for root in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"),
                 os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs")):
        if root:
            cands.append(os.path.join(root, "Inno Setup 6", "ISCC.exe"))
    for c in cands:
        if c and os.path.exists(c):
            return c
    raise BuildError("Inno Setup 6 not found (https://jrsoftware.org/isdl.php) - or set %ISCC%, or use --no-installer")


# -------------------------------------------------------------------- main
def build(app_dir: Path, dry_run: bool, no_installer: bool) -> str:
    print(f"\n=== {app_dir.name} ===")
    cfg = load_config(app_dir)
    st = stage(app_dir, cfg, dry_run)
    src_dir = BUILD / cfg["id"] / "out" / cfg["exe_name"]
    iss = render_iss(cfg, app_dir, src_dir)
    if dry_run:
        return f"dry run OK -> {st}"
    result = run_pyinstaller(st, cfg, app_dir)
    if no_installer:
        return f"built {result}"
    RELEASE.mkdir(exist_ok=True)
    subprocess.run([find_iscc(), "/Q", str(iss)], check=True)
    return f"installer in {RELEASE}"


def resolve(arg: str) -> Path:
    for p in (Path(arg), APPS / arg):
        if (p / "app.json").exists():
            return p.resolve()
    for d in all_app_dirs():
        try:
            cfg = json.loads(read_text(d / "app.json"))
            if cfg.get("id") == arg or d.name.lower() == arg.lower():
                return d.resolve()
        except Exception:
            pass
    raise BuildError(f"no app.json found for '{arg}'")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("apps", nargs="*")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-installer", action="store_true")
    a = ap.parse_args()
    if not a.all and not a.apps:
        ap.error("give an app folder name, or --all")
    try:
        check_fleet()
        targets = all_app_dirs() if a.all else [resolve(x) for x in a.apps]
    except BuildError as e:
        print(f"ERROR: {e}")
        return 1

    results = {}
    for d in targets:
        try:
            results[d.name] = build(d, a.dry_run, a.no_installer)
        except (BuildError, subprocess.CalledProcessError) as e:
            results[d.name] = f"FAILED: {e}"
    print("\n--- summary ---")
    for name, r in results.items():
        print(f"{name:30} {r}")
    return 1 if any(r.startswith("FAILED") for r in results.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
