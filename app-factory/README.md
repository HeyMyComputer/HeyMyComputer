# App Factory: turn a built web app into a Windows installer

Each app = a folder with its built web app (`dist/`) and one small `app.json`.
One shared launcher + one build script produce an installer for every app.

```
app-factory/
  tools/    launcher.py  build_app.py  inspect_bundle.py  open_helper.js
            Caddyfile.template  installer.iss.template  caddy.exe   <- you add caddy.exe
  apps/
    pdf-editor/   app.json  dist/  [icon.ico]
    _template/    app.json          <- copy this for a new app
  release/        <- finished installers appear here
  build/          <- temporary files (safe to delete)
```

## One-time setup (per build machine)
1. Install Python 3.10+ and run `pip install -r requirements.txt`.
2. Install **Inno Setup 6** (https://jrsoftware.org/isdl.php).
3. Put `caddy.exe` (Windows amd64) into `tools/`.

## For each app
1. **Create the folder:** copy `apps/_template` to `apps/<id>` (e.g. `apps/spreadsheet`).
2. **Edit `app.json`:** `name`, `id` (lowercase-with-dashes), `version`, a **unique `port`**
   (the build refuses duplicates), and `extensions` (e.g. `[".xlsx"]`, or `[]` for none).
3. **Copy the built web app** into `apps/<id>/dist/` so that `apps/<id>/dist/index.html` exists.
4. **Optional icon:** put `icon.ico` next to `app.json`.
5. **File-open support** (only if `extensions` is not empty):
   `python tools\inspect_bundle.py apps\<id>\dist`
   - If it prints `DETECTED ...`, paste the printed `"patches"` block into `app.json`.
   - If not, see "Writing a patch by hand" below.
6. **Build:** `python tools\build_app.py <id>` (or `build_one.bat <id>`).
   The installer lands in `release/`. Many apps at once: `build_all.bat`.
7. **Test** (checklist below), then ship `release\<Name>-Setup-<version>.exe`.

`python tools\build_app.py <id> --dry-run` stages and renders everything without PyInstaller/Inno
(handy to check a patch quickly). Your original `dist/` is never modified.

### Already shipped an installer for this app?
Put its existing `AppId` GUID into `app.json` as `"app_guid"`. Otherwise a new one is generated on the
first build and saved into `app.json`; keep it for the life of the app so updates replace the old install.

### Updating an app
Replace `apps/<id>/dist/`, bump `version`, rebuild. If the build stops with
*"expected 1 occurrence of the find text ... found 0"*, the web app was rebuilt and its minified names
changed: run `inspect_bundle.py` again and replace the patch.

## `app.json` reference
| key | meaning |
|---|---|
| `name`, `id`, `version`, `port` | required. `id` also names the data folder, mutex and server process |
| `extensions` | file types to associate, e.g. `[".pdf"]` |
| `set_default_association` | `true`: also register as the class default for those extensions. Use `false` for common types you don't want to hijack (the user then picks "Open with > Always") |
| `icon`, `publisher` | optional |
| `spa` | `true` if the app uses client-side routing (unknown paths fall back to `/index.html`) |
| `extra_caddy` | extra Caddy lines for the app, e.g. `["header Cross-Origin-Opener-Policy same-origin", "header Cross-Origin-Embedder-Policy require-corp"]` for apps needing SharedArrayBuffer |
| `patches` | edits applied to the staged copy of `dist/`: `file` (glob), `find`, `replace`. `{{OPEN_HELPER}}` expands to the file-fetch helper |

## Writing a patch by hand
The launcher starts the app at `http://127.0.0.1:<port>/?file=<name>` and serves the file at
`/__opened/<name>`. The app must, at startup, fetch it and open it **instead of its blank startup document**.
In the bundle (`inspect_bundle.py` prints the surroundings):
1. Search `Untitled` / "new document": find the startup call that creates the blank doc.
2. Search `addEventListener(\`drop\``: the function the drop handler calls is the app's "open these files" function.
3. Write the patch: put `{{OPEN_HELPER}}` before the startup function, and change the blank-doc call to
   `let f=await __ow(); f ? await OPEN([f]) : await <original blank-doc call>`.
   Make `find` unique (the build demands exactly one match); copy the shape from `apps/pdf-editor/app.json`.
4. `python tools\build_app.py <id> --dry-run` and check the staged file.

## What "closes everything" means (three layers)
1. **Normal exit:** the launcher watches the app's browser windows (by their private profile). When the
   last one has been closed for ~2 s it stops the server and deletes the temporary copies of opened files.
2. **Launcher killed or crashed:** the server runs in a Windows *Job Object* with kill-on-close, so Windows
   kills it the instant the launcher disappears.
3. **Double launches:** a named mutex makes the first launch the owner; later launches only open another
   window, so there is never a second server.

While an app is open Task Manager shows `<Name>.exe` (launcher), `<id>-server.exe` (Caddy, renamed per app)
and `msedge.exe`. After closing, all of them should be gone within a few seconds.

## Test checklist (Windows, once per app)
1. Double-click the installed app. It opens. Task Manager shows the three processes.
2. Close the window. Within ~3 s `<Name>.exe` and `<id>-server.exe` are gone.
3. Double-click a file of your type: the app opens **with that file** (not a blank document).
4. With the app open, double-click a second file: a second window opens; closing only one keeps the server;
   closing both removes everything.
5. Open the app, then in Task Manager **End task** on `<Name>.exe`: `<id>-server.exe` must vanish immediately.
6. Run two different apps at the same time: no port conflicts.
7. `<Name>.exe --debug "C:\some\file"`: opens your normal browser with a URL bar and F12; click OK in the
   message box to stop the server.

## Troubleshooting
- **Build: "duplicate port"**: give each app its own `port` in `app.json`.
- **App window is blank / 404**: `dist/index.html` must be at the root of `dist/` (not in a sub-folder).
  The server log is `%LOCALAPPDATA%\<id>\server.log`.
- **"Port is already used by another program"**: another program has that port; change `port` and rebuild.
- **File opens a blank document / nothing**: run `--debug`, press F12, check the Console. For a patched
  app, `[open-with]` warnings explain fetch problems. If the patch didn't apply, the build would have failed.
- **Antivirus flags the exe**: PyInstaller output is sometimes a false positive; code-signing the installer
  is the real fix.
- **Windows keeps the old default app for the type**: Windows 10/11 asks the user to confirm a new default
  once (right-click a file > Open with > Choose another app > Always).
- **Limitations:** two different files with the same name opened at the same moment share one temp name;
  files over what the web app itself allows (e.g. 100 MB in the PDF editor) are rejected by the app.
