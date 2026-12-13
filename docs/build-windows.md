# Building for Windows

This guide explains how to package **InventPro** into a standalone Windows executable (`InventPro.exe`) using PyInstaller and optionally wrap it in a Windows setup wizard (`InventoryPOS_Setup.exe`) using Inno Setup 6.

## Prerequisites

- Windows 10 or Windows 11 (64-bit)
- Python 3.10, 3.11, or 3.12
- (Optional for installer) [Inno Setup 6](https://jrsoftware.org/isinfo.php) (`ISCC.exe`)

## Step 1: Set Up Environment

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements-dev.txt
```

## Step 2: Build `InventPro.exe`

Run the build script from the repository root (or anywhere — it resolves paths relative to the repo root):

```powershell
python scripts\build_exe.py
```

This runs PyInstaller `--onefile --noconsole` and bundles `templates/`, `static/` (including vendored Bootstrap, Bootstrap Icons, and ECharts), and `static/img/icon.ico` into:

```text
dist\InventPro.exe
```

### Persistence Behavior

When `InventPro.exe` runs, `app.py` resolves bundled read-only templates/static files via `sys._MEIPASS`, while storing runtime state in `%APPDATA%\InventPro\`:

- `%APPDATA%\InventPro\inventory_system.db`
- `%APPDATA%\InventPro\.secret_key`
- `%APPDATA%\InventPro\backups\`

Data persists across closing and reopening `InventPro.exe`.

## Step 3: Build `InventoryPOS_Setup.exe` (Optional)

With `dist\InventPro.exe` already built and Inno Setup 6 installed:

```powershell
"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\InventoryPOS_Setup.iss
```

This compiles the installer to:

```text
dist\InventoryPOS_Setup.exe
```

## Step 4: Generate Checksums

```powershell
certutil -hashfile dist\InventPro.exe SHA256
certutil -hashfile dist\InventoryPOS_Setup.exe SHA256
```

Or in PowerShell:

```powershell
Get-FileHash dist\InventPro.exe, dist\InventoryPOS_Setup.exe -Algorithm SHA256 |
  ForEach-Object { "$($_.Hash.ToLower())  $([System.IO.Path]::GetFileName($_.Path))" } |
  Out-File -Encoding ascii dist\SHA256SUMS.txt
```

## SmartScreen Notice

Because `InventPro.exe` and `InventoryPOS_Setup.exe` are unsigned community builds, Windows Defender SmartScreen may display *"Windows protected your PC"*. Users can verify the file against `SHA256SUMS.txt` before clicking **More info → Run anyway**.
