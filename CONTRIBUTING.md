# Contributing to HeyMyComputer

Thank you for your interest in improving or forking **HeyMyComputer**!

> **Maintenance note:** The `v1.0.1` release is a standalone snapshot built from pinned `HeyPuter/everything` commit `29453aee8ca22aa6128d7eb7a5e91353de000631`. Forks and community-maintained releases are encouraged.

## Project Pipeline
1. **`builder/`** — Builds portable web frontends (`dist/` + `caddy.exe` + `Caddyfile` + `.bat` launcher) from a local `HeyPuter/everything` ZIP or folder.
2. **`app-factory/`** — Packages each app's `dist/` + `app.json` into a standalone Windows `.exe` installer via PyInstaller, psutil, Caddy, and Inno Setup 6.
3. **`Packaging/`** — Compiles the single-file `HeyMyComputer.exe` hub embedding any or all cataloged installers.

## Compliance Rules for Any PR or Fork
- **Check upstream licenses:** Never assume every app is MIT. Check `src/<app>/LICENSE` (15 apps in `HeyPuter/everything` are **AGPL-3.0**, including `email` and `notes` which are not in `v1.0.1`).
- **Record the upstream commit SHA:** When building future releases from Git, record `git rev-parse HEAD` in `THIRD_PARTY_LICENSES.md` and the release notes for AGPL-3.0 Corresponding Source compliance.
- **Respect trademarks:** Use commercial product names strictly in plain text for identification and category comparison ("open-source alternative to X"). Do **not** commit trademarked logos, brand-clone icons, or misleading claims.
- **No pre-built `.exe` binaries in Git:** Publish compiled installers only via GitHub Releases with SHA-256 checksums.
