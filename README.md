<div align="center">

# HeyMyComputer — Local Windows Build Pipeline & Installer Hub for `HeyPuter/everything`

**Turn any or all web apps from [`HeyPuter/everything`](https://github.com/HeyPuter/everything) into portable Windows packages (`dist/` + `caddy.exe` + `Caddyfile` + `.bat`), standalone `.exe` installers, and a single self-contained hub (`HeyMyComputer.exe`).**

[![Latest Release](https://img.shields.io/github/v/release/HeyMyComputer/HeyMyComputer?label=Download%20v1.0.0%20(32%20Apps)&color=2563eb)](https://github.com/HeyMyComputer/HeyMyComputer/releases/latest)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%7C%2011-0078D4)](https://github.com/HeyMyComputer/HeyMyComputer/releases/latest)
[![Build Scripts](https://img.shields.io/badge/Build%20Scripts-MIT-green)](LICENSE)
[![Upstream](https://img.shields.io/badge/Upstream-HeyPuter%2Feverything-black)](https://github.com/HeyPuter/everything)

[**How It Works**](#how-the-3-stage-pipeline-works) · [**Build From Source**](#build-from-source-developers) · [**Download v1.0.0 (32 Apps)**](#download-pre-built-v100-hub-end-users) · [**Included Apps**](#apps-included-in-v100-32) · [**FAQ**](#frequently-asked-questions) · [**Licensing**](#licensing--compliance)

</div>

<!-- Uncomment after uploading screenshots to assets/:
![HeyMyComputer desktop hub displaying 32 offline Windows applications built from HeyPuter/everything](assets/heymycomputer-windows-app-hub.png)
-->

---

## How the 3-Stage Pipeline Works

`HeyMyComputer` is built so you can package **one app, a custom selection, or the full suite** from `HeyPuter/everything` for local, offline-first use on Windows 10 and 11 — with no Google Colab or Google Drive required:

```text
HeyPuter/everything (local ZIP or folder)
        │
        ▼  Stage 1: builder/
Portable Windows ZIP per app
(dist/ + caddy.exe + Caddyfile + Start <App>.bat + README-Windows.txt)
        │
        ▼  Stage 2: app-factory/
Standalone Windows .exe installer per app
(PyInstaller + psutil + Caddy + Inno Setup 6 + local "Open with" helper)
        │
        ▼  Stage 3: Packaging/
Single self-contained hub executable (HeyMyComputer.exe)
(Tkinter UI + uncompressed ZIP_STORED overlay extracting one installer on demand)
```

> **No pre-built `.exe` binaries are committed to Git.** The compiled `v1.0.0` `HeyMyComputer.exe` (bundling 32 apps) is published in [**GitHub Releases**](https://github.com/HeyMyComputer/HeyMyComputer/releases/latest).

> **Independent Project & Trademark Notice:** HeyMyComputer is an independent open-source packaging project and is **not** affiliated with, endorsed by, or sponsored by Puter Technologies Inc. or any commercial software vendor referenced below. Commercial product names are used strictly in plain text for identification and category comparison (nominative fair use). All trademarks belong to their respective owners.

---

## Build From Source (Developers)

### Stage 1 — Build portable `.bat` + `dist/` + `Caddyfile` + `caddy.exe` bundles (`builder/`)
Requires **Python 3.10+**, **Node.js 22+**, and a local copy or ZIP of [`HeyPuter/everything`](https://github.com/HeyPuter/everything):

```bat
cd builder
pip install -r requirements.txt
python build_portable_frontends.py --repo-zip path\to\everything-main.zip --list
python build_portable_frontends.py --repo-zip path\to\everything-main.zip --apps vector-studio pdf
```
Use `--repo-dir` for a cloned folder or `--all` to build every app discovered in `amplify.yml`. Each output is a `<slug>-windows-portable.zip` containing `dist/`, `caddy.exe`, `Caddyfile`, `Start <App>.bat`, and `README-Windows.txt`. See [`builder/README.md`](builder/README.md).

*(AGPL-3.0 tip: if building from a Git clone for redistribution, record `git rev-parse HEAD` alongside your release notes.)*

### Stage 2 — Turn any or all apps into standalone Windows `.exe` installers (`app-factory/`)
1. Install Python 3.10+ and run `pip install -r app-factory/requirements.txt` (`pyinstaller`, `psutil`).
2. Install [**Inno Setup 6**](https://jrsoftware.org/isdl.php).
3. Download official **Caddy for Windows amd64** (`caddy.exe`) from [caddyserver/caddy/releases](https://github.com/caddyserver/caddy/releases) and place it at `app-factory/tools/caddy.exe`.
4. Copy each app's built `dist/` folder into `app-factory/apps/<app-id>/dist/` along with `app.json` (and optional `icon.ico` — 52 icons are ready in `app-factory/apps/0- Icons for build/`).
5. Run `app-factory/build_one.bat <app-id>` or `app-factory/build_all.bat`. Finished installers appear in `app-factory/release/`.

See [`app-factory/README.md`](app-factory/README.md) for file associations, `patches`, local `open_with.html` / `open_helper.js` injection, Job Object cleanup, and troubleshooting.

### Stage 3 — Package installers into one self-contained `HeyMyComputer.exe` hub (`Packaging/`)
```bat
cd Packaging
pip install -r requirements.txt
python build_heymycomputer.py
```
Compiles `Packaging/dist/HeyMyComputer.exe` and embeds every cataloged `.exe` installer from `../Built exe files/` as an uncompressed (`ZIP_STORED`) overlay. Clicking any icon extracts and launches only that installer on demand. Use `--no-bundle-installers` to build a thin launcher instead. See [`Packaging/README.md`](Packaging/README.md).

---

## Download Pre-Built `v1.0.0` Hub (End Users)

1. Go to [**Releases → v1.0.0**](https://github.com/HeyMyComputer/HeyMyComputer/releases/latest) and download **`HeyMyComputer.exe`**.
2. *(Recommended)* Verify the SHA-256 checksum:
   ```powershell
   Get-FileHash .\HeyMyComputer.exe -Algorithm SHA256
   ```
   Expected hash: `7C9443B92309791C49EB4625EE190F0112411FA7CD214CD5B3C074ED47B28F25`
3. Launch `HeyMyComputer.exe` *(cold startup takes ~15 seconds while the single-file archive initializes)*.
4. Review **Disclaimers & Open-Source Licenses**, click **I Understand & Continue**, and click any app icon to install it.

**System Requirements:** Windows 10 or Windows 11 (64-bit) and Microsoft Edge or Google Chrome (used in app mode). No cloud backend services are bundled; features requiring Puter login, cloud storage, remote APIs, or online play may still require internet access.

---

## Apps Included in `v1.0.0` (32)

### Office & Document Suite
| App | Description & Common Commercial Alternatives* | License |
|---|---|---|
| **Documents** | Word processor and rich document editor — *open-source alternative to Microsoft Word, Google Docs, and Apple Pages* | MIT |
| **PDF** | View, annotate, and edit PDF files offline — *open-source alternative to Adobe Acrobat and PDF Expert* | AGPL-3.0 |
| **Presentation** | Slide deck designer and presenter — *open-source alternative to Microsoft PowerPoint, Google Slides, and Apple Keynote* | AGPL-3.0 |
| **Spreadsheet** | Spreadsheets, formulas, and charts — *open-source alternative to Microsoft Excel, Google Sheets, and Apple Numbers* | AGPL-3.0 |
| **Whiteboard** | Infinite canvas for diagrams and brainstorming — *open-source alternative to Miro, Microsoft Whiteboard, and FigJam* | AGPL-3.0 |

### Creative & Media Studios
| App | Description & Common Commercial Alternatives* | License |
|---|---|---|
| **3D Studio** | 3D modeling and scene studio — *open-source alternative to Autodesk Maya and SketchUp* | AGPL-3.0 |
| **Audio Studio** | Waveform audio editor and studio — *open-source alternative to Adobe Audition and Sound Forge* | AGPL-3.0 |
| **Music Studio** | Digital audio workstation (DAW) — *open-source alternative to FL Studio, Ableton Live, and Logic Pro* | MIT |
| **Photo Studio** | Raster image and photo editor — *open-source alternative to Adobe Photoshop and Pixelmator* | AGPL-3.0 |
| **Vector Studio** | Vector graphics and illustration tool — *open-source alternative to Adobe Illustrator, CorelDRAW, and Affinity Designer* | AGPL-3.0 |
| **Video Studio** | Timeline video editor — *open-source alternative to CapCut, Adobe Premiere Pro, Final Cut Pro, and DaVinci Resolve* | AGPL-3.0 |

### Engineering & CAD
| App | Description & Common Commercial Alternatives* | License |
|---|---|---|
| **Building Design** | Architectural and BIM design tool — *open-source alternative to Autodesk Revit, ArchiCAD, and Vectorworks* | AGPL-3.0 |
| **CAD** | 2D/3D computer-aided drafting — *open-source alternative to AutoCAD, DraftSight, and BricsCAD* | AGPL-3.0 |
| **Circuits** | Schematic and PCB circuit design — *open-source alternative to Altium Designer, Eagle, and OrCAD* | AGPL-3.0 |
| **Parametric** | Parametric 3D solid modeling — *open-source alternative to SolidWorks, Autodesk Fusion, and Inventor* | AGPL-3.0 |

### Business & Productivity
| App | Description & Common Commercial Alternatives* | License |
|---|---|---|
| **Accounting** | Bookkeeping and accounting workspace — *open-source alternative to QuickBooks Online, Xero, and Wave* | MIT |
| **Cap Table** | Equity and ownership ledger management — *open-source alternative to Carta and Pulley* | MIT |
| **Childcare** | Childcare operations and attendance tracker — *open-source alternative to brightwheel, Procare, and HiMama* | MIT |
| **Contracts** | Contract repository and lifecycle tracking — *open-source alternative to ContractSafe and Juro* | MIT |
| **CRM** | Customer relationship management and pipelines — *open-source alternative to Salesforce, HubSpot, and Pipedrive* | MIT |
| **Expense** | Expense reporting and receipt tracking — *open-source alternative to Expensify, SAP Concur, and Zoho Expense* | MIT |
| **Field Service** | Scheduling and job dispatch for field teams — *open-source alternative to Jobber, Housecall Pro, and ServiceTitan* | MIT |
| **Fleet** | Vehicle fleet and maintenance management — *open-source alternative to Fleetio, Samsara, and Whip Around* | MIT |
| **Invoicing** | Client billing and invoice generator — *open-source alternative to FreshBooks, Zoho Invoice, and Wave* | MIT |
| **Legal** | Legal matter and practice management — *open-source alternative to Clio, MyCase, and PracticePanther* | MIT |
| **Property Management** | Rental and tenant management suite — *open-source alternative to Buildium, AppFolio, and Rent Manager* | MIT |
| **Time Tracking** | Track billable hours and project time — *open-source alternative to Toggl Track, Harvest, and Clockify* | MIT |

### Classic Offline Games
| App | Description | License |
|---|---|---|
| **Backgammon** | Play backgammon against the computer or a friend, locally or online | MIT |
| **Checkers** | American checkers against the computer or a friend | MIT |
| **Chess** | Play chess against the computer or a friend, with clocks and optional online play | MIT |
| **Solitaire** | Klondike (draw 1 or 3, Vegas scoring) and Spider solitaire, with optional cloud saves | MIT |
| **Sudoku** | Four difficulty levels, daily puzzles, and hints that explain the logic | MIT |

*\*Commercial names are listed solely to help users identify each app's general software category. HeyMyComputer is not affiliated with any of those vendors, and feature parity is not implied.*

---

## Frequently Asked Questions

<details>
<summary><b>Can I build only 1 or 2 apps instead of all 32?</b></summary>
<p>Yes. Pass <code>--apps &lt;slug&gt;</code> to <code>builder/build_portable_frontends.py</code>, run <code>app-factory/build_one.bat &lt;app-id&gt;</code> for a standalone installer, or run <code>Packaging/build_heymycomputer.py</code> with only your chosen installers in <code>Built exe files/</code>.</p>
</details>

<details>
<summary><b>Do the bundled apps work completely offline?</b></summary>
<p>Static frontends run locally on <code>127.0.0.1</code> via Caddy. No cloud backend services are bundled, so features relying on Puter login, cloud storage, remote APIs, or online multiplayer may still require internet access.</p>
</details>

<details>
<summary><b>Why is HeyMyComputer.exe ~845 MB and why does antivirus sometimes warn?</b></summary>
<p>It embeds 32 standalone LZMA2-compressed installers inside one unsigned PyInstaller archive. Unsigned PyInstaller binaries occasionally trigger false-positive warnings — always verify the SHA-256 hash or build from source.</p>
</details>

<details>
<summary><b>Is this project actively maintained?</b></summary>
<p>The <code>v1.0.0</code> release is published as a standalone snapshot (December 2026) and is not actively maintained by the original author. Forks and community-built releases are welcome under the applicable open-source licenses.</p>
</details>

---

## Licensing & Compliance

- **Build scripts, launcher & hub UI:** **MIT License** — see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).
- **Upstream `HeyPuter/everything` apps:** Root is **MIT** (`Copyright (c) 2026 Puter Technologies Inc.`); **15 apps are AGPL-3.0** (13 in `v1.0.0`; `email` and `notes` are also AGPL-3.0 upstream if you package them later).
- **Tooling dependencies:** **Caddy v2.11.9** (Apache-2.0, downloaded at build time), **psutil** (BSD-3-Clause), **PyYAML** (MIT), **Pillow** (HPND), **PyInstaller** (GPL-2.0 w/ exception), **Inno Setup 6** (Inno Setup License).
- **Full audit & modification disclosures:** See [`THIRD_PARTY_LICENSES.md`](THIRD_PARTY_LICENSES.md) and [`LICENSES/`](LICENSES/).

---

## Disclaimers & Acknowledgments

- **Provided "AS IS":** No warranty of any kind, express or implied. Use at your own risk.
- **Acknowledgments:** Thanks to the Puter / HeyPuter development team and the open-source community for open-sourcing their work.
- **Goal:** Give everyday computer users an easy way to install free, offline-capable software on Windows 10/11 — including on older hardware to help reduce electronic waste.
