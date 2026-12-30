import platform
from pathlib import Path
import sys

if getattr(sys, "frozen", False):
    APP_DIR = Path(sys.executable).resolve().parent
else:
    APP_DIR = Path(__file__).resolve().parent.parent

ROOT = APP_DIR / "mcdata"

APP_VERSION =  "0.2.0-beta.1"

VERSION_MANIFEST = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
JAVA_MANIFEST = (
    "https://launchermeta.mojang.com/v1/products/java-runtime/"
    "2ec0cc96c44e5a76b9c8b7c39df7210883d12871/all.json"
)
ASSET_URL = "https://resources.download.minecraft.net"

USER_AGENT = f"GrimGamer9/waylauncher/{APP_VERSION}"

# None on anything Mojang doesn't make Java for, java.platform_key() complains about it
OS_NAME = {"Windows": "windows", "Darwin": "osx", "Linux": "linux"}.get(platform.system())
ARCH = platform.machine().lower()

MEMORY = "4G"
LOADERS = ["fabric", "neoforge"]

# From the app registration. It's public, not a secret.
CLIENT_ID = "f92e7633-615a-4c4e-8e4c-c62770dc215c"
ACCOUNT_FILE = ROOT / "account.json"
DOWNLOAD_THREADS = 8

def cfapikey() -> Path:
    return ROOT / "CFAPI.KEY"

try:
    from ._secrets import CURSEFORGE_KEY
except ImportError:
    if cfapikey().exists():
        cfkey = cfapikey().read_text().strip()
        CURSEFORGE_KEY = cfkey
    else:
        CURSEFORGE_KEY = ""

def natives_folder(version_id):
    return ROOT / "natives" / version_id

def beta_file() -> Path:
    return ROOT / "beta_seen"

def temphelp() -> Path:
    return ROOT / "favorite_notified"

def tempnotify() -> Path:
    return ROOT / "notified_template_ui"
        
