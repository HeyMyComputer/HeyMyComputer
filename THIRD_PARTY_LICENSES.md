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
| **PyYAML** | Build-time dependency (`builder/`) — https://github.com/yaml/pyyaml | MIT License | [LICENSES/MIT-PyYAML.txt](LICENSES/MIT-PyYAML.txt) |
| **PyInstaller** | Build-time packager — https://github.com/pyinstaller/pyinstaller | GPL-2.0 with bootloader exception | [LICENSES/GPL-2.0-PyInstaller.txt](LICENSES/GPL-2.0-PyInstaller.txt) |
| **Inno Setup 6** | Installer compiler — https://jrsoftware.org/isinfo.php | Inno Setup License | [LICENSES/Inno-Setup-License.txt](LICENSES/Inno-Setup-License.txt) |
| **Pillow** | Icon rendering (`Packaging/`) | HPND License | [LICENSES/HPND-Pillow.txt](LICENSES/HPND-Pillow.txt) |

---

## 2. Per-Application License Matrix (`HeyPuter/everything`)

Applications with their own `src/<app>/LICENSE` file found during repository scan:

| Upstream Path | License | Notes |
|---|---|---|
| `src/3d` | **AGPL-3.0** | Has `THIRD_PARTY_NOTICES.md` & `public/licenses/` (mirrored in `LICENSES/third_party/`) |
| `src/audio-studio` | **AGPL-3.0** | Has `public/third-party/lucide-LICENSE.txt` (ISC) |
| `src/building-design` | **AGPL-3.0** | Separate `LICENSE` |
| `src/cad` | **AGPL-3.0** | Separate `LICENSE` |
| `src/circuits` | **AGPL-3.0** | Separate `LICENSE` |
| `src/contacts` | **MIT** | `Copyright (c) 2026 Puter Technologies Inc.` |
| `src/email` | **AGPL-3.0** | Separate `LICENSE` (not in current hub bundle) |
| `src/notes` | **AGPL-3.0** | Separate `LICENSE` (not in current hub bundle) |
| `src/parametric` | **AGPL-3.0** | `Copyright (c) 2026 Parametric contributors` + `THIRD_PARTY_NOTICES.txt`. Includes `replicad-opencascadejs` (**LGPL-2.1-only**), shipped as a separate replaceable `.wasm` file. |
| `src/pdf` | **AGPL-3.0** | Has `public/THIRD_PARTY_NOTICES.txt` & Liberation Sans (**GPL-2.0 w/ font exception**) |
| `src/photo-studio` | **AGPL-3.0** | Has `public/THIRD_PARTY_NOTICES.txt`, SCOWL dictionary & SIL OFL 1.1 fonts |
| `src/presentation` | **AGPL-3.0** | Has `public/THIRD_PARTY_NOTICES.txt`, `lib/pptx` & `lib/pptx-preview` licenses |
| `src/spreadsheet` | **AGPL-3.0** | Includes SheetJS & Apache POI (**Apache-2.0**), Unicode-3.0, Lucide (ISC), MIT, SCOWL & font licenses |
| `src/vector-studio` | **AGPL-3.0** | Includes French Hunspell dictionary (**MPL-2.0**, Grammalecte v7.5) & English SCOWL dictionaries |
| `src/video-studio` | **AGPL-3.0** | Separate `LICENSE` |
| `src/whiteboard` | **AGPL-3.0** | Has `THIRD_PARTY_NOTICES.md` |

All other applications in `HeyPuter/everything` without a separate `src/<app>/LICENSE` file are covered by the root **MIT License**, subject to any third-party libraries or assets included within each app:
- **`src/chess`:** Application code is **MIT**; the bundled "Cburnett" chess piece images by Colin M.L. Burnett are licensed under **CC BY-SA 3.0** (`LICENSES/third_party/chess-LICENSE.txt`).
- **`src/documents`:** Includes WordNet 3.1, SCOWL, OpenType.js (MIT), and SIL OFL 1.1 fonts (`LICENSES/third_party/documents-*.txt`).
- **`src/music-studio`:** Includes Lucide icons (ISC, `LICENSES/third_party/music-studio-lucide-LICENSE.txt`).

---

