import json
from dataclasses import dataclass, asdict

from . import config

SETTINGS_FILE = config.ROOT / "settings.json"

discord_rpc: bool = True

@dataclass
class Global:
    install_ram: str = config.MEMORY
    install_java: str | None = None
    discord_rpc: bool = True

    @classmethod
    def load(cls):
        try:
            with open(SETTINGS_FILE, "r") as f:
                return cls(**json.load(f))
        except (OSError, ValueError, TypeError):
            return cls()

    def save(self):
        SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(SETTINGS_FILE, "w") as f:
            json.dump(asdict(self), f, indent=4)