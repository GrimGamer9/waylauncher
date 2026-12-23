@echo off
cd /d "%~dp0"
if not exist BUILDAPP mkdir BUILDAPP
py -m PyInstaller --noconfirm --onedir --windowed --name WayLauncher --distpath BUILDAPP/dist --workpath BUILDAPP/build --specpath BUILDAPP --add-data "../launcher/assets;launcher/assets" gui.py
pause