import subprocess
import sys
import tempfile
from pathlib import Path

from . import config
from .downloader import download, get_json

RELEASES_URL = "https://api.github.com/repos/GrimGamer9/waylauncher/releases/latest"


def can_updatealone():
    return getattr(sys, "frozen", False)


def latest_release():
    data = get_json(RELEASES_URL)
    version = data["tag_name"].lstrip("v")
    for asset in data["assets"]:
        if "Setup" in asset["name"]:
            return version, asset["browser_download_url"], asset["size"]
    return version, None, None


def newer(latest, current):
    recent = tuple(int(part) for part in latest.split("."))
    curr = tuple(int(part) for part in current.split("."))
    if recent > curr:
        return True
    return False


def check_for_update():
    version, url, size = latest_release()
    if url and newer(version, config.APP_VERSION):
        return version, url, size
    return None


def download_update(version, url, size):
    path = Path(tempfile.gettempdir()) / f"WayLauncher-Setup-{version}.exe"
    download(url, path, None, size)
    return path


def apply_update(installer):
    subprocess.Popen([str(installer), "/SILENT", "/NORESTART"])
    sys.exit()