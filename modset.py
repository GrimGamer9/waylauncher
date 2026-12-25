import tkinter as tk
from tkinter import messagebox
from pathlib import Path

from launcher import config, updater
from launcher.modrinth import search, best_version, download_mod, get_version
from ui import THEME_MUTED, BlockButton, make_window, windowtitle

def open_modset(app, install):
    if install.loader == "vanilla":
        messagebox.showerror(f"{windowtitle}", "This is a Vanilla install! Install a mod loader?", parent=app.root)
        return
    window = make_window(app.root, f"{install.name} Mod Settings", "680x500")
    
    left = tk.Frame(window)
    left.pack(side="left", fill="both", expand=True, padx=10, pady=10)
    right = tk.Frame(window)
    right.pack(side="right", fill="both", expand=True, padx=10, pady=10)

    mods_folder = install.game_dir() / "mods"
    mods_folder.mkdir(parents=True, exist_ok=True)

    installedmods = list(mods_folder.glob("*.jar"))
    if not installedmods:
        tk.Label(left, text="No mods yet.\nInstall from the right ->").pack(anchor="w", padx=10)

    for file in installedmods:
        tk.Label(left, text=file.name).pack(anchor="w", padx=10)

    def do_install(mod):
        needed = best_version(mod["project_id"], install.game_ver, install.loader)
        if not needed:
            messagebox.showerror(f"{windowtitle}", "There is no compatible version for this install.", parent=window)
            return
        install_version(needed)

    def install_version(version):
        for dep in version["dependencies"]:
            if dep["dependency_type"] == "required":
                if dep["version_id"]:
                    install_version(get_version(dep["version_id"]))
                elif dep["project_id"]:
                    do_install(dep)
        download_mod(install, version)

    search_box = tk.Entry(right)
    search_box.pack(fill="x")
    def do_search():
        results = search(search_box.get(), install.game_ver, install.loader)
        for widget in results_box.winfo_children():
            widget.destroy()
        for mod in results[:12]:
            row = tk.Frame(results_box)
            row.pack(fill="x")
            tk.Label(row, text=mod["title"]).pack(side="left", padx=5)
            BlockButton(row, text="Install", command=lambda m=mod: do_install(m), width=60).pack(side="right")

    BlockButton(right, text="Search", command=do_search, width=60).pack(anchor="w")

    results_box = tk.Frame(right)
    results_box.pack(fill="both", expand=True)