import json
import uuid
from dataclasses import dataclass, asdict
from pathlib import Path
from PIL import Image, ImageOps 
import shutil

from . import config
from .globals import Global

library = config.ROOT / "installations"
library.mkdir(parents=True, exist_ok=True)

@dataclass
class Install:
    install_id: str 
    game_ver: str 
    name: str 
    install_ram: str | None = None
    install_java: str | None = None
    loader: str = "vanilla"

    def get_ram(self) -> str:
        if self.install_ram is None:
            return Global().install_ram
        return self.install_ram

    def get_java(self) -> str:
        if self.install_java is None:
            return Global().install_java
        return self.install_java

    def folder(self) -> Path:
        return library / self.install_id

    def info_file(self) -> Path:
        return self.folder() / "installation.json"

    def alert_file(self) -> Path:
        return self.folder() / "play_to_create_minecraft_folder.wl"
    
    def game_dir(self) -> Path:
        return self.folder() / "minecraft"

    def save(self) -> None:
        self.folder().mkdir(parents=True, exist_ok=True)
        if not self.game_dir().exists():
            self.alert_file().touch()
        with open(self.info_file(), "w") as f:
            json.dump(asdict(self), f, indent=4)
        
        

    @classmethod
    def load(cls, path):
        with open(path, "r") as f:
            data = json.load(f)
        return cls(**data)

    def icon_file(self) -> Path:
        return self.folder() / "icon.png"

    def set_icon(self, source_path) -> None:
        image = Image.open(source_path).convert("RGBA")
        image = ImageOps.fit(image, (96, 96))
        image.save(self.icon_file(), optimize=True)

    def delete(self) -> None:
        shutil.rmtree(self.folder())

def load_all():
    installs = []
    for file in library.glob("*/installation.json"):
        installs.append(Install.load(file))
    return installs

def create_install(name, game_ver):
    install = Install(str(uuid.uuid4()), game_ver, name)
    install.save()
    return install