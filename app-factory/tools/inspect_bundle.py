#!/usr/bin/env python3
"""
Find how a built web app opens files, and draft the "patches" entry for app.json.

  python tools/inspect_bundle.py apps/<id>/dist

It looks for the pattern the PDF editor uses (a startup function that creates a blank
"Untitled" document + a window 'drop' handler that opens dropped files). If that pattern
is found it prints a ready-to-paste patch. If not, it prints the code around the usual
markers so you can write the patch by hand (see README, "Writing a patch by hand").
"""
import json
import re
import sys
from pathlib import Path

MARKERS = ["Untitled", "addEventListener(`drop`", 'addEventListener("drop"', "showOpenFilePicker",
           "onLaunchedWithItems", "type:`file`", 'type="file"', "launchQueue"]

STARTUP = re.compile(
    r"async function (\w+)\(\)\{if\(location\.hash===\w+\)\{\$\(\);return\}"
    r"try\{await (\w+)\((\w+),`(Untitled[^`]*)`\)\}catch\(e\)\{")
DROP = re.compile(r"addEventListener\(`drop`,e=>\{.{0,500}?\w+\(\(\)=>(\w+)\(t\)\)\(\)")


def entry_script(dist: Path) -> Path:
    html = (dist / "index.html").read_text(encoding="utf-8", errors="replace")
    m = re.search(r'<script[^>]+type="module"[^>]+src="\.?/?([^"]+)"', html)
    if not m:
        sys.exit("Could not find the <script type=\"module\" src=...> entry in index.html")
    return dist / m.group(1)


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    dist = Path(sys.argv[1])
    entry = entry_script(dist)
    js = entry.read_text(encoding="utf-8", errors="replace")
    rel = entry.relative_to(dist).as_posix()
    glob = re.sub(r"-[\w-]{8}\.js$", "-*.js", rel)           # survive hash changes between builds
    print(f"entry script: {rel}  ({len(js):,} chars)   glob: {glob}\n")

    print("marker counts:")
    for m in MARKERS:
        print(f"  {m!r:34} {js.count(m)}")

    s, d = STARTUP.search(js), DROP.search(js)
    if s and d:
        _, _, _, blank = s.groups()
        open_fn = d.group(1)
        found = s.group(0)
        new = found.replace("try{await ", f"try{{let f=await __ow();f?await {open_fn}([f]):await ", 1)
        patch = {"file": glob, "find": found, "replace": "{{OPEN_HELPER}}" + new}
        print(f"\nDETECTED: startup function creates `{blank}`; dropped files are opened by `{open_fn}()`.")
        print("Paste this into the app's app.json:\n")
        print(json.dumps({"patches": [patch]}, indent=2, ensure_ascii=False))
        return

    print("\nThe PDF-editor pattern was NOT found - showing the code around the usual markers.")
    for m in MARKERS:
        for hit in list(re.finditer(re.escape(m), js))[:2]:
            a, b = max(0, hit.start() - 250), min(len(js), hit.end() + 350)
            print(f"\n--- {m!r} @ {hit.start()} ---\n{js[a:b]}")
    print("\nNext: README -> 'Writing a patch by hand'.")


if __name__ == "__main__":
    main()
