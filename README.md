# HeyMyComputer

Build pipeline and Windows installer hub for running **32 applications** from the open-source [`HeyPuter/everything`](https://github.com/HeyPuter/everything) repository locally on Windows.

> **No pre-built `.exe` binaries are committed to Git.** Download the compiled self-contained `HeyMyComputer.exe` from the **GitHub Releases** page, or build it yourself from source using the steps below.

---

## Download (End Users)

1. Go to the **Releases** section of this repository.
2. Download `HeyMyComputer.exe` (single self-contained executable containing all 32 app installers).
3. Launch `HeyMyComputer.exe` *(cold startup takes ~15 seconds while the single-file archive initializes)*.
4. Review the **Disclaimers & Open-Source Licenses**, click **I Understand & Continue**, and click any app icon to install it.

> **Note:** Microsoft Edge or Google Chrome is required on Windows to run the installed apps. No cloud backend services are bundled; features that rely on Puter login, cloud storage, remote APIs, or online play may still require internet access.

---

## Disclaimers

- **Independent project:** Not affiliated with, endorsed by, or sponsored by Puter Technologies Inc. or any commercial software vendor referenced in app descriptions. All trademarks belong to their respective owners.
- **Provided "AS IS":** No warranty of any kind, express or implied. Use at your own risk.
- **Offline limitations:** Each installer bundles a static frontend served locally on `127.0.0.1` via Caddy and opened in Edge/Chrome app mode.

---

## Repository Structure

```text
builder/
    Standalone local Python builder (no Google Colab or Drive required).
    Turns a local HeyPuter/everything ZIP or folder into Windows portable
    ZIPs (dist/ + caddy.exe + Caddyfile + .bat launcher).

app-factory/
    Turns each app's dist/ folder + app.json into a standalone Windows
    installer using PyInstaller, psutil, Caddy, and Inno Setup 6.
    (Note: caddy.exe is NOT committed — download it yourself below.)

Packaging/
    Python/Tkinter desktop hub (HeyMyComputer.exe) that embeds all 32
    installers inside a single executable with clickable icons, short
    descriptions, license badges, disclaimers, and full license texts.

LICENSES/
    Full license texts (MIT, AGPL-3.0, Apache-2.0, BSD-3-Clause) and key
    per-app third-party notices from HeyPuter/everything.

THIRD_PARTY_LICENSES.md
    Complete license audit across HeyPuter/everything and build tools.
```

---

## Build From Source (Developers)

### Step 1 — Build portable web frontends (`builder/`)

Requires Python 3.10+, Node.js 22+, and a local copy or ZIP of [`HeyPuter/everything`](https://github.com/HeyPuter/everything):

```bat
cd builder
pip install -r requirements.txt
python build_portable_frontends.py --repo-zip path\to\everything-main.zip --apps vector-studio pdf
```

Use `--list` to see all apps in `amplify.yml`, `--repo-dir` for an already-cloned folder, or `--all` to build everything. See [`builder/README.md`](builder/README.md).

### Step 2 — Create Windows `.exe` installers (`app-factory/`)

1. Install Python 3.10+ and run `pip install -r app-factory/requirements.txt`.
2. Install **Inno Setup 6**: https://jrsoftware.org/isdl.php
3. Download official **Caddy for Windows amd64** (`caddy.exe`) from https://github.com/caddyserver/caddy/releases and place it at `app-factory/tools/caddy.exe`.
4. Copy each app's built `dist/` folder into `app-factory/apps/<app-id>/dist/` along with `app.json` (and optional `icon.ico`).
5. Run `app-factory/build_one.bat <app-id>` or `app-factory/build_all.bat`. Finished installers appear in `app-factory/release/`.

See [`app-factory/README.md`](app-factory/README.md) for details on file associations, `patches`, and troubleshooting.

### Step 3 — Compile the Self-Contained `HeyMyComputer.exe` Hub (`Packaging/`)

```bat
cd Packaging
pip install -r requirements.txt
python build_heymycomputer.py
```

This compiles `Packaging/dist/HeyMyComputer.exe` and embeds every cataloged `.exe` installer from `../Built exe files/` (32 apps; non-catalog placeholders are skipped automatically) as an uncompressed (`ZIP_STORED`) overlay. Clicking any app icon extracts and launches only that installer on demand. Use `--no-bundle-installers` to build a thin launcher instead.

---

## Licensing

- The build scripts, launcher, and packaging UI in this repository are licensed under the **MIT License** — see [`LICENSE`](LICENSE).
- Upstream `HeyPuter/everything` applications use **mixed licenses**: the root repo is **MIT**, while **15 individual apps are licensed under AGPL-3.0** (13 of which are included in `HeyMyComputer.exe`: 3D Studio, Audio Studio, Building Design, CAD, Circuits, Parametric, PDF, Photo Studio, Presentation, Spreadsheet, Vector Studio, Video Studio, and Whiteboard; `email` and `notes` are also AGPL-3.0 upstream).
- **Caddy** is licensed under **Apache-2.0**. **psutil** is licensed under **BSD-3-Clause**.

See [`THIRD_PARTY_LICENSES.md`](THIRD_PARTY_LICENSES.md) for the complete license matrix, modification disclosures, and AGPL-3.0 compliance notes before distributing compiled installers.

---

# Final Notes

- This repository will not be maintained.

- We are thankful and grateful for the Puter/HeyPuter development team for their efforts and for open-sourcing their code. We extend our thanks and gratefulness to all the open-source community for all their efforts and time spent developping open source tools.

- This repository was not developped by professional software developpers. This repository may have parts that are not developped/organized on a professional level. 

- The goal is to help average computer users (aka people who like to use .exe installers instead of building solutions from scratch or code) have access to free softwares that work locally and offline.

- The softwares included run with a very decent speed even on older devices and in principle they should work on Windows 10 and 11. We hope this will help people who are on a tight budget have access to good softwares without having to purchase new devices. We believe that making efficient softwares is one of the most efficient ways to reduce electronic waste and solve the shortage crisis the tech industry is facing.

- We count on the community for future releases.

- Finally, Merry Christmas everyone!
