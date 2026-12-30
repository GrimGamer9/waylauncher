import os
import re
import subprocess

from . import config
from .rules import allowed
from .globals import Global

running = None

def fill_arguments(arguments, values):
    result = []
    for argument in arguments:
        if isinstance(argument, dict):
            if not allowed(argument["rules"]):
                continue
            argument = argument["value"]

        parts = [argument] if isinstance(argument, str) else argument
        for part in parts:
            result.append(re.sub(
                r"\$\{(\w+)\}",
                lambda match: str(values.get(match[1], match[0])),
                part,
            ))
    return result


def jvm_arguments(version, values):
    if "arguments" in version:
        return fill_arguments(version["arguments"]["jvm"], values)
    # old versions don't list any, these are the usual ones
    return fill_arguments([
        "-Djava.library.path=${natives_directory}",
        "-Dminecraft.launcher.brand=${launcher_name}",
        "-Dminecraft.launcher.version=${launcher_version}",
        "-cp",
        "${classpath}",
    ], values)


def game_arguments(version, values):
    if "arguments" in version:
        return fill_arguments(version["arguments"]["game"], values)
    return fill_arguments(version["minecraftArguments"].split(), values)


def launch(version, java_path, classpath, install, session=None):
    game_dir = install.game_dir()
    natives_dir = config.natives_folder(version["id"])
    game_dir.mkdir(parents=True, exist_ok=True)
    install.alert_file().unlink(missing_ok=True)
    natives_dir.mkdir(parents=True, exist_ok=True)

    values = {
        "classpath": os.pathsep.join(str(path) for path in classpath),
        "classpath_separator": os.pathsep,
        "library_directory": config.ROOT / "libraries",
        "natives_directory": natives_dir,
        "launcher_name": "WayLauncher",
        "launcher_version": "0.1",
        "version_name": version["id"],
        "version_type": version["type"],
        "game_directory": game_dir,
        "assets_root": config.ROOT / "assets",
        "assets_index_name": version["assetIndex"]["id"],
        "game_assets": config.ROOT / "assets" / "virtual" / version["assetIndex"]["id"],
        "user_properties": "{}",
        # Placeholders for demo mode, the real values come in below when signed in
        "auth_player_name": "Player",
        "auth_uuid": "0" * 32,
        "auth_access_token": "0",
        "auth_xuid": "0",
        "clientid": "0",
        "user_type": "msa",
    }

    if session:
        values["auth_player_name"] = session["name"]
        values["auth_uuid"] = session["uuid"]
        values["auth_access_token"] = session["access_token"]

    command = [
        str(install.install_java or Global.load().install_java or java_path),
        f"-Xmx{install.get_ram()}",
        *jvm_arguments(version, values),
        version["mainClass"],
        *game_arguments(version, values),
    ]
    if not session:
        command.append("--demo")  # without a login it's nerf or nothing.. i mean demo

    print(f"Starting Minecraft {version['id']}...")
    flag = "CREATE_NEW_CONSOLE" if install.show_console else "CREATE_NO_WINDOW"
    global running
    running = subprocess.Popen(command, cwd=game_dir, creationflags=getattr(subprocess, flag, 0))
    running.wait()
    running = None

def stop():
    if running:
        running.kill()
