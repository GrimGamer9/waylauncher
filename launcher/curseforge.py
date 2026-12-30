from urllib.parse import urlencode

from .downloader import get_json

API = "https://api.curseforge.com/v1"
LOADER_IDS = {"fabric": 4, "neoforge": 6}

def search(query, game_version, loader):
    params = {
        "gameId": 432,
        "classId": 6,
        "searchFilter": query,
        "gameVersion": game_version,
        "modLoaderType": LOADER_IDS[loader],
        "sortField": 2,
        "sortOrder": "desc",
        "pageSize": 20,
    }
    found = get_json(f"{API}/mods/search?{urlencode(params)}")["data"]

    results = []
    for mod in found:
        icon_url = None
        if mod.get("logo"):
            icon_url = mod["logo"]["thumbnailUrl"]
        results.append({
            "project_id": mod["id"],
            "title": mod["name"],
            "description": mod["summary"],
            "icon_url": icon_url,
        })
    return results

RELEASE_TYPES = {1: "release", 2: "beta", 3: "alpha"}

def to_version(file):
    sha1 = None
    for item in file["hashes"]:
        if item["algo"] == 1:
            sha1 = item["value"]

    dependencies = []
    for dep in file["dependencies"]:
        if dep["relationType"] == 3:
            dependencies.append({"dependency_type": "required", "version_id": None, "project_id": str(dep["modId"])})

    return {
        "source": "curseforge",
        "id": file["id"],
        "project_id": str(file["modId"]),
        "version_number": file["displayName"],
        "version_type": RELEASE_TYPES[file["releaseType"]],
        "dependencies": dependencies,
        "files": [{
            "primary": True,
            "filename": file["fileName"],
            "url": file["downloadUrl"],
            "size": file["fileLength"],
            "hashes": {"sha1": sha1},
        }],
    }

def get_title(project_id):
    return get_json(f"{API}/mods/{project_id}")["data"]["name"]

def get_versions(project_id, game_version, loader):
    params = {
        "gameVersion": game_version,
        "modLoaderType": LOADER_IDS[loader],
    }
    versionsfound = get_json(f"{API}/mods/{project_id}/files?{urlencode(params)}")["data"]
    versions = []
    for file in versionsfound:
        if file["downloadUrl"]:
            versions.append(to_version(file))
    return versions

def best_version(project_id, game_version, loader):
    versions = get_versions(project_id, game_version, loader)
    for version in versions:
        if version["version_type"] == "release":
            return version
    if versions:
        return versions[0]
    return None