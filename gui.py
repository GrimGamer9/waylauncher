# Designed with https://visualtkinter.com - paste this file into File > Import there to edit it visually
import queue
import sys
import os
import threading
import webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageOps, ImageTk
import subprocess

from launcher import auth, game, minecraft, runner, config, updater
from launcher.globals import Global
from launcher.installation import load_all, create_install
from launcher.downloader import DownloadError

APP_DIR = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent

# my name is grim and i suck at coding
THEME_BG = "#e2b3ff"
THEME_FG = "#1a1a1a"
THEME_ACCENT = "#2a7de1"
THEME_ACCENT_FG = "#ffffff"
THEME_FIELD_BG = "#ffffff"
THEME_FONT = ("Helvetica", 10)


def apply_theme(root):
# global theme
    root.configure(bg=THEME_BG)
    root.option_add("*background", THEME_BG)
    root.option_add("*foreground", THEME_FG)
    root.option_add("*font", THEME_FONT)
    root.option_add("*Entry.background", THEME_FIELD_BG)
    root.option_add("*Text.background", THEME_FIELD_BG)
    root.option_add("*Listbox.background", THEME_FIELD_BG)
    root.option_add("*Button.background", THEME_ACCENT)
    root.option_add("*Button.foreground", THEME_ACCENT_FG)
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure(".", background=THEME_BG, foreground=THEME_FG, fieldbackground=THEME_FIELD_BG, font=THEME_FONT)
    style.configure("Green.Horizontal.TProgressbar", background="#2ecc40")

windowtitle = f"WayLauncher Pre-Alpha {config.APP_VERSION}"

