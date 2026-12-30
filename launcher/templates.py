import json

from . import config, curseforge, modrinth
from .modrinth import get_version, download_mod

TEMPLATE_FILE = config.ROOT / "template.json"


def load_template():
    try:
        with open(TEMPLATE_FILE, "r") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def save_template(mods):
    TEMPLATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(TEMPLATE_FILE, "w") as f:
        json.dump(mods, f, indent=4)

def add_favourite(source, project_id, title):
    mods = load_template()
    for mod in mods:
        if mod["project_id"] == project_id and mod["source"] == source:
            return

    add = {
        "source": source,
        "project_id": project_id,
        "title": title
    }
    mods.append(add)
    save_template(mods)

def do_install(install, mod, site):
    needed = site.best_version(mod["project_id"], install.game_ver, install.loader)
    if not needed:
        raise ValueError("There is no compatible version for this install.")
    install_version(install, needed)


def install_version(install, version):
    site = curseforge if version.get("source") == "curseforge" else modrinth
    for dep in version["dependencies"]:
        if dep["dependency_type"] == "required":
            if dep["version_id"]:
                install_version(install, get_version(dep["version_id"]))
            elif dep["project_id"]:
                do_install(install, dep, site)
    download_mod(install, version)

def apply_template(install):
    failed = []
    mods = load_template()
    for mod in mods:
        site = curseforge if mod["source"] == "curseforge" else modrinth
        try:
            do_install(install, mod, site)
        except Exception:
            failed.append(mod["title"])
    return failed

def remove_favourite(source, project_id):
    mods = load_template()
    new = []
    for mod in mods:
        if not (mod["source"] == source and mod["project_id"] == project_id):
            new.append(mod)

    save_template(new)
