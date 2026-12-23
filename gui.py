import queue
import sys
import os
import threading
import webbrowser
import random
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageColor, ImageOps, ImageTk
import subprocess

from launcher import auth, game, minecraft, runner, config, updater
from launcher.globals import Global
from launcher.installation import load_all, create_install
from launcher.downloader import DownloadError

APP_DIR = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent

# my name is grim and i suck at coding
THEME_BG = "#1d1529"       # deep amethyst
THEME_PANEL = "#2b2040"    # cards and bars
THEME_FIELD_BG = "#140e1e"
THEME_FG = "#f3eaff"
THEME_MUTED = "#a897c4"
THEME_ACCENT = "#e2b3ff"   # the original purple, now the highlight
THEME_XP = "#8ee53f"
THEME_FONT = ("Segoe UI", -13)
THEME_BOLD = ("Segoe UI", -13, "bold")

# button colours: normal, hover, shadow, shine, text
BUTTON_COLOURS = {
    "play": ["#4f9d2f", "#62bd3c", "#2f5e1c", "#77c25a", "#ffffff"],
    "stone": ["#c9b8e6", "#e2d4fb", "#786e8a", "#f0e6ff", "#1d1529"],
    "danger": ["#b8434f", "#d75561", "#6e282f", "#e0707b", "#ffffff"],
}


# tk.Button sucks at being a block so this fixes that
class BlockButton(tk.Canvas):
    def __init__(self, parent, text="", image=None, command=None, kind="stone", width=120, height=32):
        super().__init__(parent, width=width, height=height, highlightthickness=0, bg=parent["bg"], cursor="hand2", takefocus=1)
        self.text = text
        self.image = image
        self.command = command
        self.kind = kind
        self.button_width = width
        self.button_height = height
        self.state = "normal"
        self.hovering = False
        self.pressed = False
        self.focused = False

        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)
        self.bind("<ButtonPress-1>", self.on_press)
        self.bind("<ButtonRelease-1>", self.on_release)
        # so tab + enter/space works too
        self.bind("<FocusIn>", self.on_focus)
        self.bind("<FocusOut>", self.on_unfocus)
        self.bind("<Return>", self.on_key)
        self.bind("<space>", self.on_key)

        self.draw()

    def on_enter(self, event):
        self.hovering = True
        self.draw()

    def on_leave(self, event):
        self.hovering = False
        self.pressed = False
        self.draw()

    def on_press(self, event):
        self.pressed = True
        self.draw()

    def on_release(self, event):
        if not self.pressed:
            return
        self.pressed = False
        self.draw()
        # only click if the mouse is still on the button
        if event.x >= 0 and event.x < self.button_width and event.y >= 0 and event.y < self.button_height:
            self.click()

    def on_focus(self, event):
        self.focused = True
        self.draw()

    def on_unfocus(self, event):
        self.focused = False
        self.draw()

    def on_key(self, event):
        self.click()

    def click(self):
        if self.state == "normal" and self.command:
            self.command()

    # replaces the normal config so the rest of the code can treat this like a button
    def config(self, state=None, text=None, command=None):
        if state is not None:
            self.state = state
        if text is not None:
            self.text = text
        if command is not None:
            self.command = command

        if self.state == "disabled":
            self.configure(cursor="arrow")
        else:
            self.configure(cursor="hand2")
        self.draw()

    def draw(self):
        self.delete("all")
        normal, hover, shadow, shine, text_colour = BUTTON_COLOURS[self.kind]
        face = normal
        push = 0

        if self.state == "disabled":
            face = "#4a405c"
            shadow = "#2c2637"
            shine = "#5e5273"
            text_colour = "#8b809e"
        else:
            if self.hovering:
                face = hover
            if self.pressed:
                push = 2

        outline = "#0b0711"
        if self.focused:
            outline = "#ffffff"

        width = self.button_width
        height = self.button_height

        # outline, then shadow, then the face on top
        self.create_rectangle(0, 0, width, height, fill=outline, width=0)
        self.create_rectangle(2, 2, width - 2, height - 2, fill=shadow, width=0)
        self.create_rectangle(2, 2 + push, width - 2, height - 6 + push, fill=face, width=0)
        self.create_rectangle(2, 2 + push, width - 2, 4 + push, fill=shine, width=0)

        middle_x = width // 2
        middle_y = (height - 4) // 2 + push
        if self.image:
            self.create_image(middle_x, middle_y, image=self.image)
        else:
            self.create_text(middle_x, middle_y, text=self.text, fill=text_colour, font=THEME_BOLD)


