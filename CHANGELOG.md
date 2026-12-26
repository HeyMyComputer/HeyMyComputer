# Changelog

All notable changes to this project will be documented in this file.

## [1.0.0] - 2026-12-23
### Added
- Initial self-contained Windows installer hub (`HeyMyComputer.exe`) bundling 32 offline-capable apps from `HeyPuter/everything` (built from an unpinned snapshot on or before 2026-12-23).
- `builder/` standalone local frontend builder producing `dist/` + `caddy.exe` + `Caddyfile` + `.bat` launcher bundles (replaces Google Colab workflow).
- `app-factory/` PyInstaller + psutil + Caddy + Inno Setup 6 Windows installer pipeline with local file-open helper (`open_with.html` / `open_helper.js`).
- `Packaging/` single-window Tkinter hub with search, category filters, license badges, disclaimers, and on-demand installer extraction.
- Full license texts in `LICENSES/` and compliance audit in `THIRD_PARTY_LICENSES.md`.
