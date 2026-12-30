#!/usr/bin/env python3
"""
HeyMyComputer - Self-Contained Offline Installer Hub & License Launcher.

Features:
  * Single-window UI (never hides/withdraws the parent window, fixing the
    Windows Tkinter invisible-dialog bug).
  * First screen displays Disclaimers & full Open-Source Licenses (MIT,
    AGPL-3.0, Apache-2.0 for Caddy, BSD-3-Clause for psutil, and third-party
    notices) before entering the installer hub.
  * Supports ALL 33 installers embedded directly inside HeyMyComputer.exe as
    an appended ZIP overlay (ZIP_STORED for instant launch and fast per-app
    extraction), with automatic fallback to a sibling "Built exe files/" folder
    when running from source.
  * Click any app icon, title, or Install button to extract (if embedded) and
    launch that app's installer.
"""
import json
import os
import shutil
import subprocess
import sys
import threading
import tkinter as tk
import zipfile
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

try:
    from PIL import Image, ImageDraw, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

# ------------------------------------------------------------------ paths
FROZEN = getattr(sys, "frozen", False)
if FROZEN:
    BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    EXE_DIR = Path(sys.executable).resolve().parent
    SELF_EXE = Path(sys.executable).resolve()
else:
    BUNDLE_DIR = Path(__file__).resolve().parent
    EXE_DIR = BUNDLE_DIR
    SELF_EXE = None

CATALOG_PATH = BUNDLE_DIR / "apps_catalog.json"
ICONS_DIR = BUNDLE_DIR / "icons"
LICENSES_DIR = BUNDLE_DIR / "licenses"
THIRD_PARTY_DIR = LICENSES_DIR / "third_party"
TEMP_INSTALLERS_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "HeyMyComputer" / "temp_installers"

# ------------------------------------------------------------------ theme
BG = "#0F172A"           # slate-900
SURFACE = "#1E293B"      # slate-800
SURFACE_HOVER = "#273549"
BORDER = "#334155"       # slate-700
TEXT = "#F1F5F9"         # slate-100
MUTED = "#94A3B8"        # slate-400
ACCENT = "#38BDF8"       # sky-400
ACCENT_DARK = "#0284C7"  # sky-600
MIT_BG = "#064E3B"       # emerald-900
MIT_FG = "#6EE7B7"       # emerald-300
AGPL_BG = "#78350F"      # amber-900
AGPL_FG = "#FCD34D"      # amber-300
MISSING_FG = "#F87171"   # red-400
OK_FG = "#4ADE80"        # green-400

CATEGORIES = ["All", "Office", "Creative", "Engineering", "Business", "Productivity", "Games", "Other"]

