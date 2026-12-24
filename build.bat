@echo off
cd /d "%~dp0"
if not exist BUILDAPP mkdir BUILDAPP
py -m PyInstaller --noconfirm --onedir --windowed --name WayLauncher --icon="..\launcher\assets\wlapp.ico" --distpath BUILDAPP/dist --workpath BUILDAPP/build --specpath BUILDAPP --add-data "../launcher/assets;launcher/assets" gui.py
for /f %%v in ('python -c "from launcher import config; print(config.APP_VERSION)"') do set VERSION=%%v
"%ProgramFiles%\Inno Setup 7\ISCC.exe" /DAppVersion=%VERSION% installer.iss
pause