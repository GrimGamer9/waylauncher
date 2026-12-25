#!/bin/sh
cd "$(dirname "$0")"
python3 -m PyInstaller --noconfirm --onedir --windowed --name WayLauncher --distpath BUILDAPP/dist --workpath BUILDAPP/build --specpath BUILDAPP --add-data "../launcher/assets:launcher/assets" --hidden-import PIL._tkinter_finder gui.py
tar -czf BUILDAPP/WayLauncher-linux-x86_64.tar.gz -C BUILDAPP/dist WayLauncher
