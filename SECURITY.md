# Security Policy

## Verifying Downloads
Always download `HeyMyComputer.exe` from the official [GitHub Releases](https://github.com/HeyMyComputer/HeyMyComputer/releases) page and verify its SHA-256 checksum:

```powershell
Get-FileHash .\HeyMyComputer.exe -Algorithm SHA256
```

Expected hash for `v1.0.1`:
`0E7710DA7CE384D2B1604262A7C1B8E6C07985F8590E990F60088C8738219C60`

## Antivirus False Positives
`HeyMyComputer.exe` and individual app launchers are **unsigned PyInstaller binaries**, which some antivirus scanners occasionally flag as false positives. If you prefer not to run pre-built binaries, build everything from source using the scripts in `builder/`, `app-factory/`, and `Packaging/`.

## Reporting Security Issues
Please open a GitHub Issue (without posting sensitive exploit details publicly) if you spot a packaging or script security issue. Remember that `v1.0.1` is a standalone snapshot built from pinned `HeyPuter/everything` commit `29453aee8ca22aa6128d7eb7a5e91353de000631`.
