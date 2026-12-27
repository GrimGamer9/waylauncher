import json
from urllib.parse import urlencode

from .downloader import get_json, download
from . import curseforge

API = "https://api.modrinth.com/v2"

def search(query, game_version, loader):
    facets = [["project_type:mod"], [f"versions:{game_version}"], [f"categories:{loader}"]]
    params = {"query": query, "facets": json.dumps(facets), "limit": 20}
    if not query:
        params["index"] = "downloads"
    return get_json(f"{API}/search?{urlencode(params)}")["hits"]

def best_version(project_id, game_version, loader):
    versions = get_versions(project_id, game_version, loader)
    for version in versions:
        if version["version_type"] == "release":
            return version
    if versions:
        return versions[0]
    return None

def get_version(version_id):
    version = get_json(f"https://api.modrinth.com/v2/version/{version_id}")
    return version

def get_versions(project_id, game_version, loader):
    params = {"game_versions": json.dumps([game_version]), "loaders": json.dumps([loader])}
    return get_json(f"{API}/project/{project_id}/version?{urlencode(params)}")

def download_mod(install, version):
    chosen = version["files"][0]
    for file in version["files"]:
        if file["primary"]:
            chosen = file

    if version.get("source") == "curseforge":
        title = curseforge.get_title(version["project_id"])
    else:
        title = get_json(f"{API}/project/{version['project_id']}")["title"]
    path = install.game_dir() / "mods" / chosen["filename"]
    download(chosen["url"], path, chosen["hashes"]["sha1"], chosen["size"])
    old = load_record(install).get(version["project_id"])
    if old and old["filename"] != chosen["filename"]:
        (install.game_dir() / "mods" / old["filename"]).unlink(missing_ok=True)
    record_mod(install, version, chosen["filename"], title)
    return path

def load_record(install):
    path = install.folder() / "mods.json"
    if not path.is_file():
        return {}
    with open(path, "r") as f:
        return json.load(f)

def save_record(install, record):
    path = install.folder() / "mods.json"
    with open(path, "w") as f:
        json.dump(record, f, indent=4)

def record_mod(install, version, filename, title):
    record = load_record(install)
    version_id = version["id"]
    project_id = version["project_id"]
    record[project_id] = {"version_id": version_id, "filename": filename, "title": title, "source": version.get("source", "modrinth")}
    save_record(install, record)

def forget_mod(install, filename):
    record = load_record(install)
    for project_id, entry in list(record.items()):
        if entry["filename"] == filename:
            del record[project_id]
    save_record(install, record)

def update_mods(install):
    failed = []
    for project_id, entry in load_record(install).items():
        try:
            if entry.get("source") == "curseforge":
                version = curseforge.best_version(project_id, install.game_ver, install.loader)
            else:
                version = best_version(project_id, install.game_ver, install.loader)
            if version:
                download_mod(install, version)
            else:
                failed.append(entry["filename"])
        except Exception:
            failed.append(entry["filename"])
    return failed