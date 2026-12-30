import tkinter as tk
from tkinter import messagebox

from launcher.templates import load_template, remove_favourite
from ui import BlockButton, make_window, windowtitle, scroll_frame


def open_favourites(app):
    if not load_template():
        messagebox.showerror(windowtitle, "No favourite mods yet! Add some from a Mods screen.", parent=app.root)
        return

    window = make_window(app.root, "Favourite Mods", "380x360")
    holder = tk.Frame(window)
    holder.pack(fill="both", expand=True, padx=10, pady=10)
    mod_list = scroll_frame(holder)

    def remove(mod):
        remove_favourite(mod["source"], mod["project_id"])
        refresh()

    def refresh():
        for widget in mod_list.winfo_children():
            widget.destroy()

        mods = load_template()
        if not mods:
            tk.Label(mod_list, text="No favourites left.").pack(pady=10)

        for mod in mods:
            row = tk.Frame(mod_list)
            row.pack(fill="x", pady=2)
            BlockButton(row, text="Remove", kind="danger", width=80, command=lambda m=mod: remove(m)).pack(side="right")
            tk.Label(row, text=mod["title"]).pack(side="left", padx=5)

    refresh()