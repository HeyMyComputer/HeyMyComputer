# Changelog

All notable changes to this project will be documented in this file.

## [1.0.1] - 2026-12-31
### Added & Fixed
- Rebuilt `HeyMyComputer.exe` cleanly via GitHub Actions (`windows-latest`) from pinned `HeyPuter/everything` commit `29453aee8ca22aa6128d7eb7a5e91353de000631` (SHA-256: `0E7710DA7CE384D2B1604262A7C1B8E6C07985F8590E990F60088C8738219C60`).
- Added all 68 missing per-app third-party license/notice/dictionary/font OFL files (76 total in `LICENSES/third_party/` and `Packaging/licenses/third_party/`), plus full tooling license texts (`PyYAML`, `Pillow`, `PyInstaller`, `Inno Setup 6`).
- Updated `builder/` and `app-factory/` to bundle `{app}\licenses\`, Caddy Apache-2.0 text, psutil BSD-3-Clause text, modification notices, and upstream commit SHA in every package/installer.
- Updated `Packaging/heymycomputer.py`, `docs/`, `README.md`, and `THIRD_PARTY_LICENSES.md` for LGPL-2.1-only (`parametric`), MPL-2.0 (`vector-studio`), and CC BY-SA 3.0 (`chess` pieces).

## [1.0.0] - 2026-12-23
### Added
- Initial self-contained Windows installer hub (`HeyMyComputer.exe`) bundling 32 offline-capable apps from `HeyPuter/everything` (built from an unpinned snapshot on or before 2026-12-23).
- `builder/` standalone local frontend builder producing `dist/` + `caddy.exe` + `Caddyfile` + `.bat` launcher bundles (replaces Google Colab workflow).
- `app-factory/` PyInstaller + psutil + Caddy + Inno Setup 6 Windows installer pipeline with local file-open helper (`open_with.html` / `open_helper.js`).
- `Packaging/` single-window Tkinter hub with search, category filters, license badges, disclaimers, and on-demand installer extraction.
- Full license texts in `LICENSES/` and compliance audit in `THIRD_PARTY_LICENSES.md`.