# XP bar. essentially js progress bar config-wise
class XPBar(tk.Canvas):
    def __init__(self, parent, width, height=14):
        super().__init__(parent, width=width, height=height, highlightthickness=0, bg="#0b0711")
        self.bar_width = width
        self.bar_height = height
        self.maximum = 1
        self.value = 0
        self.mode = "determinate"
        self.offset = 0
        self.animation = None
        self.draw()

    def config(self, maximum=None, value=None, mode=None):
        if maximum is not None:
            self.maximum = maximum
        if value is not None:
            self.value = value
        if mode is not None:
            self.mode = mode
        self.draw()

    def start(self, speed=40):
        self.stop()
        self.animate()

    def stop(self):
        if self.animation:
            self.after_cancel(self.animation)
            self.animation = None

    def animate(self):
        self.offset += 1
        if self.offset >= 36:
            self.offset = 0
        self.draw()
        self.animation = self.after(40, self.animate)

    def draw(self):
        self.delete("all")
        segment_width = (self.bar_width - 4) / 36

        percent = self.value / max(self.maximum, 1)
        if percent > 1:
            percent = 1
        filled = round(36 * percent)

        for i in range(36):
            colour = "#2f3a26"
            if self.mode == "indeterminate":
                # 7 lit blocks that loop around
                if (i - self.offset) % 36 < 7:
                    colour = THEME_XP
            elif i < filled:
                colour = THEME_XP

            left = 2 + i * segment_width
            self.create_rectangle(left, 2, left + segment_width - 2, self.bar_height - 2, fill=colour, width=0)


# makes a pixel block for installs with no icon
def block_icon(name):
    # uses the name as the design seed, same block for same name type shi
    rng = random.Random(name)
    top_colour = rng.choice(["#6abe30", "#b56ee8", "#4fc3d9", "#e8a23a", "#e0606e"])
    image = Image.new("RGB", (8, 8))

    for x in range(8):
        grass_depth = rng.randint(2, 3)
        for y in range(8):
            if y < grass_depth:
                red, green, blue = ImageColor.getrgb(top_colour)
            else:
                red, green, blue = ImageColor.getrgb("#86593a")

            # random brightness so it isn't flat
            brightness = rng.uniform(0.8, 1.15)
            red = min(255, int(red * brightness))
            green = min(255, int(green * brightness))
            blue = min(255, int(blue * brightness))
            image.putpixel((x, y), (red, green, blue))

    # NEAREST keeps the pixels not shit
    return image.resize((64, 64), Image.NEAREST)


def make_window(parent, title, size):
    window = tk.Toplevel(parent)
    window.title(title)
    window.geometry(size)
    window.resizable(False, False)
    window.configure(bg=THEME_BG)
    window.transient(parent)
    return window


def apply_theme(root):
# global theme
    root.configure(bg=THEME_BG)
    root.option_add("*background", THEME_BG)
    root.option_add("*foreground", THEME_FG)
    root.option_add("*font", THEME_FONT)
    root.option_add("*Entry.background", THEME_FIELD_BG)
    root.option_add("*Entry.insertBackground", THEME_FG)
    root.option_add("*Entry.relief", "flat")
    root.option_add("*Entry.highlightThickness", 2)
    root.option_add("*Entry.highlightBackground", "#4a3a68")
    root.option_add("*Entry.highlightColor", THEME_ACCENT)
    root.option_add("*TCombobox*Listbox.background", THEME_FIELD_BG)
    root.option_add("*TCombobox*Listbox.selectBackground", "#5b3f86")
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure("TCombobox", fieldbackground=THEME_FIELD_BG, background=THEME_PANEL,
                    foreground=THEME_FG, arrowcolor=THEME_ACCENT, bordercolor="#4a3a68")
    style.map("TCombobox", fieldbackground=[("readonly", THEME_FIELD_BG)],
              foreground=[("readonly", THEME_FG)])
    style.configure("Vertical.TScrollbar", background="#4a3a68", troughcolor=THEME_BG,
                    bordercolor=THEME_BG, arrowcolor=THEME_ACCENT,
                    lightcolor="#4a3a68", darkcolor="#4a3a68")
    # without this the scrollbar goes light grey when there's nothing to scroll
    style.map("Vertical.TScrollbar", background=[("disabled", THEME_PANEL), ("active", "#5b3f86")],
              arrowcolor=[("disabled", "#4a3a68")])

windowtitle = "WayLauncher"

