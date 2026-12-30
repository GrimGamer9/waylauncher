import tkinter as tk
from tkinter import messagebox
from pathlib import Path

from launcher import config, updater
from launcher.globals import Global
from launcher.discordrpc import set_status
from ui import THEME_MUTED, BlockButton, make_window, windowtitle, THEME_FIELD_BG


def open_globalsettings(app):
    window = make_window(app.root, "Settings", "380x300")
    settings = Global.load()

    tk.Label(window, text="Default RAM").place(x=20, y=20)
    ram_entry = tk.Entry(window)
    ram_entry.insert(0, settings.install_ram)
    ram_entry.place(x=130, y=18, width=70, height=25)

    tk.Label(window, text="Default Java").place(x=20, y=65)
    java_entry = tk.Entry(window)
    java_entry.insert(0, settings.install_java or "")
    java_entry.place(x=130, y=63, width=230, height=25)
    tk.Label(window, fg=THEME_MUTED, text="Empty = automatic (recommended)").place(x=130, y=89)

    tk.Label(window, fg=THEME_MUTED, text=f"WayLauncher v{config.APP_VERSION}").place(x=20, y=130)

    def check_updates():
        window.destroy()
        if not updater.can_updatealone():
            messagebox.showinfo(windowtitle, "Updates only work in the installed app.")
            return
        app.update_check(manual=True)

    BlockButton(window, text="Check for updates", command=check_updates, width=150, height=36).place(x=20, y=160)
    def open_data():
        app.open_folder(config.ROOT)

    BlockButton(window, text="Open data folder", command=open_data, width=150, height=36).place(x=190, y=160)

    rpc_var = tk.BooleanVar(value=settings.discord_rpc)
    tk.Checkbutton(window, text="Show what you're doing in Discord", variable=rpc_var,
                    selectcolor=THEME_FIELD_BG).place(x=75, y=205)
    
    def save():
        new_ram = ram_entry.get().strip().upper()
        if not new_ram.endswith(("G", "M")) or not new_ram[:-1].isdigit():
            messagebox.showerror(f"{windowtitle}", "RAM should look like 4G or 2048M.", parent=window)
            return

        new_java = java_entry.get().strip() or None
        if new_java and not Path(new_java).is_file():
            messagebox.showerror(f"{windowtitle}", "That Java file doesn't exist.", parent=window)
            return
        
        settings.discord_rpc = rpc_var.get()
        settings.install_ram = new_ram
        settings.install_java = new_java
        settings.save()
        if app.game_running:
            install = app.playing_install
            set_status(f"Playing Minecraft {install.game_ver} with {install.loader.capitalize()}", install.loader)
        else:
            set_status()
        window.destroy()

    BlockButton(window, text="Save", command=save, kind="play", width=104, height=36).place(x=256, y=244)
