"""Build a relocatable desktop folder; keep Qt's shared libraries replaceable."""

import platform
import shutil
import subprocess
import sys
from importlib.metadata import distribution, version
from pathlib import Path


def main():
    windows = sys.platform == "win32"
    args = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--onedir",
        "--windowed",
        "--name",
        "GameArt",
        "--icon",
        "images/logo.png",
        "--log-level",
        "WARN",
    ]
    if sys.platform == "linux":
        args.extend(
            ["--hidden-import", "pynput.mouse._xorg", "--hidden-import", "pynput.keyboard._xorg"]
        )
    subprocess.run([*args, "src/gameart/gui.py"], check=True)
    target = Path("dist/GameArt")
    shutil.copy("LICENSE", target)
    packages = ["numpy", "Pillow", "aggdraw", "PySide6-Essentials", "shiboken6"]
    if not windows:
        packages.extend(["pynput", "six", "python-xlib", "evdev"])
    for name in packages:
        package = distribution(name)
        folder = target / "notices" / f"{name}-{package.version}"
        folder.mkdir(parents=True, exist_ok=True)
        for file in package.files or []:
            if ".dist-info/" in str(file) and (
                file.name == "METADATA" or file.name.lower().startswith(("license", "copying"))
            ):
                shutil.copyfile(file.locate(), folder / file.name)
    archive = f"dist/GameArt-{version('gameart')}-{platform.system()}-{platform.machine()}"
    shutil.make_archive(archive, "zip" if windows else "gztar", target.parent, target.name)


if __name__ == "__main__":
    main()
