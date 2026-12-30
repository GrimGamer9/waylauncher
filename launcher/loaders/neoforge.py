import subprocess
import json

from .. import config
from ..downloader import DownloadError, download, get_json

MAVEN = "https://maven.neoforged.net"


def neoforge_version(game_version):
    parts = game_version.split(".")
    if parts[0] == "1":
        parts = parts[1:]
        size = 2
    else:
        size = 3
    parts += ["0"] * (size - len(parts))
    prefix = ".".join(parts) + "."

    data = get_json(f"{MAVEN}/api/maven/versions/releases/net/neoforged/neoforge")
    matches = [v for v in data["versions"] if v.startswith(prefix)]
    if not matches:
        raise DownloadError(f"NeoForge doesn't support Minecraft {game_version}.")
    stable = [v for v in matches if "-" not in v]
    return (stable or matches)[-1]


def neoforge_profile(game_version, java_path):
    version = neoforge_version(game_version)
    folder = config.ROOT / "versions" / f"neoforge-{version}"
    profile = folder / f"neoforge-{version}.json"
    finished = folder / "installed"

    if not finished.is_file():
        name = f"neoforge-{version}-installer.jar"
        installer = config.ROOT / "installers" / name
        download(f"{MAVEN}/releases/net/neoforged/neoforge/{version}/{name}", installer, None, None)

        launcher_profiles = config.ROOT / "launcher_profiles.json"
        if not launcher_profiles.is_file():
            launcher_profiles.write_text('{"profiles": {}}')

        result = subprocess.run(
            [str(java_path), "-jar", str(installer), "--install-client", str(config.ROOT)],
            cwd=installer.parent,
            capture_output=True,
            text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if result.returncode != 0:
            raise DownloadError(f"NeoForge install failed: {(result.stdout + result.stderr)[-500:]}")
        launcher_profiles.unlink(missing_ok=True)
        finished.touch()

    with open(profile, "r") as f:
        return json.load(f)