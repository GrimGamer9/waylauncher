from ..downloader import DownloadError, get_json

FABRIC_META = "https://meta.fabricmc.net/v2/versions/loader"

def fabric_profile(game_version):
    entries = get_json(f"{FABRIC_META}/{game_version}")
    if not entries:
        raise DownloadError(f"Fabric doesn't support Minecraft {game_version}.")

    stable = [entry for entry in entries if entry["loader"]["stable"]]
    loader_version = (stable or entries)[0]["loader"]["version"]
    return get_json(f"{FABRIC_META}/{game_version}/{loader_version}/profile/json")


def library_key(library):
    parts = library["name"].split(":")
    return ":".join(parts[:2] + parts[3:])


def merge_version(vanilla, child):
    merged = dict(vanilla)
    merged["mainClass"] = child["mainClass"]

    child_keys = {library_key(library) for library in child["libraries"]}
    kept = [library for library in vanilla["libraries"] if library_key(library) not in child_keys]
    merged["libraries"] = child["libraries"] + kept

    merged["arguments"] = {
        key: vanilla["arguments"].get(key, []) + child.get("arguments", {}).get(key, [])
        for key in ("jvm", "game")
    }
    return merged

def maven_path(name):
    group, artifact, version = name.split(":")
    folder = group.replace(".", "/")
    return f"{folder}/{artifact}/{version}/{artifact}-{version}.jar"
