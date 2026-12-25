import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

from . import config
from .downloader import download, get_json

RELEASES_URL = "https://api.github.com/repos/GrimGamer9/waylauncher/releases/latest"


def can_updatealone():
    return getattr(sys, "frozen", False) and config.OS_NAME in ("windows", "linux")


def latest_release():
    data = get_json(RELEASES_URL)
    version = data["tag_name"].lstrip("v")
    notes = data.get("body") or ""
    wanted = "Setup" if config.OS_NAME == "windows" else "linux-x86_64"
    for asset in data["assets"]:
        if wanted in asset["name"]:
            return version, asset["browser_download_url"], asset["size"], notes
    return version, None, None, notes


def parse_version(version):
    numbers, _, beta = version.partition("-beta.")
    parts = tuple(int(part) for part in numbers.split("."))
    return parts, int(beta) if beta else float("inf")


def newer(latest, current):
    return parse_version(latest) > parse_version(current)


def check_for_update():
    version, url, size, notes = latest_release()
    if url and newer(version, config.APP_VERSION):
        return version, url, size, notes
    return None


def download_update(version, url, size):
    if config.OS_NAME == "windows":
        name = f"WayLauncher-Setup-{version}.exe"
    else:
        name = f"WayLauncher-{version}-linux-x86_64.tar.gz"
    path = Path(tempfile.gettempdir()) / name
    download(url, path, None, size)
    return path


def apply_linux_update(archive):
    staging = config.APP_DIR / "update"
    shutil.rmtree(staging, ignore_errors=True)
    with tarfile.open(archive) as tar:
        tar.extractall(staging, filter="data")

    new_app = staging / "WayLauncher"
    old_libs = config.APP_DIR / "_internal.old"
    shutil.rmtree(old_libs, ignore_errors=True)
    (config.APP_DIR / "_internal").rename(old_libs)
    (new_app / "_internal").rename(config.APP_DIR / "_internal")
    (new_app / "WayLauncher").replace(config.APP_DIR / "WayLauncher")

    shutil.rmtree(old_libs, ignore_errors=True)
    shutil.rmtree(staging, ignore_errors=True)


def apply_update(installer):
    if config.OS_NAME == "windows":
        subprocess.Popen([str(installer), "/SILENT", "/NORESTART"])
    else:
        apply_linux_update(installer)
        env = {**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"}
        subprocess.Popen([str(config.APP_DIR / "WayLauncher")], env=env)
    sys.exit()