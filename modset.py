import tkinter as tk
from tkinter import messagebox, ttk
from pathlib import Path
import threading
import queue
import io
from PIL import Image, ImageTk
from concurrent.futures import ThreadPoolExecutor

from launcher import config, updater, curseforge, modrinth
from launcher.modrinth import search, best_version, download_mod, get_version, forget_mod, get_versions, load_record
from ui import (THEME_MUTED, BlockButton, make_window, windowtitle,
                scroll_frame, THEME_PANEL, THEME_BOLD, THEME_FIELD_BG)
from launcher.downloader import open_url
from launcher.templates import add_favourite, install_version, load_template

icon_pool = ThreadPoolExecutor(max_workers=4)
version_pool = ThreadPoolExecutor(max_workers=4)
# kill me now why does ram not auto free itself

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
            if load_template() and messagebox.askyesno(windowtitle, "Add your favourite mods to this install?", parent=app.root):
                app.add_template(install)
            else:
                open_modset(app, install)

        BlockButton(picker, text="Confirm", command=confirm, kind="play").pack(pady=10)
        return
    window = make_window(app.root, f"{install.name} Mod Settings", "760x500")
    window.unbind_class("TCombobox", "<MouseWheel>")

    left = tk.Frame(window, width=240)
    left.pack(side="left", fill="y", padx=(10, 0), pady=10)
    left.pack_propagate(False)
    right = tk.Frame(window)
    right.pack(side="left", fill="both", expand=True, padx=(4, 10), pady=10)

    mods_folder = install.game_dir() / "mods"
    mods_folder.mkdir(parents=True, exist_ok=True)
    tk.Label(left, text="Installed mods", font=THEME_BOLD).pack(anchor="w")
    mod_list = scroll_frame(left)

    def refresh_mods():
        for widget in mod_list.winfo_children():
            widget.destroy()

        installedmods = list(mods_folder.glob("*.jar"))
        if not installedmods:
            tk.Label(mod_list, text="No mods yet.\nInstall from the right ->").pack(anchor="w", padx=10)

        titles = {}
        for entry in load_record(install).values():
            titles[entry["filename"]] = entry.get("title")

        def delete_mod(file):
            answer = messagebox.askyesno(f"{windowtitle}", f"Do you want to delete {file.name}?", parent=window)
            if answer:
                try:
                    file.unlink()
                    forget_mod(install, file.name)
                except OSError:
                    messagebox.showerror(f"{windowtitle}", "Couldn't even touch the file, you still got the game open?", parent=window)
                refresh_mods()
            
        for mod in installedmods:
            row = tk.Frame(mod_list)
            row.pack(fill="x")

            short = titles.get(mod.name) or mod.name
            if len(short) > 22:
                short = short[:21] + "..."
            BlockButton(row, text="Delete", command=lambda f=mod: delete_mod(f), kind="danger", width=60).pack(side="right")
            tk.Label(row, text=short).pack(side="left", padx=5)

    refresh_mods()

    def install_worker(version, install_queue):
        try:
            install_version(install, version)
            install_queue.put("done")
        except Exception as error:
            install_queue.put(str(error))

    def poll_install(install_queue, button):
        if install_queue.empty():
            window.after(200, poll_install, install_queue, button)
            return
        message = install_queue.get()
        busy["install"] = False
        update_sources()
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

    def start_install(mod, button, picker):
        if search_button.state == "disabled":
            return
        index = picker.current()
        if index == -1:
            return
        version = picker.versions[index]
        search_button.config(state="disabled")
        button.config(text="Wait...", state="disabled")
        busy["install"] = True
        update_sources()
        install_queue = queue.Queue()
        threading.Thread(target=install_worker, args=(version, install_queue), daemon=True).start()
        window.after(200, poll_install, install_queue, button)

    search_box = tk.Entry(right)
    search_box.pack(fill="x")
    search_box.bind("<Return>", lambda event: do_search())

    normal_colour = search_box.cget("fg")
    search_box.insert(0, "Search...")
    search_box.config(fg=THEME_MUTED)

    def clear_hint(event):
        if search_box.cget("fg") == THEME_MUTED:
            search_box.delete(0, "end")
            search_box.config(fg=normal_colour)

    def show_hint(event):
        if not search_box.get():
            search_box.insert(0, "Search...")
            search_box.config(fg=THEME_MUTED)

    search_box.bind("<FocusIn>", clear_hint)
    search_box.bind("<FocusOut>", show_hint)

    def version_worker(module, project_id, version_queue):
        try:
            versions = module.get_versions(project_id, install.game_ver, install.loader)
            for version in versions:
                version.pop("changelog", None)
            version_queue.put(versions)
        except Exception:
            version_queue.put([])

    def poll_versions(version_queue, picker):
        if not picker.winfo_exists():
            return
        if version_queue.empty():
            window.after(200, poll_versions, version_queue, picker)
            return
        versions = version_queue.get()
        if not versions:
            picker.set("None found")
            return
        names = []
        for version in versions:
            name = version["version_number"].replace(f"mc{install.game_ver}-", "")
            names.append(name)
        picker.config(values=names)
        picker.versions = versions
        picker.current(0)

    def search_worker(text, search_queue):
        try:            
            search_queue.put(source["module"].search(text, install.game_ver, install.loader))
        except Exception as error:
            search_queue.put(str(error))

    def icon_worker(url, icon_queue):
        try:
            with open_url(url) as response:
                image = Image.open(io.BytesIO(response.read())).convert("RGBA")
            icon_queue.put(image.resize((64, 64)))
        except Exception:
            icon_queue.put(None)

    def poll_icon(icon_queue, icon_box):
        if not icon_box.winfo_exists():
            return
        if icon_queue.empty():
            window.after(200, poll_icon, icon_queue, icon_box)
            return
        image = icon_queue.get()
        if image is None:
            tk.Label(icon_box, text="?").pack(expand=True)
            return
        photo = ImageTk.PhotoImage(image)
        label = tk.Label(icon_box, image=photo, borderwidth=0)
        label.image = photo
        label.pack()

    def favourite(source, mod, button):
        if not config.temphelp().exists():
            messagebox.showinfo("THIS WILL ONLY SHOW ONCE", "Hey! You just pressed a mod's TM button.\nThis places a mod inside your Template Modlist. (Hence the TM!)\n\nGo learn more about it in the TM Menu!\n(The star button on the main screen)", parent=window)
            config.temphelp().touch()
        add_favourite(source, mod["project_id"], mod["title"])
        button.config(state="disabled", text="Added")

    def poll_search(search_queue):
        if search_queue.empty():
            window.after(200, poll_search, search_queue)
            return
        results = search_queue.get()
        busy["search"] = False
        update_sources()
        if isinstance(results, str):
            messagebox.showerror(f"{windowtitle}", "Search failed, Check your internet and try again", parent=window)
            return
        for widget in results_box.winfo_children():
            widget.destroy()
            results_box.master.yview_moveto(0)
        for mod in results:
            card = tk.Frame(results_box, bg=THEME_PANEL)
            card.pack(fill="x", padx=(0, 4), pady=3)

            icon_box = tk.Frame(card, width=64, height=64, bg=THEME_FIELD_BG)
            icon_box.pack(side="left", padx=6, pady=6)
            icon_box.pack_propagate(False)

            controls = tk.Frame(card, bg=THEME_PANEL)
            controls.pack(side="right", padx=6)

            picker = ttk.Combobox(controls, state="readonly", width=18)
            picker.set("Loading...")
            picker.pack()

            version_queue = queue.Queue()
            version_pool.submit(version_worker, source["module"], mod["project_id"], version_queue)
            window.after(200, poll_versions, version_queue, picker)

            row = tk.Frame(controls, bg=THEME_PANEL)
            row.pack(pady=(4, 0))

            site = source["module"].__name__.split(".")[-1]
            fav = BlockButton(row, text="Add to TM", width=80)
            fav.config(command=lambda s=site, m=mod, b=fav: favourite(s, m, b))
            fav.pack(side="left", padx=(0, 4))

            button = BlockButton(row, text="Install", kind="play", width=60)
            button.config(command=lambda m=mod, b=button, p=picker: start_install(m, b, p))
            button.pack(side="left")

            info = tk.Frame(card, bg=THEME_PANEL)
            info.pack(side="left", fill="x", expand=True)

            short = mod["title"]
            if len(short) > 35:
                short = short[:34] + "..."
            tk.Label(info, text=short, bg=THEME_PANEL, font=THEME_BOLD).pack(anchor="w")
            desc = mod["description"]
            if len(desc) > 90:
                desc = desc[:89] + "..."
            tk.Label(info, text=desc, bg=THEME_PANEL, fg=THEME_MUTED, font=("Segoe UI", -11), wraplength=240, justify="left").pack(anchor="w")

            if mod["icon_url"]:
                icon_queue = queue.Queue()
                icon_pool.submit(icon_worker, mod["icon_url"], icon_queue)
                window.after(200, poll_icon, icon_queue, icon_box)
            else:
                tk.Label(icon_box, text="?").pack(expand=True)


    def do_search():
        if busy["search"]:
            return
        busy["search"] = True
        update_sources()
        text = search_box.get()
        if search_box.cget("fg") == THEME_MUTED:
            text = ""
        search_queue = queue.Queue()
        threading.Thread(target=search_worker, args=(text, search_queue), daemon=True).start()
        window.after(200, poll_search, search_queue)

    source = {"module": modrinth}
    busy = {"search": False, "install": False}

    def update_sources():
        state = "disabled" if busy["search"] or busy["install"] else "normal"
        modrinth_button.config(state=state)
        curseforge_button.config(state=state)

    def set_source(module):
        source["module"] = module
        modrinth_button.kind = "play" if module == modrinth else "stone"
        curseforge_button.kind = "play" if module == curseforge else "stone"
        modrinth_button.draw()
        curseforge_button.draw()
        do_search()

    row = tk.Frame(right)
    row.pack(fill="x", pady=2)

    search_button = BlockButton(row, text="Search", command=do_search, width=60)
    search_button.pack(side="left")

    curseforge_button = BlockButton(row, text="CurseForge", command=lambda: set_source(curseforge), width=90)
    # curseforge_button.pack(side="right")
    modrinth_button = BlockButton(row, text="Modrinth", command=lambda: set_source(modrinth), kind="play", width=90)
    modrinth_button.pack(side="right", padx=4)

    results_box = scroll_frame(right)    