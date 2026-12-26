# Third-Party Licenses & Compliance Audit

This repository packages build scripts and a launcher UI for creating local Windows installers from the open-source [`HeyPuter/everything`](https://github.com/HeyPuter/everything) monorepo. **No pre-built `.exe` installers are included in this repository.**

> **Important License Finding:** Although the root `LICENSE` of `HeyPuter/everything` is **MIT**, individual applications inside `src/` carry their own **`LICENSE`** files. **15 applications are licensed under the GNU Affero General Public License v3.0 (AGPL-3.0)**, not MIT.

---

## 1. Core Upstream & Tooling Licenses

| Component | Version / Source | License | Full Text |
|---|---|---|---|
| `HeyPuter/everything` (root repository) | https://github.com/HeyPuter/everything | MIT (`Copyright (c) 2026 Puter Technologies Inc.`) | [LICENSES/MIT-HeyPuter-Everything.txt](LICENSES/MIT-HeyPuter-Everything.txt) |
| Per-app copyleft apps (see table below) | `src/<app>/LICENSE` | GNU AGPL v3.0 | [LICENSES/AGPL-3.0.txt](LICENSES/AGPL-3.0.txt) |
| `src/parametric` | `src/parametric/LICENSE` | GNU AGPL v3.0 (`Copyright (c) 2026 Parametric contributors`) | [LICENSES/third_party/parametric-LICENSE.txt](LICENSES/third_party/parametric-LICENSE.txt) |
| **Caddy** (`caddy.exe`) | v2.11.9 — https://github.com/caddyserver/caddy | Apache License 2.0 | [LICENSES/Apache-2.0-Caddy.txt](LICENSES/Apache-2.0-Caddy.txt) |
| **psutil** | Python dependency — https://github.com/giampaolo/psutil | BSD 3-Clause | [LICENSES/BSD-3-Clause-psutil.txt](LICENSES/BSD-3-Clause-psutil.txt) |
| **PyYAML** | Build-time dependency (`builder/`) — https://github.com/yaml/pyyaml | MIT License | https://github.com/yaml/pyyaml/blob/main/LICENSE |
| **PyInstaller** | Build-time packager — https://github.com/pyinstaller/pyinstaller | GPL-2.0 with bootloader exception | https://pyinstaller.org/en/stable/license.html |
| **Inno Setup 6** | Installer compiler — https://jrsoftware.org/isinfo.php | Inno Setup License | https://jrsoftware.org/files/is/license.txt |
| **Pillow** | Optional icon rendering (`Packaging/`) | HPND License | https://github.com/python-pillow/Pillow |

---

## 2. Per-Application License Matrix (`HeyPuter/everything`)

Applications with their own `src/<app>/LICENSE` file found during repository scan:

| Upstream Path | License | Notes |
|---|---|---|
| `src/3d` | **AGPL-3.0** | Has `THIRD_PARTY_NOTICES.md` & `public/licenses/` |
| `src/audio-studio` | **AGPL-3.0** | Has `public/third-party/lucide-LICENSE.txt` |
| `src/building-design` | **AGPL-3.0** | Separate `LICENSE` |
| `src/cad` | **AGPL-3.0** | Separate `LICENSE` |
| `src/circuits` | **AGPL-3.0** | Separate `LICENSE` |
| `src/contacts` | **MIT** | `Copyright (c) 2026 Puter Technologies Inc.` |
| `src/email` | **AGPL-3.0** | Separate `LICENSE` (not in current Built exe files) |
| `src/notes` | **AGPL-3.0** | Separate `LICENSE` (not in current Built exe files) |
| `src/parametric` | **AGPL-3.0** | `Copyright (c) 2026 Parametric contributors` + `THIRD_PARTY_NOTICES.txt` |
| `src/pdf` | **AGPL-3.0** | Has `public/THIRD_PARTY_NOTICES.txt` & `vendor/liberation-fonts/LICENSE_LIBERATION` |
| `src/photo-studio` | **AGPL-3.0** | Has `public/THIRD_PARTY_NOTICES.txt` & `dictionaries/SCOWL-LICENSE.txt` |
| `src/presentation` | **AGPL-3.0** | Has `public/THIRD_PARTY_NOTICES.txt` & `public/licenses/Apache-2.0.txt` |
| `src/spreadsheet` | **AGPL-3.0** | Has font & vendor license files under `public/fonts/` and `src/vendor/` |
| `src/vector-studio` | **AGPL-3.0** | Has dictionary license files under `public/dictionaries/` |
| `src/video-studio` | **AGPL-3.0** | Separate `LICENSE` |
| `src/whiteboard` | **AGPL-3.0** | Has `THIRD_PARTY_NOTICES.md` |

All other applications in `HeyPuter/everything` without a separate `src/<app>/LICENSE` file are covered by the root **MIT License**, subject to any third-party libraries or assets included within each app (for example, `src/documents/public/licenses/THIRD_PARTY.txt`, `src/chess/public/pieces/LICENSE.txt`, `src/music-studio/public/third-party/lucide-LICENSE.txt`).

---

## 3. Disclosure of Modifications (AGPL-3.0 Compliance)

When `app-factory/tools/build_app.py` builds a Windows installer from a `dist/` folder:
1. It stages a copy of `dist/` (the original is never altered).
2. It injects `app-factory/tools/open_with.html` into the staged `index.html` before `</body>` so files passed via Windows double-click / "Open with" are fetched from `/__opened/<name>`.
3. If an app's `app.json` defines `patches`, it applies those text replacements (including `app-factory/tools/open_helper.js`) to the staged JS bundle.
4. It bundles a local `Caddyfile` (binding `127.0.0.1:<port>`), `caddy.exe` (renamed to `<id>-server.exe`), and `app-factory/tools/launcher.py` into a Windows executable via PyInstaller and packages it with Inno Setup 6.

### Upstream Source Snapshot Note (`v1.0.0`)

The `v1.0.0` release (`HeyMyComputer.exe`, published December 23, 2026) was built from a local snapshot of [`HeyPuter/everything`](https://github.com/HeyPuter/everything) downloaded on or before **December 23, 2026**. The exact upstream commit SHA was not recorded at build time.

- Upstream repository: https://github.com/HeyPuter/everything
- Upstream commit history up to release date: https://github.com/HeyPuter/everything/commits/main?until=2026-12-24

If you redistribute compiled installers for any **AGPL-3.0** application (including the 13 bundled in `v1.0.0`, or `email`/`notes` if packaged later), you must:
- Include the full **AGPL-3.0** license text and preserve all copyright & third-party notices.
- Keep a clear record of modifications (such as this file and the `app-factory/` build scripts).
- Record and publish the exact upstream commit SHA (`git rev-parse HEAD`) alongside your build scripts and patches so recipients have exact Corresponding Source.
- Note any third-party binaries such as `caddy.exe` (Apache-2.0) and include their license texts.

---

## 4. Bundled Third-Party Notice Files in `LICENSES/third_party/`

- `3d-THIRD_PARTY_NOTICES.md`
- `documents-THIRD_PARTY.txt`
- `parametric-LICENSE.txt`
- `parametric-THIRD_PARTY_NOTICES.txt`
- `pdf-THIRD_PARTY_NOTICES.txt`
- `photo-studio-THIRD_PARTY_NOTICES.txt`
- `presentation-THIRD_PARTY_NOTICES.txt`
- `whiteboard-THIRD_PARTY_NOTICES.md`

For full per-package licenses inside each app (e.g., fonts, Hunspell dictionaries, PDF.js, OpenCascade, Three.js), inspect the corresponding `src/<app>/` directory in [`HeyPuter/everything`](https://github.com/HeyPuter/everything).
