# Local Portable Frontend Builder

This folder replaces the Google Colab notebook with a pure local Python script (**no Google account, Colab, or Google Drive required**).

## Requirements
- **Python 3.10+** (`pip install -r requirements.txt`)
- **Node.js 22+** and `npm` (https://nodejs.org/)
- A local copy or ZIP of [`HeyPuter/everything`](https://github.com/HeyPuter/everything)

## Usage

List all apps discovered from `amplify.yml`:
```bat
python build_portable_frontends.py --repo-zip everything-main.zip --list
```

Build one or more apps from a ZIP:
```bat
python build_portable_frontends.py --repo-zip everything-main.zip --apps vector-studio pdf
```

Build from an already-cloned local folder and reuse an existing `caddy.exe`:
```bat
python build_portable_frontends.py --repo-dir C:\path\to\everything --apps spreadsheet --caddy-exe ..\app-factory\tools\caddy.exe
```

Build every app listed in `amplify.yml`:
```bat
python build_portable_frontends.py --repo-zip everything-main.zip --all --output-dir .\output-zips
```

Each successfully built app produces `<slug>-windows-portable.zip` containing `dist/`, `caddy.exe`, `Caddyfile`, `Start <App>.bat`, and `README-Windows.txt`.
