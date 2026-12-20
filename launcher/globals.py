from dataclasses import dataclass
from . import config

@dataclass
class Global:
    install_ram: str = config.MEMORY
    install_java: str = "C:\\Program Files\\Java\\jdk-totallylegitjava21\\bin\\java.exe"