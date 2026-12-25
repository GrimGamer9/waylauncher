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
    notes = data.get("body") or ""
    for asset in data["assets"]:
        if "Setup" in asset["name"]:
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
    path = Path(tempfile.gettempdir()) / f"WayLauncher-Setup-{version}.exe"
    download(url, path, None, size)
    return path


def apply_update(installer):
    subprocess.Popen([str(installer), "/SILENT", "/NORESTART"])
    sys.exit()