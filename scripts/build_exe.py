"""Build a standalone Windows executable for InventPro using PyInstaller."""

import os
from pathlib import Path
import subprocess
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent


def build() -> int:
    """Invoke PyInstaller from the repository root to produce dist/InventPro.exe."""
    os.chdir(ROOT_DIR)
    sep = ";" if os.name == "nt" else ":"
    icon_path = ROOT_DIR / "static" / "img" / "icon.ico"

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--noconsole",
        "--name",
        "InventPro",
        "--add-data",
        f"templates{sep}templates",
        "--add-data",
        f"static{sep}static",
        "--hidden-import",
        "flask",
        "--hidden-import",
        "flask_login",
        "--hidden-import",
        "flask_sqlalchemy",
        "--hidden-import",
        "sqlalchemy",
        "--hidden-import",
        "werkzeug",
        "--hidden-import",
        "jinja2",
        "--hidden-import",
        "click",
        "--hidden-import",
        "itsdangerous",
        "--hidden-import",
        "pandas",
        "--hidden-import",
        "openpyxl",
        "app.py",
    ]
    if icon_path.exists():
        cmd[cmd.index("app.py"):cmd.index("app.py")] = ["--icon", str(icon_path)]

    print("Building InventPro executable...")
    print("Command:", " ".join(cmd))
    result = subprocess.run(cmd, check=False)
    if result.returncode == 0:
        print("\nBuild successful: dist/InventPro.exe")
    else:
        print("\nBuild failed. Check the PyInstaller output above.")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(build())
