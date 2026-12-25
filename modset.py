import tkinter as tk
from tkinter import messagebox
from pathlib import Path
import threading
import queue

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
            raise ValueError("There is no compatible version for this install.")
        install_version(needed)

    def install_version(version):
        for dep in version["dependencies"]:
            if dep["dependency_type"] == "required":
                if dep["version_id"]:
                    install_version(get_version(dep["version_id"]))
                elif dep["project_id"]:
                    do_install(dep)
        download_mod(install, version)

    def install_worker(mod, install_queue):
        try:
            do_install(mod)
            install_queue.put("done")
        except Exception as error:
            install_queue.put(str(error))

    def poll_install(install_queue):
        if install_queue.empty():
            window.after(200, poll_install, install_queue)
            return
        message = install_queue.get()
        if message == "done":
            messagebox.showinfo(f"{windowtitle}", "Mod installed!", parent=window)
        else:
            messagebox.showerror(f"{windowtitle}", message, parent=window)

    def start_install(mod):
        install_queue = queue.Queue()
        threading.Thread(target=install_worker, args=(mod, install_queue), daemon=True).start()
        window.after(200, poll_install, install_queue)

    search_box = tk.Entry(right)
    search_box.pack(fill="x")

    def search_worker(text, search_queue):
        search_queue.put(search(text, install.game_ver, install.loader))

    def poll_search(search_queue):
        if search_queue.empty():
            window.after(200, poll_search, search_queue)
            return
        results = search_queue.get()
        for widget in results_box.winfo_children():
            widget.destroy()
        for mod in results[:12]:
            row = tk.Frame(results_box)
            row.pack(fill="x")
            tk.Label(row, text=mod["title"]).pack(side="left", padx=5)
            BlockButton(row, text="Install", command=lambda m=mod: start_install(m), width=60).pack(side="right")

    def do_search():
        search_queue = queue.Queue()
        threading.Thread(target=search_worker, args=(search_box.get(), search_queue), daemon=True).start()
        window.after(200, poll_search, search_queue)

    BlockButton(right, text="Search", command=do_search, width=60).pack(anchor="w")

    results_box = tk.Frame(right)
    results_box.pack(fill="both", expand=True)