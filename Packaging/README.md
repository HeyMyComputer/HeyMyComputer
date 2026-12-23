# HeyMyComputer Packaging Suite

This folder builds **`HeyMyComputer.exe`**, a **single self-contained Windows executable** that embeds all installers from `../Built exe files/` directly inside itself alongside the clickable icon hub, software disclaimers, and full open-source license texts.

## How It Works
- **Single-window UI:** Opens directly to the Disclaimers & Open-Source Licenses screen (no hidden modal dialogs). After clicking **I Understand & Continue**, users see the searchable, filterable grid of apps.
- **Fast embedded packaging:** `build_heymycomputer.py` compiles `heymycomputer.py` with PyInstaller and then appends every `.exe` in `../Built exe files/` as an uncompressed (`ZIP_STORED`) ZIP overlay (installers are already LZMA2-compressed).
- **On-demand extraction:** When the user clicks an icon or **Install**, `HeyMyComputer.exe` extracts **only that single installer** to `%LOCALAPPDATA%\HeyMyComputer\temp_installers\`, launches it, and cleans up on exit.
- **Dev fallback:** If run from source (`python heymycomputer.py`) or built with `--no-bundle-installers`, it automatically falls back to reading from `Built exe files/` on disk.

## How to Build
```bat
pip install -r requirements.txt
python build_heymycomputer.py
```
The finished self-contained executable is written to `Packaging/dist/HeyMyComputer.exe`.

For a thin launcher without embedded installers:
```bat
python build_heymycomputer.py --no-bundle-installers
```