DISCLAIMER_TEXT = """HEYMYCOMPUTER — DISCLAIMERS, LICENSING & OFFLINE USAGE NOTICE
========================================================================

1. INDEPENDENT PACKAGING — NO AFFILIATION
   HeyMyComputer is an independent packaging and launcher utility created to
   install local Windows builds derived from the open-source HeyPuter/everything
   repository (https://github.com/HeyPuter/everything). It is NOT affiliated
   with, endorsed by, or officially supported by Puter Technologies Inc., nor by
   any of the owners of commercial software mentioned in app descriptions. All
   third-party product names and trademarks belong to their respective owners.

2. NO WARRANTY — USE AT YOUR OWN RISK
   All software installers, launchers, scripts, and bundled components are
   provided "AS IS", WITHOUT WARRANTY OF ANY KIND, express or implied, including
   but not limited to the warranties of merchantability, fitness for a particular
   purpose, and non-infringement.

3. OFFLINE & RUNTIME LIMITATIONS
   Each installer packages a static frontend web build served locally via Caddy
   on 127.0.0.1 and opened in Microsoft Edge or Google Chrome app mode.
   • Microsoft Edge or Google Chrome is required on Windows to display the UI.
   • No backend cloud services are bundled. Features that rely on Puter accounts,
     cloud storage, remote APIs, or online multiplayer may still require internet
     access or may not function offline.
   • Antivirus tools may occasionally flag unsigned PyInstaller executables as
     false positives; verify checksums or build from source if unsure.

4. OPEN-SOURCE LICENSES (MIXED: MIT, AGPL-3.0, LGPL-2.1, APACHE-2.0, MPL-2.0, CC BY-SA 3.0, BSD-3-CLAUSE)
   • HeyMyComputer (build scripts, launcher & hub UI): MIT License
     Copyright (c) 2026 HeyMyComputer Contributors
   • HeyPuter/everything (root repository): MIT License
     Copyright (c) 2026 Puter Technologies Inc.
   • Per-app AGPL-3.0 applications: The following apps in this suite carry their
     own GNU Affero General Public License v3.0 (AGPL-3.0) LICENSE file:
       - 3D Studio (src/3d)
       - Audio Studio (src/audio-studio)
       - Building Design (src/building-design)
       - CAD (src/cad)
       - Circuits (src/circuits)
       - Parametric (src/parametric) — Copyright (c) 2026 Parametric contributors
         (includes replicad-opencascadejs WASM under LGPL-2.1-only, kept replaceable)
       - PDF (src/pdf) — includes Liberation Sans (GPL-2.0 w/ font exception)
       - Photo Studio (src/photo-studio)
       - Presentation (src/presentation)
       - Spreadsheet (src/spreadsheet) — includes SheetJS & Apache POI (Apache-2.0)
       - Vector Studio (src/vector-studio) — includes French Hunspell dictionary (MPL-2.0)
       - Video Studio (src/video-studio)
       - Whiteboard (src/whiteboard)
     (Additionally in upstream repo: src/email and src/notes are AGPL-3.0.)
   • Chess (src/chess): MIT code; Cburnett piece images by Colin M.L. Burnett
     are licensed under CC BY-SA 3.0 (see Third-Party Notices tab).
   • Caddy web server (caddy.exe): Apache License 2.0
     https://github.com/caddyserver/caddy
   • psutil (launcher process monitor): BSD 3-Clause License
   • Pillow (icon rendering): HPND License
   • PyYAML (builder dependency): MIT License
   • PyInstaller (executable packager): GPL-2.0 with bootloader exception
   • Inno Setup 6 (Windows installer generator): Inno Setup License
   • Bundled third-party libraries, dictionaries, and fonts carry their own
     respective licenses. Browse the full texts in the tabs above.

5. DISCLOSURE OF MODIFICATIONS & CORRESPONDING SOURCE (AGPL-3.0)
   When building individual installers from HeyPuter/everything, the App Factory
   pipeline injects a small file-open helper (open_with.html / open_helper.js)
   into staged copies of dist/index.html (and optional JS patches where
   configured in app.json) so Windows double-click / "Open with" works locally.
   Each app is served locally on a unique 127.0.0.1 port via Caddy.
   • Upstream source code:   https://github.com/HeyPuter/everything
   • Pinned upstream commit: 29453aee8ca22aa6128d7eb7a5e91353de000631 (v1.0.1+)
   • Caddy source code:      https://github.com/caddyserver/caddy
   • Build & packaging repo: https://github.com/heymycomputer/heymycomputer
"""


def find_installers_dir() -> Path:
    candidates = [
        EXE_DIR / "Built exe files",
        EXE_DIR / "installers",
        EXE_DIR.parent / "Built exe files",
        EXE_DIR.parent.parent / "Built exe files",
        Path.cwd() / "Built exe files",
    ]
    for c in candidates:
        if c.is_dir():
            return c.resolve()
    return (EXE_DIR / "Built exe files").resolve()


