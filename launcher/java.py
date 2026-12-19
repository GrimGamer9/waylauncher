import os

from . import config
from .downloader import download_all, get_json, print_progress


class UnsupportedPlatform(Exception):
    pass


def platform_key():
    if config.OS_NAME is None:
        raise UnsupportedPlatform("Mojang doesn't provide Java for this system.")

    is_arm = config.ARCH in ("arm64", "aarch64")
    is_32bit = config.ARCH in ("x86", "i386", "i686")

    if config.OS_NAME == "windows":
        if is_arm:
            return "windows-arm64"
        return "windows-x86" if is_32bit else "windows-x64"
    if config.OS_NAME == "osx":
        return "mac-os-arm64" if is_arm else "mac-os"
    if is_arm:
        raise UnsupportedPlatform("Mojang doesn't provide Java for ARM Linux.")
    return "linux-i386" if is_32bit else "linux"


def java_executable(folder):
    if config.OS_NAME == "windows":
        return folder / "bin" / "java.exe"
    if config.OS_NAME == "osx":
        return folder / "jre.bundle" / "Contents" / "Home" / "bin" / "java"
    return folder / "bin" / "java"


def install(component, progress=print_progress):
    key = platform_key()
    releases = get_json(config.JAVA_MANIFEST).get(key, {}).get(component)
    if not releases:
        raise UnsupportedPlatform(f"No {component} runtime for {key}.")

    manifest = get_json(releases[0]["manifest"]["url"])
    folder = config.ROOT / "runtime" / component / key
    files, executables, links = [], [], []

    for name, entry in manifest["files"].items():
        path = folder / name
        if entry["type"] == "directory":
            path.mkdir(parents=True, exist_ok=True)
        elif entry["type"] == "link":
            links.append((path, entry["target"]))
        else:
            raw = entry["downloads"]["raw"]
            files.append((raw["url"], path, raw["sha1"], raw["size"]))
            if entry.get("executable"):
                executables.append(path)

    download_all("Downloading Java...", files, progress)

    if config.OS_NAME != "windows":
        for path in executables:
            path.chmod(path.stat().st_mode | 0o755)
        for path, target in links:
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.is_symlink():
                os.symlink(target, path)

    return java_executable(folder)