class Application:
    def __init__(self, root):
        self.root = root
        root.title(windowtitle)
        root.geometry("760x640")
        root.resizable(False, False)
        apply_theme(root)
        assets_folder = Path(__file__).parent / "launcher" / "assets"

        self.messages = queue.Queue()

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

        self.w_settings = BlockButton(bar, image=self.settings_icon, command=self.open_globalsettings, width=44, height=38)
        self.w_settings.place(x=396, y=16)

        self.show_account()
        self.refresh_grid()

        if updater.can_updatealone():
            self.update_check()

        if not config.beta_file().exists():
            messagebox.showinfo("THIS WILL ONLY SHOW ONCE", "Hi, You are using a Beta version of WayLauncher\n\nDo not distribute this software nor its code elsewhere\nPlease report any bugs to the Github\n\nThis is a incomplete build.\nMost planned release features are not yet implemented.")
            config.beta_file().touch()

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

        header.create_text(744, 18, text=f"Beta {config.APP_VERSION}", anchor="e",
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

        self.canvas = tk.Canvas(holder, highlightthickness=0)
        scrollbar = ttk.Scrollbar(holder, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.grid_frame = tk.Frame(self.canvas)
        self.canvas.create_window((0, 0), window=self.grid_frame, anchor="nw")

        self.grid_frame.bind("<Configure>", self.update_scroll_region)
        self.canvas.bind_all("<MouseWheel>", self.on_mousewheel)
        # linux uses buttons 4 and 5 for the scroll wheel
        self.canvas.bind_all("<Button-4>", self.on_scroll_up)
        self.canvas.bind_all("<Button-5>", self.on_scroll_down)

    def build_card(self, install):
        card = tk.Frame(self.grid_frame, width=134, height=196, bg=THEME_PANEL,
                        highlightthickness=2, highlightbackground="#3d2e59", highlightcolor="#3d2e59")
        card.pack_propagate(False)

        try:
            image = Image.open(install.icon_file()).convert("RGBA")
            image = ImageOps.fit(image, (64, 64))
        except OSError:
            image = block_icon(install.name)
        icon = tk.Label(card, bg=THEME_PANEL, bd=0)
        icon.image = ImageTk.PhotoImage(image)
        icon.config(image=icon.image)
        icon.pack(pady=(14, 8))

        short = install.name
        if len(short) > 15:
            short = short[:14] + "..."
        tk.Label(card, text=short, bg=THEME_PANEL, font=THEME_BOLD).pack()
        tk.Label(card, text=install.game_ver, bg=THEME_PANEL, fg=THEME_MUTED).pack()

        buttons = tk.Frame(card, bg=THEME_PANEL)
        buttons.pack(side="bottom", pady=8)

        BlockButton(buttons, image=self.settings_icon, width=30,
                    command=lambda install=install: self.open_installsettings(install)).pack(side="left", padx=1)

        play = BlockButton(buttons, text="Play", kind="play", width=56,
                           command=lambda install=install: self.launch(install))
        play.pack(side="left", padx=1)
        self.play_buttons.append(play)
        def modsnotdone():
            messagebox.showerror(f"{windowtitle}", "Mods have not been implemented yet.")
        BlockButton(buttons, image=self.mods_icon, command=modsnotdone, width=30).pack(side="left", padx=1)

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

    def open_installsettings(self, install):
        window = make_window(self.root, f"{install.name} Settings", "380x300")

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

        tk.Label(window, fg=THEME_MUTED, text="Tryna find 'Modloader settings'? Check the Mods screen!").place(x=20, y=213)

        def save():
            new_name = name_entry.get().strip()
            if not new_name:
                messagebox.showerror(f"{windowtitle}", "Give your installation a name.", parent=window)
                return
            if new_name != install.name and new_name in self.installs:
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
            self.open_folder(install.pickafolder())

        BlockButton(window, text="DELETE", command=delete, kind="danger", width=104, height=36).place(x=20, y=244)
        BlockButton(window, text="Open folder", command=opendatshit, width=104, height=36).place(x=138, y=244)
        BlockButton(window, text="Save", command=save, kind="play", width=104, height=36).place(x=256, y=244)

    def update_scroll_region(self, event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def open_folder(self, folder):
        system = config.OS_NAME
        if system == "windows":
            os.startfile(folder)
        elif system == "osx": # macos
            subprocess.run(["open", folder])
        else:
            subprocess.run(["xdg-open", folder])

    def on_mousewheel(self, event):
        self.scroll(int(-event.delta / 120))

    def on_scroll_up(self, event):
        self.scroll(-1)

    def on_scroll_down(self, event):
        self.scroll(1)

    def scroll(self, amount):
        # don't scroll if everything already fits on screen
        if self.grid_frame.winfo_height() > self.canvas.winfo_height():
            self.canvas.yview_scroll(amount, "units")

    def open_globalsettings(self):
        window = make_window(self.root, "Settings", "380x300")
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
            self.update_check(manual=True)

        BlockButton(window, text="Check for updates", command=check_updates, width=150, height=36).place(x=20, y=160)
        BlockButton(window, text="Open data folder", command=lambda: self.open_folder(config.ROOT), width=150, height=36).place(x=190, y=160)

        def save():
            new_ram = ram_entry.get().strip().upper()
            if not new_ram.endswith(("G", "M")) or not new_ram[:-1].isdigit():
                messagebox.showerror(f"{windowtitle}", "RAM should look like 4G or 2048M.", parent=window)
                return

            new_java = java_entry.get().strip() or None
            if new_java and not Path(new_java).is_file():
                messagebox.showerror(f"{windowtitle}", "That Java file doesn't exist.", parent=window)
                return

            settings.install_ram = new_ram
            settings.install_java = new_java
            settings.save()
            window.destroy()

        BlockButton(window, text="Save", command=save, kind="play", width=104, height=36).place(x=256, y=244)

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

        if not self.installs:
            tk.Label(self.grid_frame, text="No installs yet. Press Create install to make one.",
                     fg=THEME_MUTED).grid(padx=200, pady=180)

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

        tk.Label(window, text="Version").place(x=20, y=60)
        version_var = tk.StringVar(value=versions[0])
        ttk.Combobox(window, textvariable=version_var, values=versions, state="readonly").place(x=90, y=57, width=210, height=30)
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

        BlockButton(window, text="Create", command=create, kind="play", height=36).place(x=90, y=112)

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