def scan_embedded_installers() -> set[str]:
    """Detect installer .exe files appended as a ZIP overlay inside HeyMyComputer.exe."""
    if not SELF_EXE or not SELF_EXE.is_file():
        return set()
    try:
        with zipfile.ZipFile(SELF_EXE, "r") as z:
            return {
                Path(info.filename).name
                for info in z.infolist()
                if info.filename.lower().endswith(".exe") and not info.is_dir()
            }
    except (zipfile.BadZipFile, OSError):
        return set()


def read_text_safe(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except Exception as exc:
        return f"Could not load {path.name}: {exc}"


def make_fallback_icon(label: str, size: int = 56):
    if not HAS_PIL:
        return None
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((2, 2, size - 3, size - 3), radius=12, fill="#334155", outline="#475569", width=2)
    initials = "".join(w[0] for w in label.split()[:2]).upper() or "?"
    draw.text((size // 2, size // 2), initials, fill="#F1F5F9", anchor="mm")
    return ImageTk.PhotoImage(img)


def load_icon(icon_name: str, app_name: str, size: int = 56):
    if not HAS_PIL:
        return None
    if icon_name:
        p = ICONS_DIR / icon_name
        if p.is_file():
            try:
                img = Image.open(p)
                if hasattr(img, "ico") and hasattr(img.ico, "sizes"):
                    sizes = sorted(img.ico.sizes(), key=lambda s: s[0] * s[1], reverse=True)
                    if sizes:
                        img = img.ico.getimage(sizes[0])
                img = img.convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
                return ImageTk.PhotoImage(img)
            except Exception:
                pass
    return make_fallback_icon(app_name, size)


def cleanup_temp_installers():
    if TEMP_INSTALLERS_DIR.exists():
        shutil.rmtree(TEMP_INSTALLERS_DIR, ignore_errors=True)


class HeyMyComputerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("HeyMyComputer — Offline Software Suite Installer")
        self.configure(bg=BG)

        # Center on screen cleanly
        w, h = 1120, 740
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        x, y = max(0, (sw - w) // 2), max(0, (sh - h) // 2)
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.minsize(760, 520)

        self.installers_dir = find_installers_dir()
        self.embedded_installers = scan_embedded_installers()
        self.catalog = json.loads(read_text_safe(CATALOG_PATH))
        self.icon_cache = {}
        self.active_category = tk.StringVar(value="All")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self.render_grid())
        self.acknowledged = False
        self.busy = False
        self._last_cols = 0

        self.style = ttk.Style(self)
        self.style.theme_use("clam")
        self.style.configure("TNotebook", background=BG, borderwidth=0)
        self.style.configure("TNotebook.Tab", background=SURFACE, foreground=TEXT, padding=(12, 6), font=("Segoe UI", 9))
        self.style.map("TNotebook.Tab", background=[("selected", ACCENT_DARK)], foreground=[("selected", "#FFFFFF")])
        self.style.configure("Accent.Horizontal.TProgressbar", troughcolor=SURFACE, background=ACCENT, bordercolor=SURFACE)

        # Build BOTH pages inside the single visible root window (no withdraw/transient bug!)
        self.license_page = tk.Frame(self, bg=BG)
        self.hub_page = tk.Frame(self, bg=BG)

        self._build_license_page()
        self._build_hub_page()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

        # Show disclaimers/licenses page first
        self.show_license_page(require_ack=True)

    def _on_close(self):
        cleanup_temp_installers()
        self.destroy()

    # ------------------------------------------------------------ license page
    def _build_license_page(self):
        header = tk.Frame(self.license_page, bg=SURFACE, padx=22, pady=14)
        header.pack(fill="x")
        tk.Label(
            header, text="HeyMyComputer — Disclaimers & Open-Source Licenses",
            bg=SURFACE, fg=TEXT, font=("Segoe UI", 16, "bold"),
        ).pack(anchor="w")
        tk.Label(
            header,
            text="Please review the usage disclaimers, modification notice, and bundled license texts before installing any software.",
            bg=SURFACE, fg=MUTED, font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(3, 0))

        nb = ttk.Notebook(self.license_page)
        nb.pack(fill="both", expand=True, padx=18, pady=12)

        self._add_text_tab(nb, "Disclaimers", DISCLAIMER_TEXT)
        self._add_text_tab(
            nb,
            "HeyMyComputer (MIT)",
            read_text_safe(LICENSES_DIR / "MIT-HeyMyComputer.txt")
            + "\n\n"
            + read_text_safe(LICENSES_DIR / "NOTICE-HeyMyComputer.txt"),
        )
        self._add_text_tab(nb, "MIT (HeyPuter)", read_text_safe(LICENSES_DIR / "MIT-HeyPuter-Everything.txt"))
        self._add_text_tab(nb, "AGPL-3.0 (Apps)", read_text_safe(LICENSES_DIR / "AGPL-3.0.txt"))
        self._add_text_tab(nb, "Apache-2.0 (Caddy)", read_text_safe(LICENSES_DIR / "Apache-2.0-Caddy.txt"))
        self._add_text_tab(nb, "BSD-3 (psutil)", read_text_safe(LICENSES_DIR / "BSD-3-Clause-psutil.txt"))
        self._add_text_tab(
            nb,
            "Tooling",
            "=== Pillow (HPND) ===\n"
            + read_text_safe(LICENSES_DIR / "HPND-Pillow.txt")
            + "\n\n=== PyYAML (MIT) ===\n"
            + read_text_safe(LICENSES_DIR / "MIT-PyYAML.txt")
            + "\n\n=== Inno Setup 6 ===\n"
            + read_text_safe(LICENSES_DIR / "Inno-Setup-License.txt")
            + "\n\n=== PyInstaller (GPL-2.0 w/ Bootloader Exception) ===\n"
            + read_text_safe(LICENSES_DIR / "GPL-2.0-PyInstaller.txt"),
        )
        self._add_third_party_tab(nb)

        self.license_footer = tk.Frame(self.license_page, bg=BG, padx=20, pady=14)
        self.license_footer.pack(fill="x")

        self.exit_btn = tk.Button(
            self.license_footer, text="Exit", command=self._on_close,
            bg=SURFACE, fg=TEXT, activebackground=SURFACE_HOVER, activeforeground=TEXT,
            relief="flat", padx=18, pady=8, font=("Segoe UI", 9), cursor="hand2",
        )
        self.accept_btn = tk.Button(
            self.license_footer, text="I Understand & Continue", command=self._accept_and_show_hub,
            bg=ACCENT_DARK, fg="#FFFFFF", activebackground=ACCENT, activeforeground=BG,
            relief="flat", padx=22, pady=8, font=("Segoe UI", 10, "bold"), cursor="hand2",
        )
        self.back_btn = tk.Button(
            self.license_footer, text="Back to Installers", command=self.show_hub_page,
            bg=ACCENT_DARK, fg="#FFFFFF", activebackground=ACCENT, activeforeground=BG,
            relief="flat", padx=22, pady=8, font=("Segoe UI", 10, "bold"), cursor="hand2",
        )

    def _add_text_tab(self, nb: ttk.Notebook, title: str, content: str):
        frame = tk.Frame(nb, bg=BG)
        nb.add(frame, text=title)
        txt = ScrolledText(
            frame, wrap="word", bg="#0B1220", fg=TEXT,
            insertbackground=TEXT, relief="flat", borderwidth=0,
            font=("Consolas", 9), padx=14, pady=10,
        )
        txt.insert("1.0", content)
        txt.configure(state="disabled")
        txt.pack(fill="both", expand=True)

    def _add_third_party_tab(self, nb: ttk.Notebook):
        frame = tk.Frame(nb, bg=BG)
        nb.add(frame, text="Third-Party Notices")
        top = tk.Frame(frame, bg=SURFACE, padx=12, pady=8)
        top.pack(fill="x")
        tk.Label(top, text="Select notice file:", bg=SURFACE, fg=TEXT, font=("Segoe UI", 9)).pack(side="left")

        files = sorted(THIRD_PARTY_DIR.iterdir()) if THIRD_PARTY_DIR.is_dir() else []
        names = [f.name for f in files]
        combo = ttk.Combobox(top, values=names, state="readonly", width=44)
        combo.pack(side="left", padx=8)

        txt = ScrolledText(
            frame, wrap="word", bg="#0B1220", fg=TEXT,
            insertbackground=TEXT, relief="flat", borderwidth=0,
            font=("Consolas", 9), padx=14, pady=10,
        )
        txt.pack(fill="both", expand=True)

        def load_selected(_event=None):
            name = combo.get()
            content = read_text_safe(THIRD_PARTY_DIR / name) if name else "No third-party notice files bundled."
            txt.configure(state="normal")
            txt.delete("1.0", "end")
            txt.insert("1.0", content)
            txt.configure(state="disabled")

        if names:
            combo.current(0)
            combo.bind("<<ComboboxSelected>>", load_selected)
        load_selected()

    def show_license_page(self, require_ack: bool = False):
        self.hub_page.pack_forget()
        self.license_page.pack(fill="both", expand=True)
        for btn in (self.exit_btn, self.accept_btn, self.back_btn):
            btn.pack_forget()
        if require_ack or not self.acknowledged:
            self.exit_btn.pack(side="left")
            self.accept_btn.pack(side="right")
        else:
            self.back_btn.pack(side="right")

    def _accept_and_show_hub(self):
        self.acknowledged = True
        self.show_hub_page()

    def show_hub_page(self):
        self.license_page.pack_forget()
        self.hub_page.pack(fill="both", expand=True)
        self.update_idletasks()
        self.render_grid()

    # ------------------------------------------------------------ hub page
    def _build_hub_page(self):
        header = tk.Frame(self.hub_page, bg=SURFACE, padx=20, pady=14)
        header.pack(fill="x")

        left = tk.Frame(header, bg=SURFACE)
        left.pack(side="left", fill="x", expand=True)
        tk.Label(
            left, text="HeyMyComputer", bg=SURFACE, fg=TEXT,
            font=("Segoe UI", 18, "bold"),
        ).pack(anchor="w")
        subtitle = (
            f"All-in-one offline installer suite ({len(self.embedded_installers)} installers embedded). Click any icon to install."
            if self.embedded_installers
            else "Offline Windows software installers built from HeyPuter/everything. Click any icon to install."
        )
        tk.Label(left, text=subtitle, bg=SURFACE, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(2, 0))

        right = tk.Frame(header, bg=SURFACE)
        right.pack(side="right")
        if not self.embedded_installers:
            tk.Button(
                right, text="Select Installers Folder", command=self.choose_installers_dir,
                bg=BG, fg=TEXT, activebackground=SURFACE_HOVER, activeforeground=TEXT,
                relief="flat", padx=12, pady=7, font=("Segoe UI", 9), cursor="hand2",
            ).pack(side="left", padx=(0, 8))
        tk.Button(
            right, text="Licenses & Disclaimers", command=lambda: self.show_license_page(require_ack=False),
            bg=ACCENT_DARK, fg="#FFFFFF", activebackground=ACCENT, activeforeground=BG,
            relief="flat", padx=14, pady=7, font=("Segoe UI", 9, "bold"), cursor="hand2",
        ).pack(side="left")

        banner = tk.Frame(self.hub_page, bg="#172554", padx=18, pady=7)
        banner.pack(fill="x")
        tk.Label(
            banner,
            text="Notice: Provided AS IS without warranty. Mixed open-source licenses apply (MIT, AGPL-3.0, Apache-2.0 for Caddy). "
                 "Edge/Chrome required; some cloud features may need internet.",
            bg="#172554", fg="#BFDBFE", font=("Segoe UI", 8), anchor="w", justify="left",
        ).pack(side="left", fill="x", expand=True)

        toolbar = tk.Frame(self.hub_page, bg=BG, padx=20, pady=12)
        toolbar.pack(fill="x")

        search_box = tk.Frame(toolbar, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1)
        search_box.pack(side="left")
        tk.Label(search_box, text="Search:", bg=SURFACE, fg=MUTED, font=("Segoe UI", 9), padx=8).pack(side="left")
        entry = tk.Entry(
            search_box, textvariable=self.search_var, bg=SURFACE, fg=TEXT,
            insertbackground=TEXT, relief="flat", width=24, font=("Segoe UI", 9),
        )
        entry.pack(side="left", ipady=5, padx=(0, 8))

        self.cat_buttons = {}
        cats_frame = tk.Frame(toolbar, bg=BG)
        cats_frame.pack(side="left", padx=14)
        for cat in CATEGORIES:
            btn = tk.Button(
                cats_frame, text=cat, relief="flat", padx=9, pady=5,
                font=("Segoe UI", 8, "bold"), cursor="hand2",
                command=lambda c=cat: self.set_category(c),
            )
            btn.pack(side="left", padx=2)
            self.cat_buttons[cat] = btn
        self._update_category_styles()

        # Progress bar (shown only while extracting an embedded installer)
        self.progress_frame = tk.Frame(self.hub_page, bg=SURFACE, padx=18, pady=8)
        self.progress_label = tk.Label(self.progress_frame, text="", bg=SURFACE, fg=TEXT, font=("Segoe UI", 9))
        self.progress_label.pack(anchor="w")
        self.progress_bar = ttk.Progressbar(
            self.progress_frame, mode="determinate", maximum=100, style="Accent.Horizontal.TProgressbar",
        )
        self.progress_bar.pack(fill="x", pady=(4, 0))

        # Status bar
        status_bar = tk.Frame(self.hub_page, bg=SURFACE, padx=18, pady=6)
        status_bar.pack(side="bottom", fill="x")
        self.status_label = tk.Label(status_bar, text="", bg=SURFACE, fg=MUTED, font=("Segoe UI", 8))
        self.status_label.pack(side="left")
        tk.Label(
            status_bar,
            text="Source: github.com/HeyPuter/everything  •  Local Server: Caddy (Apache-2.0)",
            bg=SURFACE, fg=MUTED, font=("Segoe UI", 8),
        ).pack(side="right")

        # Scrollable grid area
        container = tk.Frame(self.hub_page, bg=BG)
        container.pack(fill="both", expand=True, padx=14, pady=(0, 8))

        self.canvas = tk.Canvas(container, bg=BG, highlightthickness=0, borderwidth=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=self.canvas.yview)
        self.grid_frame = tk.Frame(self.canvas, bg=BG)

        self.grid_window = self.canvas.create_window((0, 0), window=self.grid_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.grid_frame.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", self._on_canvas_resize)
        self.bind_all("<MouseWheel>", self._on_mousewheel)

    def _on_mousewheel(self, event):
        if self.hub_page.winfo_ismapped():
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _on_canvas_resize(self, event):
        self.canvas.itemconfigure(self.grid_window, width=event.width)
        cols = max(1, event.width // 270)
        if cols != self._last_cols and self.hub_page.winfo_ismapped():
            self._last_cols = cols
            self.render_grid()

    def set_category(self, category: str):
        self.active_category.set(category)
        self._update_category_styles()
        self.render_grid()

    def _update_category_styles(self):
        active = self.active_category.get()
        for cat, btn in self.cat_buttons.items():
            if cat == active:
                btn.configure(bg=ACCENT_DARK, fg="#FFFFFF", activebackground=ACCENT)
            else:
                btn.configure(bg=SURFACE, fg=MUTED, activebackground=SURFACE_HOVER, activeforeground=TEXT)

    def choose_installers_dir(self):
        selected = filedialog.askdirectory(
            title='Select the "Built exe files" folder',
            initialdir=str(self.installers_dir if self.installers_dir.is_dir() else EXE_DIR),
        )
        if selected:
            self.installers_dir = Path(selected)
            self.render_grid()

    def _installer_source(self, app: dict) -> str:
        name = app["installer"]
        if name in self.embedded_installers:
            return "embedded"
        if (self.installers_dir / name).is_file():
            return "disk"
        return "missing"

    def _filtered_apps(self):
        q = self.search_var.get().strip().lower()
        cat = self.active_category.get()
        out = []
        for app in self.catalog:
            if cat != "All" and app["category"] != cat:
                continue
            if q and q not in app["name"].lower() and q not in app["description"].lower() and q not in app["category"].lower():
                continue
            out.append(app)
        return out

    def _launch_path(self, path: Path):
        try:
            os.startfile(str(path))
        except AttributeError:
            subprocess.Popen([str(path)], cwd=str(path.parent))
        except Exception as exc:
            messagebox.showerror("Launch Failed", f"Failed to start {path.name}:\n{exc}")

    def launch_installer(self, app: dict):
        if self.busy:
            messagebox.showinfo("Please Wait", "An installer is currently being extracted. Please wait a moment.")
            return

        src = self._installer_source(app)
        name = app["installer"]

        if src == "disk":
            self._launch_path(self.installers_dir / name)
            return

        if src == "missing":
            messagebox.showerror(
                "Installer Not Found",
                f"Could not find {name} embedded inside HeyMyComputer.exe or in:\n{self.installers_dir}",
            )
            return

        # Embedded inside HeyMyComputer.exe -> extract just this installer on a worker thread
        self.busy = True
        self.progress_bar["value"] = 0
        self.progress_label.configure(text=f"Preparing {app['name']} installer ({name})...")
        self.progress_frame.pack(before=self.canvas.master, fill="x", padx=20, pady=(0, 8))

        def worker():
            try:
                TEMP_INSTALLERS_DIR.mkdir(parents=True, exist_ok=True)
                out_path = TEMP_INSTALLERS_DIR / name
                with zipfile.ZipFile(SELF_EXE, "r") as z:
                    member = next(i for i in z.infolist() if Path(i.filename).name == name)
                    total = max(1, member.file_size)
                    copied = 0
                    with z.open(member, "r") as src_f, open(out_path, "wb") as dst_f:
                        while True:
                            chunk = src_f.read(1024 * 1024)
                            if not chunk:
                                break
                            dst_f.write(chunk)
                            copied += len(chunk)
                            pct = int((copied / total) * 100)
                            self.after(0, lambda p=pct, c=copied, t=total: self._update_progress(app["name"], p, c, t))
                self.after(0, lambda: self._finish_extract(out_path))
            except Exception as exc:
                self.after(0, lambda e=exc: self._fail_extract(name, e))

        threading.Thread(target=worker, daemon=True).start()

    def _update_progress(self, app_name: str, pct: int, copied: int, total: int):
        self.progress_bar["value"] = pct
        self.progress_label.configure(
            text=f"Extracting {app_name} installer... {pct}% ({copied / (1024 * 1024):.1f} / {total / (1024 * 1024):.1f} MB)"
        )

    def _finish_extract(self, out_path: Path):
        self.busy = False
        self.progress_frame.pack_forget()
        self._launch_path(out_path)

    def _fail_extract(self, name: str, exc: Exception):
        self.busy = False
        self.progress_frame.pack_forget()
        messagebox.showerror("Extraction Failed", f"Could not extract {name}:\n{exc}")

    def render_grid(self):
        for w in self.grid_frame.winfo_children():
            w.destroy()

        apps = self._filtered_apps()
        width = max(self.canvas.winfo_width(), 1080)
        cols = max(1, width // 270)
        self._last_cols = cols

        for c in range(cols):
            self.grid_frame.grid_columnconfigure(c, weight=1, uniform="card")

        for idx, app in enumerate(apps):
            r, c = divmod(idx, cols)
            src = self._installer_source(app)
            available = src != "missing"

            card = tk.Frame(
                self.grid_frame, bg=SURFACE,
                highlightbackground=BORDER, highlightthickness=1,
                padx=14, pady=12,
            )
            card.grid(row=r, column=c, sticky="nsew", padx=6, pady=6)

            top = tk.Frame(card, bg=SURFACE)
            top.pack(fill="x")

            key = app["id"]
            if key not in self.icon_cache:
                self.icon_cache[key] = load_icon(app.get("icon", ""), app["name"], 56)
            img = self.icon_cache[key]

            if img is not None:
                icon_btn = tk.Button(
                    top, image=img, command=lambda a=app: self.launch_installer(a),
                    bg=SURFACE, activebackground=SURFACE_HOVER,
                    relief="flat", borderwidth=0, cursor="hand2",
                )
            else:
                initials = "".join(w[0] for w in app["name"].split()[:2]).upper()
                icon_btn = tk.Button(
                    top, text=initials, command=lambda a=app: self.launch_installer(a),
                    bg="#334155", fg=TEXT, activebackground=SURFACE_HOVER,
                    relief="flat", width=5, height=2, font=("Segoe UI", 11, "bold"), cursor="hand2",
                )
            icon_btn.pack(side="left")

            meta = tk.Frame(top, bg=SURFACE)
            meta.pack(side="left", fill="x", expand=True, padx=(10, 0))
            name_lbl = tk.Label(
                meta, text=app["name"], bg=SURFACE, fg=TEXT,
                font=("Segoe UI", 11, "bold"), anchor="w", justify="left", cursor="hand2",
            )
            name_lbl.pack(anchor="w")
            name_lbl.bind("<Button-1>", lambda _e, a=app: self.launch_installer(a))

            badges = tk.Frame(meta, bg=SURFACE)
            badges.pack(anchor="w", pady=(3, 0))
            lic = app["license"]
            lbg = AGPL_BG if "AGPL" in lic else MIT_BG
            lfg = AGPL_FG if "AGPL" in lic else MIT_FG
            tk.Label(badges, text=lic, bg=lbg, fg=lfg, font=("Segoe UI", 7, "bold"), padx=6, pady=1).pack(side="left")
            tk.Label(badges, text=app["category"], bg=BG, fg=MUTED, font=("Segoe UI", 7), padx=6, pady=1).pack(side="left", padx=(4, 0))

            tk.Label(
                card, text=app["description"], bg=SURFACE, fg=MUTED,
                font=("Segoe UI", 8), anchor="w", justify="left", wraplength=220,
            ).pack(fill="x", expand=True, pady=(10, 10))

            bottom = tk.Frame(card, bg=SURFACE)
            bottom.pack(fill="x")
            if src == "embedded":
                status_txt, status_col = "Embedded", OK_FG
            elif src == "disk":
                status_txt, status_col = "Ready", OK_FG
            else:
                status_txt, status_col = "Missing", MISSING_FG
            tk.Label(bottom, text=f"● {status_txt}", bg=SURFACE, fg=status_col, font=("Segoe UI", 7)).pack(side="left")

            tk.Button(
                bottom, text="Install", command=lambda a=app: self.launch_installer(a),
                bg=ACCENT_DARK if available else "#334155",
                fg="#FFFFFF", activebackground=ACCENT, activeforeground=BG,
                relief="flat", padx=12, pady=3, font=("Segoe UI", 8, "bold"), cursor="hand2",
            ).pack(side="right")

        total_ready = sum(1 for a in self.catalog if self._installer_source(a) != "missing")
        if self.embedded_installers:
            mode = f"Self-contained mode ({len(self.embedded_installers)} embedded in {SELF_EXE.name})"
        else:
            mode = f"Folder mode: {self.installers_dir}"
        self.status_label.configure(
            text=f"Showing {len(apps)} of {len(self.catalog)} apps  •  {total_ready}/{len(self.catalog)} ready  •  {mode}"
        )


def main():
    app = HeyMyComputerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
