import tkinter as tk
from tkinter import messagebox

from launcher.templates import load_template, remove_favourite
from ui import BlockButton, make_window, windowtitle, scroll_frame
from launcher import config


def open_favourites(app):
    window = make_window(app.root, "Template Modlist Menu", "380x360")
    holder = tk.Frame(window)
    holder.pack(fill="both", expand=True, padx=10, pady=10)
    mod_list = scroll_frame(holder)

    if not config.tempnotify().exists():
        messagebox.showinfo("THIS WILL ONLY SHOW ONCE", "Hey! You haven't been here before!\n\nWelcome to the Template Modlist Menu.\nHere you can find mods you've added from the mods screen.\nThese mods, with your approval, will be installed to any modded install you create!\n\nCool right?", parent=window)
        config.tempnotify().touch() 

    def remove(mod):
        remove_favourite(mod["source"], mod["project_id"])
        refresh()

    def refresh():
        for widget in mod_list.winfo_children():
            widget.destroy()

        mods = load_template()
        if not mods:
            tk.Label(mod_list, text="No mods!\nGo to the mods screen to add some!").pack(pady=10)

        for mod in mods:
            row = tk.Frame(mod_list)
            row.pack(fill="x", pady=2)
            BlockButton(row, text="Remove", kind="danger", width=80, command=lambda m=mod: remove(m)).pack(side="right")
            tk.Label(row, text=mod["title"]).pack(side="left", padx=5)

    refresh()