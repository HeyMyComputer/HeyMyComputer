# Security Policy

## Verifying Downloads
Always download `HeyMyComputer.exe` from the official [GitHub Releases](https://github.com/HeyMyComputer/HeyMyComputer/releases) page and verify its SHA-256 checksum:

```powershell
Get-FileHash .\HeyMyComputer.exe -Algorithm SHA256
```

Expected hash for `v1.0.0`:
`7C9443B92309791C49EB4625EE190F0112411FA7CD214CD5B3C074ED47B28F25`

## Antivirus False Positives
`HeyMyComputer.exe` and individual app launchers are **unsigned PyInstaller binaries**, which some antivirus scanners occasionally flag as false positives. If you prefer not to run pre-built binaries, build everything from source using the scripts in `builder/`, `app-factory/`, and `Packaging/`.

## Reporting Security Issues
Please open a GitHub Issue (without posting sensitive exploit details publicly) if you spot a packaging or script security issue. Remember that `v1.0.0` is an unmaintained snapshot, so community forks should apply fixes independently.