## 3. Disclosure of Modifications (AGPL-3.0 Compliance)

When `app-factory/tools/build_app.py` builds a Windows installer from a `dist/` folder:
1. It stages a copy of `dist/` (the original is never altered).
2. It injects `app-factory/tools/open_with.html` (which carries a dated modification comment) into the staged `index.html` before `</body>` so files passed via Windows double-click / "Open with" are fetched from `/__opened/<name>`.
3. If an app's `app.json` defines `patches`, it applies those text replacements (including `app-factory/tools/open_helper.js`) to the staged JS bundle.
4. It bundles a `licenses/` folder (app license, third-party notices, Caddy Apache-2.0, psutil BSD-3-Clause, and `BUILD-INFO.txt` with modification notice and upstream commit SHA) into `{app}\licenses\`.
5. It bundles a local `Caddyfile` (binding `127.0.0.1:<port>`), `caddy.exe` (renamed to `<id>-server.exe`), and `app-factory/tools/launcher.py` into a Windows executable via PyInstaller and packages it with Inno Setup 6.

### Upstream Source Snapshot Note

- **`v1.0.1` (pinned rebuild):** Built cleanly via GitHub Actions (`windows-latest`) from [`HeyPuter/everything`](https://github.com/HeyPuter/everything) commit **`29453aee8ca22aa6128d7eb7a5e91353de000631`** (`2026-12-17`).
- **`v1.0.0` (superseded historical build):** Built on or before December 23, 2026 from an unpinned local snapshot; its exact upstream commit SHA was not recorded at build time.

---

## 4. Bundled Third-Party Notice Files in `LICENSES/third_party/`

`LICENSES/third_party/` (mirrored identically in `Packaging/licenses/third_party/` and surfaced in the hub's **Third-Party Notices** tab) contains all **76** license, notice, dictionary, vendor, and font OFL files collected from the 32 cataloged apps in `HeyPuter/everything` @ `29453aee8ca22aa6128d7eb7a5e91353de000631`, including:

- `3d-*` (Three.js, Rapier3D, OpenType.js, xatlas-web, fzstd, Fontsource OFL, `THIRD_PARTY_NOTICES.md`)
- `audio-studio-lucide-LICENSE.txt` & `music-studio-lucide-LICENSE.txt` (ISC)
- `chess-LICENSE.txt` (**CC BY-SA 3.0** — Cburnett chess pieces)
- `documents-*` (WordNet 3.1, SCOWL, OpenType.js, 11 SIL OFL 1.1 font licenses, `THIRD_PARTY.txt`)
- `parametric-*` (`LICENSE`, `THIRD_PARTY_NOTICES.txt`, `replicad-opencascadejs-LICENSE.txt` **LGPL-2.1-only**, and 10 other component licenses)
- `pdf-*` (`THIRD_PARTY_NOTICES.txt`, `ENGINE_AND_LICENSES.md`, Liberation Fonts **GPL-2.0 w/ font exception**, fontkit, 3 OFL licenses)
- `photo-studio-*` (`THIRD_PARTY_NOTICES.txt`, `third-party.md`, SCOWL, 5 OFL licenses)
- `presentation-*` (`THIRD_PARTY_NOTICES.txt`, `pptx`, `pptx-preview`, SCOWL)
- `spreadsheet-*` (SheetJS **Apache-2.0**, Apache POI **Apache-2.0**, Unicode-3.0, DOTNET, Lucide, Noble Hashes, SCOWL, XMLDOM, Caladea/Carlito/OpenSans fonts)
- `vector-studio-*` (`fr-FR-LICENSE.txt` **MPL-2.0**, `en-GB-LICENSE.txt`, `en-US-LICENSE.txt`)
- `whiteboard-THIRD_PARTY_NOTICES.md`

Full texts for HeyMyComputer (`MIT-HeyMyComputer.txt`, `NOTICE-HeyMyComputer.txt`) and tooling (`Apache-2.0-Caddy.txt`, `BSD-3-Clause-psutil.txt`, `MIT-PyYAML.txt`, `HPND-Pillow.txt`, `GPL-2.0-PyInstaller.txt`, `Inno-Setup-License.txt`) are located in `LICENSES/` and `Packaging/licenses/`.
