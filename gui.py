import queue
import sys
import os
import threading
import webbrowser
import random
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk
from PIL import Image, ImageOps, ImageTk
import subprocess

from launcher.templates import apply_template, load_template
from launcher import auth, game, minecraft, runner, config, updater
from launcher.installation import load_all, create_install
from launcher.discordrpc import set_status

from ui import (THEME_ACCENT, THEME_BOLD, THEME_FG, THEME_FONT, THEME_MUTED, THEME_PANEL, THEME_XP,
                BlockButton, XPBar, apply_theme, block_icon, make_window, windowtitle, scroll_frame)
from instset import open_installsettings
from globset import open_globalsettings
from modset import open_modset
from favset import open_favourites

APP_DIR = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent


class Application:
    def __init__(self, root):
        self.root = root
        root.title(windowtitle)
        root.geometry("760x640")
        root.resizable(False, False)
        apply_theme(root)
        assets_folder = Path(__file__).parent / "launcher" / "assets"
        if config.OS_NAME == "windows":
            root.iconbitmap(default=str(assets_folder / "wlapp.ico"))
        else:
            self.icon = ImageTk.PhotoImage(Image.open(assets_folder / "wlapp.ico"))
            root.iconphoto(True, self.icon)

        self.messages = queue.Queue()
        self.playing = None
        self.busy = False
        self.playing_install = None
        self.game_running = False
        self.installs = {install.name: install for install in load_all()}

        self.build_header(assets_folder)

        self.settings_icon = tk.PhotoImage(file=assets_folder / "setico.png")
        self.mods_icon = tk.PhotoImage(file=assets_folder / "modico.png")

        self.play_buttons = []
        self.build_grid_area()

        # Added by hand, not part of the visualtkinter design
        self.status = tk.Label(root, text="Ready", anchor="w", fg=THEME_MUTED)
        self.status.place(x=16, y=514, width=728, height=22)

        self.progress = XPBar(root, width=728)
        self.progress.place(x=16, y=540)

        bar = tk.Frame(root, bg=THEME_PANEL)
        bar.place(x=0, y=570, width=760, height=70)

        self.account_dot = tk.Frame(bar)
        self.account_dot.place(x=18, y=29, width=12, height=12)

        self.account = tk.Label(bar, anchor="w", bg=THEME_PANEL, font=THEME_BOLD)
        self.account.place(x=40, y=20, width=300, height=30)

        self.w_new = BlockButton(bar, text="Create install", command=self.on_new_install, width=140, height=38)
        self.w_new.place(x=458, y=16)

        self.w_sign_in = BlockButton(bar, text="Sign in", command=self.on_sign_in, width=132, height=38)
        self.w_sign_in.place(x=612, y=16)

        self.w_settings = BlockButton(bar, image=self.settings_icon, command=self.on_settings, width=44, height=38)
        self.w_settings.place(x=396, y=16)

        self.w_favourites = BlockButton(bar, text="★", command=lambda: open_favourites(self), width=44, height=38)
        self.w_favourites.place(x=344, y=16)

        self.show_account()
        self.refresh_grid()
        set_status()

        if updater.can_updatealone():
            self.update_check()

        if not config.beta_file().exists():
            messagebox.showinfo("THIS WILL ONLY SHOW ONCE", "Hi, You are using a Beta version of WayLauncher\n\nDo not distribute this software nor its code elsewhere\nPlease report any bugs to the Github\n\nThis is a incomplete build.\nMost planned release features are not yet implemented.")
            config.beta_file().touch()

        # ADD THESE LINES BACK COME BETA 3
        # if config.CURSEFORGE_KEY == "":
        #    messagebox.showwarning("WARNING", "The launcher hasn't detected a valid API key for CurseForge.\nIf you built from source, this is expected.\n\nPlease specify a api key in MCDATA/CFAPI.KEY and reboot.")

    def build_header(self, assets_folder):
        header = tk.Canvas(self.root, width=760, height=92, highlightthickness=0, bg=THEME_PANEL)
        header.place(x=0, y=0)

        # purple shi along the bottom of the title cuz why not
        rng = random.Random(7)
        for x in range(0, 760, 8):
            height = rng.choice([8, 8, 16, 24])
            for y in range(92 - height, 92, 8):
                colour = rng.choice(["#4a3172", "#5b3f86", "#3d2a5f"])
                header.create_rectangle(x, y, x + 8, y + 8, fill=colour, width=0)
            header.create_rectangle(x, 92 - height, x + 8, 92 - height + 2, fill=THEME_ACCENT, width=0)

        try:
            self.logo_image = ImageTk.PhotoImage(Image.open(assets_folder / "waylogo.png").resize((112, 63)))
            header.create_image(380, 40, image=self.logo_image)
        except OSError:
            header.create_text(383, 39, text="WayLauncher", fill="#0b0711", font=("Segoe UI", -32, "bold"))
            header.create_text(380, 36, text="WayLauncher", fill=THEME_FG, font=("Segoe UI", -32, "bold"))

        header.create_text(744, 18, text=f"Version {config.APP_VERSION}", anchor="e",
                           fill=THEME_MUTED, font=THEME_FONT)

    def show_account(self):
        account = auth.load_account()
        if account:
            self.account.config(text=f"Signed in as {account['name']}")
            self.account_dot.config(bg=THEME_XP)
            self.w_sign_in.config(text="Sign out", command=self.on_sign_out)
        else:
            self.account.config(text="Not signed in (demo mode)")
            self.account_dot.config(bg="#e8a23a")
            self.w_sign_in.config(text="Sign in", command=self.on_sign_in)

    def build_grid_area(self):
        holder = tk.Frame(self.root)
        holder.place(x=14, y=102, width=732, height=408)

        self.grid_frame = scroll_frame(holder)

    def build_card(self, install):
        card = tk.Frame(self.grid_frame, width=134, height=196, bg=THEME_PANEL,
                        highlightthickness=2, highlightbackground="#3d2e59", highlightcolor="#3d2e59")
        card.pack_propagate(False)

        try:
            image = Image.open(install.icon_file()).convert("RGBA")
            image = ImageOps.fit(image, (104, 104))
        except OSError:
            image = block_icon(install.name)
        icon = tk.Label(card, bg=THEME_PANEL, bd=0)
        icon.image = ImageTk.PhotoImage(image)
        icon.config(image=icon.image)
        icon.pack(pady=(12, 0))

        buttons = tk.Frame(card, bg=THEME_PANEL)
        buttons.pack(side="bottom", pady=(0, 4))

        text = tk.Frame(card, bg=THEME_PANEL)
        text.pack(expand=True, fill="x", pady=(0, 2))

        short = install.name
        if len(short) > 15:
            short = short[:14] + "..."

        name_row = tk.Frame(text, height=17, bg=THEME_PANEL)
        name_row.pack(fill="x")
        name_row.pack_propagate(False)
        tk.Label(name_row, text=short, bg=THEME_PANEL, font=THEME_BOLD, pady=0).pack()

        version_row = tk.Frame(text, height=18, bg=THEME_PANEL)
        version_row.pack(fill="x")
        version_row.pack_propagate(False)
        tk.Label(version_row, text=f"{install.game_ver} | {install.loader.capitalize()}", bg=THEME_PANEL, fg=THEME_MUTED, bd=0, pady=0).pack()

        BlockButton(buttons, image=self.settings_icon, width=30,
                    command=lambda install=install: open_installsettings(self, install)).pack(side="left", padx=1)

        play = BlockButton(buttons, text="Play", kind="play", width=56)
        play.config(command=lambda i=install, b=play: self.launch(i, b))
        play.pack(side="left", padx=1)
        self.play_buttons.append(play)

        BlockButton(buttons, image=self.mods_icon, command=lambda install=install: open_modset(self, install), width=30).pack(side="left", padx=1)

        if self.playing_install and install.install_id == self.playing_install.install_id:
            self.playing = play
        
        def hover_on(event):
            card.config(highlightbackground=THEME_ACCENT)

        def hover_off(event):
            # moving onto the icon or buttons counts as "leaving" for sum fuckin reason so
            under_mouse = card.winfo_containing(event.x_root, event.y_root)
            if under_mouse is None or not str(under_mouse).startswith(str(card)):
                card.config(highlightbackground="#3d2e59")

        card.bind("<Enter>", hover_on)
        card.bind("<Leave>", hover_off)

        return card

    def open_folder(self, folder):
        system = config.OS_NAME
        if system == "windows":
            os.startfile(folder)
        elif system == "osx": # macos
            subprocess.run(["open", folder])
        else:
            subprocess.run(["xdg-open", folder])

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
            self.status.config(text="Installing update...")
            self.root.update_idletasks()
            try:
                updater.apply_update(data)
            except Exception as error:
                self.progress.stop()
                self.progress.config(mode="determinate", value=0)
                messagebox.showerror("WayLauncher", f"Couldn't install the update: {error}")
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
            version, url, size, notes = data
            if len(notes) > 500:
                notes = notes[:500] + "..."
            if messagebox.askyesno("WayLauncher", f"Version {version} is available.\n\n{notes}\n\nUpdate now?"):
                self.status.config(text="Downloading update...")
                self.progress.config(mode="indeterminate")
                self.progress.start(10)
                threading.Thread(target=self.download_worker, args=(version, url, size), daemon=True).start()
                self.root.after(200, self.poll_update)

    def lock_buttons(self):
        self.busy = True
        for button in (self.w_sign_in, *self.play_buttons):
            button.config(state="disabled")

    def unlock_buttons(self):
        self.busy = False
        self.playing = None
        self.game_running = False
        self.playing_install = None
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

        if not self.installs:
            tk.Label(self.grid_frame, text="No installs yet. Press Create install to make one.",
                     fg=THEME_MUTED).grid(padx=200, pady=180)

        if self.busy:
            self.lock_buttons()
        if self.game_running:
            self.show_stop()

    def on_settings(self):
        open_globalsettings(self)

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
        window = make_window(self.root, "New installation", "320x170")
        versions = minecraft.release_ids()

        tk.Label(window, text="Name").place(x=20, y=20)
        name_entry = tk.Entry(window)
        name_entry.place(x=90, y=20, width=210, height=25)

        tk.Label(window, text="Version").place(x=20, y=55)
        version_var = tk.StringVar(value=versions[0])
        ttk.Combobox(window, textvariable=version_var, values=versions, state="readonly").place(x=90, y=52, width=210, height=30)
        
        tk.Label(window, text="Loader").place(x=20, y=92)
        loader = tk.StringVar(value="vanilla")
        ttk.Combobox(window, textvariable=loader, values=["vanilla"] + config.LOADERS, state="readonly").place(x=90, y=90, width=210, height=30)
        def create():
            name = name_entry.get().strip()
            if not name:
                messagebox.showerror(f"{windowtitle}", "Give your installation a name.", parent=window)
                return
            if name in self.installs:
                messagebox.showerror(f"{windowtitle}", "Name taken! Please pick something else.", parent=window)
                return
            install = create_install(name, version_var.get(), loader.get())
            self.refresh_grid()
            window.destroy()

            if install.loader != "vanilla" and load_template():
                if messagebox.askyesno(windowtitle, "Add your favourite mods to this install?"):
                    self.add_template(install)

        BlockButton(window, text="Create", command=create, kind="play", height=36).place(x=90, y=130)

    def launch(self, install, button):
        self.playing = button
        self.playing_install = install
        self.lock_buttons()
        threading.Thread(target=self.install_and_launch, args=(install,), daemon=True).start()
        self.root.after(100, self.check_messages)

    def install_and_launch(self, install):
        # Runs in worker thread, to give high performance
        try:
            version, java_path, classpath = game.prepare(install.game_ver, self.report_progress, install.loader)
            # microsoft tokens suck ass, so this makes them not suck ass
            self.messages.put(("status", "Signing in..."))
            session = auth.get_session()
            self.messages.put(("status", f"Minecraft {version['id']} is running"))
            self.messages.put(("running", None))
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
                self.status.config(text=f"Enter code {data['user_code']} at {data['verification_uri']}, it's copied to the clipboard.")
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
            elif kind == "running":                            
                self.game_running = True
                self.show_stop()
                install = self.playing_install
                set_status(f"Playing Minecraft {install.game_ver} with {install.loader.capitalize()}", install.loader)

        if finished:
            if self.playing:
                self.playing.kind = "play"
                self.playing.config(text="Play", command=lambda i=self.playing_install, b=self.playing: self.launch(i, b))
            self.unlock_buttons()
            self.show_account()
            set_status()
        else:
            self.root.after(100, self.check_messages)

    def stop_game(self):
        if messagebox.askyesno(windowtitle, "Force stop the game? Unsaved progress might be lost."):
            runner.stop()

    def show_stop(self):
        self.playing.kind = "danger"
        self.playing.config(state="normal", text="Stop", command=self.stop_game)

    def add_template(self, install):
        results = queue.Queue()
        self.status.config(text="Adding your favourite mods...")
        threading.Thread(target=lambda: results.put(apply_template(install)), daemon=True).start()

        def poll():
            if results.empty():
                self.root.after(200, poll)
                return
            failed = results.get()
            self.status.config(text="Ready")
            if not failed:
                messagebox.showinfo(f"{windowtitle}", "All mods were added! Have fun!", parent=self.root)
            else:
                messagebox.showwarning(f"{windowtitle}", "Oops! I couldn't grab these mods.\n\n" + "\n".join(failed) + "\n\nThey weren't added to the mod list, so your install wont crash, so I'm just letting you know.", parent=self.root)

        self.root.after(200, poll)

if __name__ == "__main__":
    root = tk.Tk()
    app = Application(root)
    root.mainloop()
