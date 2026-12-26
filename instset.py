import tkinter as tk
import threading
import queue
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
from PIL import Image, ImageOps, ImageTk

from launcher.globals import Global
from ui import THEME_FIELD_BG, THEME_MUTED, BlockButton, block_icon, make_window, windowtitle
from launcher import minecraft
from launcher.modrinth import update_mods, load_record

def open_installsettings(app, install):
    window = make_window(app.root, f"{install.name} Settings", "380x330")

    tk.Label(window, text="Name").place(x=20, y=20)
    name_entry = tk.Entry(window)
    name_entry.insert(0, install.name)
    name_entry.place(x=110, y=20, width=250, height=25)

    pending_icon = {"path": None}

    tk.Label(window, text="Icon").place(x=20, y=70)
    preview = tk.Label(window, text="none", bg=THEME_FIELD_BG)
    preview.place(x=110, y=58, width=44, height=44)

    def show_preview(source):
        try:
            image = Image.open(source).convert("RGBA")
        except OSError:
            return False
        photo = ImageTk.PhotoImage(ImageOps.fit(image, (40, 40)))
        preview.config(image=photo, text="")
        preview.image = photo
        return True

    if install.icon_file().exists():
        show_preview(install.icon_file())
    else:
        preview.image = ImageTk.PhotoImage(block_icon(install.name).resize((40, 40), Image.NEAREST))
        preview.config(image=preview.image, text="")

    def pick_icon():
        path = filedialog.askopenfilename(
            parent=window,
            title="Choose an icon",
           filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.gif")],
        )
        if not path:
            return
        if show_preview(path):
            pending_icon["path"] = path
        else:
            messagebox.showerror(f"{windowtitle}", "Couldn't open that image.", parent=window)

    BlockButton(window, text="Choose image...", command=pick_icon, width=140).place(x=170, y=64)

    tk.Label(window, text="Max RAM").place(x=20, y=120)
    ram_entry = tk.Entry(window)
    ram_entry.insert(0, install.get_ram())
    ram_entry.place(x=110, y=118, width=70, height=25)

    tk.Label(window, text="Java Path").place(x=20, y=165)
    java_entry = tk.Entry(window)
    java_entry.insert(0, install.install_java or "")
    java_entry.place(x=110, y=163, width=250, height=25)
    tk.Label(window, fg=THEME_MUTED, text="Empty = automatic (recommended)").place(x=110, y=189)

    tk.Label(window, text="MC Ver").place(x=195, y=120)
    versions = minecraft.release_ids()
    version_var = tk.StringVar(value=install.game_ver)
    ttk.Combobox(window, textvariable=version_var, values=versions, state="readonly").place(x=260, y=118, width=100, height=25)

    tk.Label(window, fg=THEME_MUTED, text="Tryna find 'Modloader settings'? Check the Mods screen!").place(x=20, y=213)

    console_var = tk.BooleanVar(value=install.show_console)
    tk.Checkbutton(window, text="Show terminal while playing", variable=console_var,
                   selectcolor=THEME_FIELD_BG).place(x=20, y=240)

    def update_worker(update_queue):
        update_queue.put(update_mods(install))

    def poll_update(update_queue):
        if update_queue.empty():
            window.after(200, poll_update, update_queue)
            return
        failed = update_queue.get()
        if failed:
            messagebox.showwarning("Uh-oh!", "Some mods couldn't update with your game\nIt's best to check your mods folder before next boot, or you might crash!\n\n" + "\n".join(failed), parent=window)
        app.refresh_grid()
        window.destroy()
        
    def save():
        new_name = name_entry.get().strip()
        if not new_name:
            messagebox.showerror(f"{windowtitle}", "Give your installation a name.", parent=window)
            return
        if new_name != install.name and new_name in app.installs:
            messagebox.showerror(f"{windowtitle}", "Name taken! Please pick something else.", parent=window)
            return
        
        new_ram = ram_entry.get().strip().upper()
        if new_ram == "" or new_ram == Global.load().install_ram:
            new_ram = None
        elif not new_ram.endswith(("G", "M")) or not new_ram[:-1].isdigit():
            messagebox.showerror(f"{windowtitle}", "RAM should look like 4G or 2048M.", parent=window)
            return
        
        new_java = java_entry.get().strip() or None
        if new_java and not Path(new_java).is_file():
            messagebox.showerror(f"{windowtitle}", "That Java file doesn't exist.", parent=window)
            return

        if pending_icon["path"]:
            try:
                install.set_icon(pending_icon["path"])
            except OSError:
                messagebox.showerror(f"{windowtitle}", "Couldn't save that icon.", parent=window)
                return
            
        old_ver = install.game_ver
        install.game_ver = version_var.get()
        install.name = new_name
        install.install_ram = new_ram
        install.install_java = new_java
        install.show_console = console_var.get()
        install.save()

        if install.game_ver != old_ver and load_record(install):
            modans = messagebox.askyesno(f"{windowtitle}", "Changing your version? Ok!\nWanna update your mods to fit?", parent=window)
            if modans:
                update_queue = queue.Queue()
                threading.Thread(target=update_worker, args=(update_queue,), daemon=True).start()
                window.after(200, poll_update, update_queue)
                return

        app.refresh_grid()
        window.destroy()

    def delete():
        confirm = messagebox.askyesno(f"{windowtitle}", f"Are you sure you want to delete {install.name}?", icon="warning", parent=window)
        if not confirm:
            return
        try:
            install.delete()
        except OSError:
            messagebox.showerror(f"{windowtitle}", f"Could not delete {install.name}, Is it still running?", parent=window)
            return
        app.refresh_grid()
        window.destroy()

    def opendatshit():
        app.open_folder(install.pickafolder())

    BlockButton(window, text="DELETE", command=delete, kind="danger", width=104, height=36).place(x=20, y=274)
    BlockButton(window, text="Open folder", command=opendatshit, width=104, height=36).place(x=138, y=274)
    BlockButton(window, text="Save", command=save, kind="play", width=104, height=36).place(x=256, y=274)
