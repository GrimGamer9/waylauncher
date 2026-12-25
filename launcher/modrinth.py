import json
from urllib.parse import urlencode

from .downloader import get_json, download

API = "https://api.modrinth.com/v2"

def search(query, game_version, loader):
    facets = [["project_type:mod"], [f"versions:{game_version}"], [f"categories:{loader}"]]
    params = {"query": query, "facets": json.dumps(facets), "limit": 20}
    if not query:
        params["index"] = "downloads"
    return get_json(f"{API}/search?{urlencode(params)}")["hits"]

def best_version(project_id, game_version, loader):
    params = {"game_versions": json.dumps([game_version]), "loaders": json.dumps([loader])}
    versions = get_json(f"{API}/project/{project_id}/version?{urlencode(params)}")
    for version in versions:
        if version["version_type"] == "release":
            return version
    if versions:
        return versions[0]
    return None

def get_version(version_id):
    version = get_json(f"https://api.modrinth.com/v2/version/{version_id}")
    return version

def download_mod(install, version):
    chosen = version["files"][0]
    for file in version["files"]:
        if file["primary"]:
            chosen = file

    path = install.game_dir() / "mods" / chosen["filename"]
    download(chosen["url"], path, chosen["hashes"]["sha1"], chosen["size"])
    return path
        
