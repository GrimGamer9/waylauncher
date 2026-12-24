import json
import shutil
import zipfile

from . import config
from .downloader import DownloadError, download, download_all, get_json, print_progress
from .rules import allowed
from .loaders.fabric import maven_path


def fetch_version(version_id=None):
    manifest = get_json(config.VERSION_MANIFEST)
    wanted = version_id or manifest["latest"]["release"]
    for entry in manifest["versions"]:
        if entry["id"] == wanted:
            return get_json(entry["url"])
    raise DownloadError(f"Minecraft {wanted} doesn't exist.")


def extract_natives(version, natives):
    folder = config.natives_folder(version["id"])
    folder.mkdir(parents=True, exist_ok=True)
    for jar, exclude in natives:
        with zipfile.ZipFile(jar) as archive:
            for name in archive.namelist():
                if name.endswith("/") or name.startswith(tuple(exclude)):
                    continue
                archive.extract(name, folder)


def install_libraries(version, progress):
    bits = "32" if config.ARCH in ("x86", "i386", "i686") else "64"
    files, classpath, natives = [], [], []

    for library in version["libraries"]:
        if not allowed(library.get("rules")):
            continue
        downloads = library.get("downloads", {})

        artifact = downloads.get("artifact")
        if artifact:
            path = config.ROOT / "libraries" / artifact["path"]
            files.append((artifact["url"], path, artifact["sha1"], artifact["size"]))
            classpath.append(path)
        elif "url" in library:
            relative = maven_path(library["name"])
            path = config.ROOT / "libraries" / relative
            files.append((library["url"] + relative, path, library.get("sha1"), library.get("size")))
            classpath.append(path)

        # 1.12 and older ship their shit as separate jars that have to be unpacked into a folder cuz their
        # allergic to the classpath
        classifier = library.get("natives", {}).get(config.OS_NAME)
        if classifier:
            classifier = classifier.replace("${arch}", bits)
            native = downloads.get("classifiers", {}).get(classifier)
            if not native:
                raise DownloadError(f"No {classifier} natives for {library['name']}.")
            path = config.ROOT / "libraries" / native["path"]
            files.append((native["url"], path, native["sha1"], native["size"]))
            exclude = library.get("extract", {}).get("exclude", [])
            natives.append((path, exclude))

    client = version["downloads"]["client"]
    name = version["id"]
    client_path = config.ROOT / "versions" / name / f"{name}.jar"
    files.append((client["url"], client_path, client["sha1"], client["size"]))
    classpath.append(client_path)

    download_all("Downloading client and libraries...", files, progress)
    extract_natives(version, natives)
    return classpath


def copy_virtual_assets(index_id, objects):
    # old versions look their sounds up by real name, not by hash for some reason
    folder = config.ROOT / "assets" / "virtual" / index_id
    for name, item in objects.items():
        digest = item["hash"]
        source = config.ROOT / "assets" / "objects" / digest[:2] / digest
        target = folder / name
        if target.is_file():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)


def install_assets(version, progress):
    index = version["assetIndex"]
    index_path = config.ROOT / "assets" / "indexes" / f"{index['id']}.json"
    download(index["url"], index_path, index["sha1"], index["size"])

    data = json.loads(index_path.read_text(encoding="utf-8"))
    files = []
    for item in data["objects"].values():
        digest = item["hash"]
        url = f"{config.ASSET_URL}/{digest[:2]}/{digest}"
        path = config.ROOT / "assets" / "objects" / digest[:2] / digest
        files.append((url, path, digest, item["size"]))

    download_all("Downloading assets... (This might take a second)", files, progress)

    if data.get("virtual"):
        copy_virtual_assets(index["id"], data["objects"])


def install(version, progress=print_progress):
    classpath = install_libraries(version, progress)
    install_assets(version, progress)
    return classpath

def release_ids():
    manifest = get_json(config.VERSION_MANIFEST)
    return [entry["id"] for entry in manifest["versions"] if entry["type"] == "release"]