class Application:
    def __init__(self, root):
        self.root = root
        root.title(windowtitle)
        root.geometry("680x580")
        root.resizable(False, False)
        apply_theme(root)
        assets_folder = Path(__file__).parent / "launcher" / "assets"

        self.messages = queue.Queue()

        self.installs = {install.name: install for install in load_all()}

        self.logo = tk.Label(root)
        self.logo.place(x=0, y=5, width=680, height=63)
        try:
            self.logo_image = ImageTk.PhotoImage(Image.open(assets_folder / "waylogo.png").resize((112, 63)))
            self.logo.config(image=self.logo_image)
        except OSError:
            self.logo.config(text="WayLauncher", font=("Helvetica", 16))

        self.settings_icon = tk.PhotoImage(file=assets_folder / "setico.png")
        self.mods_icon = tk.PhotoImage(file=assets_folder / "modico.png")

        self.w_new = tk.Button(root, text="Create Install", command=self.on_new_install)
        self.w_new.place(x=420, y=540, width=120, height=30)

        self.play_buttons = []
        self.build_grid_area()

        # Added by hand, not part of the visualtkinter design
        self.status = tk.Label(root, text="Ready", anchor="w")
        self.status.place(x=10, y=475, width=660, height=20)

        self.progress = ttk.Progressbar(root, maximum=1, value=0, style="Green.Horizontal.TProgressbar")
        self.progress.place(x=10, y=503, width=660, height=20)

        self.account = tk.Label(root, anchor="w")
        self.account.place(x=10, y=540, width=300, height=30)

        self.w_sign_in = tk.Button(root, text="Sign in", command=self.on_sign_in)
        self.w_sign_in.place(x=550, y=540, width=120, height=30)

        self.show_account()
        self.refresh_grid()

        if updater.can_updatealone():
            self.update_check()

        if not config.beta_file().exists():
            messagebox.showinfo("THIS WILL ONLY SHOW ONCE", "Hi, You are using a Pre-Alpha version of WayLauncher\n\nDo not distribute this software nor its code elsewhere\nPlease report any bugs to Grim\n\nThis is a incomplete build.\nAll planned release features are not yet implemented.")
            config.beta_file().touch()

    def show_account(self):
        account = auth.load_account()
        if account:
            self.account.config(text=f"Signed in as {account['name']}")
            self.w_sign_in.config(text="Sign out", command=self.on_sign_out)
        else:
            self.account.config(text="Not signed in (demo mode)")
            self.w_sign_in.config(text="Sign in", command=self.on_sign_in)

    def build_grid_area(self):
        holder = tk.Frame(self.root)
        holder.place(x=10, y=75, width=660, height=390)

        self.canvas = tk.Canvas(holder, highlightthickness=0)
        scrollbar = ttk.Scrollbar(holder, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.grid_frame = tk.Frame(self.canvas)
        self.canvas.create_window((0, 0), window=self.grid_frame, anchor="nw")

        self.grid_frame.bind("<Configure>", self.update_scroll_region)
        self.canvas.bind_all("<MouseWheel>", self.on_mousewheel)

    def build_card(self, install):
        card = tk.Frame(self.grid_frame, width=120, height=185, bg=THEME_FIELD_BG)
        card.pack_propagate(False)

        icon = tk.Label(card, text="icon", bg=THEME_ACCENT, fg=THEME_ACCENT_FG)
        icon.pack(pady=(8, 4), ipadx=14, ipady=14)
        try:
            photo = ImageTk.PhotoImage(Image.open(install.icon_file()))
            icon.image = photo
            icon.config(image=icon.image)
            icon.pack_configure(ipadx=0, ipady=0)
        except OSError:
            pass

        buttons = tk.Frame(card, bg=THEME_FIELD_BG)
        buttons.pack(side="bottom", pady=8)

        tk.Button(buttons, image=self.settings_icon, width=20, height=20,
                  command=lambda install=install: self.open_installsettings(install)).pack(side="left", padx=2, fill="y")
           
        play = tk.Button(buttons, text="Play", width=5,
                     command=lambda install=install: self.launch(install))
        play.pack(side="left", padx=2)
        self.play_buttons.append(play)
        def modsnotdone():
            messagebox.showerror(f"{windowtitle}", "Mods have not been implemented yet.")
        tk.Button(buttons, image=self.mods_icon, command=modsnotdone, width=20, height=20).pack(side="left", padx=2, fill="y")

        name = tk.Label(card, text=install.name[:14], bg=THEME_FIELD_BG)
        name.pack(expand=True)

        return card

    def open_installsettings(self, install):
        window = tk.Toplevel(self.root)
        window.title(f"{install.name} Settings")
        window.geometry("340x260")
        window.resizable(False, False)

        tk.Label(window, text="Name").place(x=20, y=20)
        name_entry = tk.Entry(window)
        name_entry.insert(0, install.name)
        name_entry.place(x=100, y=20, width=220, height=25)

        pending_icon = {"path": None}

        tk.Label(window, text="Icon").place(x=20, y=65)
        preview = tk.Label(window, text="none", bg=THEME_FIELD_BG)
        preview.place(x=100, y=55, width=40, height=40)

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

        tk.Button(window, text="Choose image...", command=pick_icon).place(x=160, y=60, width=130, height=30)

        tk.Label(window, text="Max RAM").place(x=20, y=110)
        ram_entry = tk.Entry(window)
        ram_entry.insert(0, install.get_ram())
        ram_entry.place(x=100, y=110, width=50, height=25)

        tk.Label(window, text="Java Path").place(x=20, y=150)
        java_entry = tk.Entry(window)
        java_entry.insert(0, install.get_java())
        java_entry.place(x=100, y=150, width=220, height=25)

        tk.Label(window, text="Tryna find 'Modloader settings'? Check the Mods screen!").place(x=5, y=180)

        def save():
            new_name = name_entry.get().strip()
            if not new_name:
                messagebox.showerror(f"{windowtitle}", "Give your installation a name.", parent=window)
                return
            if new_name != install.name and new_name in self.installs:
                messagebox.showerror(f"{windowtitle}", "Name taken! Please pick something else.", parent=window)
                return
            
            new_ram = ram_entry.get().strip().upper()
            if new_ram == "" or new_ram == Global.install_ram:
                new_ram = None
            elif not new_ram.endswith(("G", "M")) or not new_ram[:-1].isdigit():
                messagebox.showerror(f"{windowtitle}", "RAM should look like 4G or 2048M.", parent=window)
                return
            
            new_java = java_entry.get().strip()
            if new_java == "" or new_java == Global.install_java:
                new_java = None
            elif not Path(new_java).is_file():
                messagebox.showerror(f"{windowtitle}", "That Java file doesn't exist.", parent=window)
                return

            if pending_icon["path"]:
                try:
                    install.set_icon(pending_icon["path"])
                except OSError:
                    messagebox.showerror(f"{windowtitle}", "Couldn't save that icon.", parent=window)
                    return
            
            install.name = new_name
            install.install_ram = new_ram
            install.install_java = new_java
            install.save()
            self.refresh_grid()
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
            self.refresh_grid()
            window.destroy()

        def opendatshit():
            folder = install.game_dir()
            if not folder.exists():
                folder = install.folder()

            system = config.OS_NAME
            if system == "windows":
                os.startfile(folder)
            elif system == "osx": # macos
                subprocess.run(["open", folder])
            else:
                subprocess.run(["xdg-open", folder])

        tk.Button(window, text="Open Folder", command=opendatshit).place(x=122.5, y=210, width=85, height=30)
        tk.Button(window, text="DELETE", command=delete, bg="#d9534f").place(x=27.5, y=210, width=85, height=30)
        tk.Button(window, text="Save", command=save).place(x=217.5, y=210, width=85, height=30)

    def update_scroll_region(self, event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-event.delta / 120), "units")

    def update_check(self, manual=False):
        self.update_queue = queue.Queue()
        threading.Thread(target=self.update_worker, args=(manual,), daemon=True).start()
        self.root.after(200, self.poll_update)

    def update_worker(self, manual):
        try:
            self.update_queue.put(("checked", updater.check_for_update(), manual))
        except Exception as error:
            self.update_queue.put(("failed", str(error), manual))

    def download_worker(self, version, url, size):
        try:
            path = updater.download_update(version, url, size)
            self.update_queue.put(("ready", path, False))
        except Exception as error:
            self.update_queue.put(("failed", str(error), True))

    def poll_update(self):
        try:
            kind, data, manual = self.update_queue.get_nowait()
        except queue.Empty:
            self.root.after(200, self.poll_update)
            return
        
        if kind == "ready":
            self.status.config(text="Starting installer...")
            self.root.update_idletasks()
            try:
                updater.apply_update(data)
            except Exception as error:
                self.progress.stop()
                self.progress.config(mode="determinate", value=0)
                messagebox.showerror("WayLauncher", f"Couldn't start the installer: {error}")
            return
        
        if kind == "failed":
            self.progress.stop()
            self.progress.config(mode="determinate", value=0)
            if manual:
                messagebox.showerror("WayLauncher", f"Couldn't check for updates: {data}")
        elif data is None:
            if manual:
                messagebox.showinfo("WayLauncher", "You're on the latest version.")
        else:
            version, url, size = data
            if messagebox.askyesno("WayLauncher", f"Version {version} is available. Update now?"):
                self.status.config(text="Downloading update...")
                self.progress.config(mode="indeterminate")
                self.progress.start(10)
                threading.Thread(target=self.download_worker, args=(version, url, size), daemon=True).start()
                self.root.after(200, self.poll_update)

    def lock_buttons(self):
        for button in (self.w_sign_in, *self.play_buttons):
            button.config(state="disabled")

    def unlock_buttons(self):
        for button in (self.w_sign_in, *self.play_buttons):
            button.config(state="normal")

    def refresh_grid(self):
        self.installs = {install.name: install for install in load_all()}

        for child in self.grid_frame.winfo_children():
            child.destroy()
        self.play_buttons = []

        for index, install in enumerate(self.installs.values()):
            row, column = divmod(index, 5)
            card = self.build_card(install)
            card.grid(row=row, column=column, padx=4, pady=4)

    def on_sign_out(self):
        auth.sign_out()
        self.show_account()

    def on_sign_in(self):
        self.lock_buttons()
        self.status.config(text="Contacting Microsoft...")
        threading.Thread(target=self.sign_in, daemon=True).start()
        self.root.after(100, self.check_messages)

    def sign_in(self):
        try:
            device = auth.start_device_login()
            self.messages.put(("code", device))
            auth.sign_in(device)
            self.messages.put(("signed_in", None))
        except Exception as error:
            self.messages.put(("error", str(error)))

    def refresh_installs(self, select=None):
        self.installs = {install.name: install for install in load_all()}
        names = list(self.installs) or ["No installations"]

        menu = self.optionmenu1["menu"]
        menu.delete(0, "end")
        for name in names:
            menu.add_command(label=name, command=lambda value=name: self.optionmenu1_var.set(value))

        self.optionmenu1_var.set(select if select in self.installs else names[0])
    
    def on_new_install(self):
        window = tk.Toplevel(self.root)
        window.title("New installation")
        window.geometry("300x150")
        window.resizable(False, False)
        versions = minecraft.release_ids()

        tk.Label(window, text="Name").place(x=20, y=20)
        name_entry = tk.Entry(window)
        name_entry.place(x=90, y=20, width=190, height=25)

        tk.Label(window, text="Version").place(x=20, y=60)
        version_var = tk.StringVar(value=versions[0])
        ttk.Combobox(window, textvariable=version_var, values=versions, state="readonly").place(x=90, y=57, width=190, height=30)
        def create():
            name = name_entry.get().strip()
            if not name:
                messagebox.showerror(f"{windowtitle}", "Give your installation a name.", parent=window)
                return
            if name in self.installs:
                messagebox.showerror(f"{windowtitle}", "Name taken! Please pick something else.", parent=window)
                return
            create_install(name, version_var.get())
            self.refresh_grid()
            window.destroy()

        tk.Button(window, text="Create", command=create).place(x=90, y=105, width=110, height=30)

    def launch(self, install):
        self.lock_buttons()
        threading.Thread(target=self.install_and_launch, args=(install,), daemon=True).start()
        self.root.after(100, self.check_messages)

    def install_and_launch(self, install):
        # Runs in worker thread, to give high performance
        try:
            version, java_path, classpath = game.prepare(install.game_ver, self.report_progress)
            # microsoft tokens suck ass, so this makes them not suck ass
            self.messages.put(("status", "Signing in..."))
            session = auth.get_session()
            self.messages.put(("status", f"Minecraft {version['id']} is running"))
            runner.launch(version, java_path, classpath, install, session)
            self.messages.put(("done", None))
        except Exception as error:
            # anything at all, otherwise the thread fucking dies and the buttons stay dead
            self.messages.put(("error", str(error)))

    def report_progress(self, message, done, total):
        self.messages.put(("progress", (message, done, total)))

    def check_messages(self):
        finished = False
        while True:
            try:
                kind, data = self.messages.get_nowait()
            except queue.Empty:
                break

            if kind == "progress":
                message, done, total = data
                done_mb = done / (1024 * 1024)
                total_mb = total / (1024 * 1024)
                percent = done * 100 // max(total, 1)
                self.status.config(text=f"{message} {done_mb:.1f}/{total_mb:.1f} MB | {percent}%")
                self.progress.config(maximum=max(total, 1), value=done)
            elif kind == "status":
                self.status.config(text=data)
                self.progress.config(value=0)
            elif kind == "code":
                self.root.clipboard_clear()
                self.root.clipboard_append(data["user_code"])
                self.status.config(text=f"Enter code {data['user_code']} at {data['verification_uri']}")
                webbrowser.open(data["verification_uri"])
            elif kind == "signed_in":
                self.status.config(text="Ready")
                finished = True
            elif kind == "done":
                self.status.config(text="Ready")
                finished = True
            elif kind == "error":
                self.status.config(text="Something went wrong")
                self.progress.config(value=0)
                messagebox.showerror(f"{windowtitle}", data)
                finished = True

        if finished:
            self.unlock_buttons()
            self.show_account()
        else:
            self.root.after(100, self.check_messages)


if __name__ == "__main__":
    root = tk.Tk()
    app = Application(root)
    root.mainloop()
