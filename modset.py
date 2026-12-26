import tkinter as tk
from tkinter import messagebox, ttk
from pathlib import Path
import threading
import queue

from launcher import config, updater
from launcher.modrinth import search, best_version, download_mod, get_version, forget_mod
from ui import THEME_MUTED, BlockButton, make_window, windowtitle

def open_modset(app, install):
    if install.loader == "vanilla":
        picker = make_window(app.root, "Add a mod loader", "300x130")
        tk.Label(picker, text="Pick a loader to use mods:").pack(pady=8)
        choice = tk.StringVar(value=config.LOADERS[0])
        ttk.Combobox(picker, textvariable=choice, values=config.LOADERS, state="readonly").pack()

        def confirm():
            install.loader = choice.get()
            install.save()
            app.refresh_grid()
            picker.destroy()
            open_modset(app, install)

        BlockButton(picker, text="Confirm", command=confirm, kind="play").pack(pady=10)
        return
    window = make_window(app.root, f"{install.name} Mod Settings", "680x500")
    
    left = tk.Frame(window)
    left.pack(side="left", fill="both", expand=True, padx=10, pady=10)
    right = tk.Frame(window)
    right.pack(side="right", fill="both", expand=True, padx=10, pady=10)

    mods_folder = install.game_dir() / "mods"
    mods_folder.mkdir(parents=True, exist_ok=True)

    def refresh_mods():
        for widget in left.winfo_children():
            widget.destroy()

        installedmods = list(mods_folder.glob("*.jar"))
        if not installedmods:
            tk.Label(left, text="No mods yet.\nInstall from the right ->").pack(anchor="w", padx=10)

        def delete_mod(file):
            answer = messagebox.askyesno(f"{windowtitle}", f"Do you want to delete {file.name}?", parent=window)
            if answer:
                try:
                    file.unlink()
                    forget_mod(install, file.name)
                except OSError:
                    messagebox.showerror(f"{windowtitle}", "Couldn't even touch the file, you still got the game open?", parent=window)
                refresh_mods()
            
        for mod in installedmods[:12]:
            row = tk.Frame(left)
            row.pack(fill="x")
            BlockButton(row, text="Delete", command=lambda f=mod: delete_mod(f), kind="danger", width=60).pack(side="right")
            tk.Label(row, text=mod.name).pack(side="left", padx=5)

    refresh_mods()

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

    def poll_install(install_queue, button):
        if install_queue.empty():
            window.after(200, poll_install, install_queue, button)
            return
        message = install_queue.get()
        refresh_mods()
        if message == "done":
            if button.winfo_exists():
                button.config(text="Done")
            search_button.config(state="normal")
        else:
            messagebox.showerror(f"{windowtitle}", message, parent=window)
            if button.winfo_exists():
                button.config(text="Install", state="normal")
            search_button.config(state="normal")

    def start_install(mod, button):
        if search_button.state == "disabled":
            return
        search_button.config(state="disabled")
        button.config(text="Wait...", state="disabled")
        install_queue = queue.Queue()
        threading.Thread(target=install_worker, args=(mod, install_queue), daemon=True).start()
        window.after(200, poll_install, install_queue, button)

    search_box = tk.Entry(right)
    search_box.pack(fill="x")
    search_box.bind("<Return>", lambda event: do_search())

    def search_worker(text, search_queue):
        try:            
            search_queue.put(search(text, install.game_ver, install.loader))
        except Exception as error:
            search_queue.put(str(error))

    def poll_search(search_queue):
        if search_queue.empty():
            window.after(200, poll_search, search_queue)
            return
        results = search_queue.get()
        if isinstance(results, str):
            messagebox.showerror(f"{windowtitle}", "Search failed, Check your internet and try again", parent=window)
            return
        for widget in results_box.winfo_children():
            widget.destroy()
        for mod in results[:12]:
            row = tk.Frame(results_box)
            row.pack(fill="x")

            button = BlockButton(row, text="Install", kind="play", width=60)
            button.config(command=lambda m=mod, b=button: start_install(m, b))
            button.pack(side="right")

            short = mod["title"]
            if len(short) > 35:
                short = short[:34] + "..."
            tk.Label(row, text=short).pack(side="left", padx=5)

    def do_search():
        
        search_queue = queue.Queue()
        threading.Thread(target=search_worker, args=(search_box.get(), search_queue), daemon=True).start()
        window.after(200, poll_search, search_queue)

    search_button = BlockButton(right, text="Search", command=do_search, width=60)
    search_button.pack(anchor="w", pady=2)

    results_box = tk.Frame(right)
    results_box.pack(fill="both", expand=True)