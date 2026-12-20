# Designed with https://visualtkinter.com - paste this file into File > Import there to edit it visually
import queue
import sys
import threading
import webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk
from PIL import Image, ImageTk

from launcher import auth, game, minecraft, runner
from launcher.installation import load_all, create_install


APP_DIR = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent


THEME_BG = "#e2b3ff"
THEME_FG = "#1a1a1a"
THEME_ACCENT = "#2a7de1"
THEME_ACCENT_FG = "#ffffff"
THEME_FIELD_BG = "#ffffff"
THEME_FONT = ("Helvetica", 10)


def apply_theme(root):
    """Apply the project theme as defaults; per-widget options override these."""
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


class Application:
    def __init__(self, root):
        self.root = root
        root.title("WayLauncher")
        root.geometry("520x420")
        root.resizable(False, False)
        apply_theme(root)

        self.messages = queue.Queue()

        self.installs = {install.name: install for install in load_all()}
        names = list(self.installs) or ["No Installations"]

        self.optionmenu1_var = tk.StringVar()
        self.optionmenu1_var.set(names[0])

        self.optionmenu1 = tk.OptionMenu(root, self.optionmenu1_var, *names)
        self.optionmenu1.place(x=260, y=323, width=110, height=30)

        self.w_boot = tk.Button(root, text="Play Minecraft", command=self.on_w_boot)
        self.w_boot.place(x=380, y=323, width=110, height=30)

        self.w_new = tk.Button(root, text="Create Install", command=self.on_new_install)
        self.w_new.place(x=260, y=370, width=110, height=30)

        # The logo belongs to Mojang and isn't in the repo, window must work without it
        self.logo = tk.Label(root)
        self.logo.place(x=20, y=20, width=480, height=270)
        try:
            self.logo_image = ImageTk.PhotoImage(Image.open(APP_DIR / "mclogo.png").resize((480, 270)))
            self.logo.config(image=self.logo_image)
        except OSError:
            self.logo.config(text="WayLauncher", font=("Helvetica", 28))
            
        # Added by hand, not part of the visualtkinter design
        self.status = tk.Label(root, text="Ready", anchor="w")
        self.status.place(x=20, y=295, width=480, height=20)

        self.progress = ttk.Progressbar(root, maximum=1, value=0)
        self.progress.place(x=20, y=328, width=220, height=20)

        self.account = tk.Label(root, anchor="w")
        self.account.place(x=20, y=370, width=230, height=30)

        self.w_sign_in = tk.Button(root, text="Sign in", command=self.on_sign_in)
        self.w_sign_in.place(x=380, y=370, width=110, height=30)
        self.show_account()

    def show_account(self):
        account = auth.load_account()
        if account:
            self.account.config(text=f"Signed in as {account['name']}")
            self.w_sign_in.config(text="Sign out", command=self.on_sign_out)
        else:
            self.account.config(text="Not signed in (demo mode)")
            self.w_sign_in.config(text="Sign in", command=self.on_sign_in)

    def lock_buttons(self):
        for button in (self.w_boot, self.w_sign_in, self.optionmenu1):
            button.config(state="disabled")

    def unlock_buttons(self):
        for button in (self.w_boot, self.w_sign_in, self.optionmenu1):
            button.config(state="normal")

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
                messagebox.showerror("WayLauncher", "Give your installation a name.", parent=window)
                return
            if name in self.installs:
                messagebox.showerror("WayLauncher", "Name taken! Please pick something else.", parent=window)
                return
            create_install(name, version_var.get())
            self.refresh_installs(select=name)
            window.destroy()

        tk.Button(window, text="Create", command=create).place(x=90, y=105, width=110, height=30)

    def on_w_boot(self):
            install = self.installs.get(self.optionmenu1_var.get())
            if install is None:
                messagebox.showinfo("WayLauncher", "Create an installation first with the New button.")
                return
            self.lock_buttons()
            threading.Thread(target=self.install_and_launch, args=(install,), daemon=True).start()
            self.root.after(100, self.check_messages)

    def install_and_launch(self, install):
        # Runs in the worker thread, only talks to the window through self.messages
        try:
            version, java_path, classpath = game.prepare(install.game_ver, self.report_progress)
            # tokens only last a day, this stops that from breaking the launcher
            self.messages.put(("status", "Signing in..."))
            session = auth.get_session()
            self.messages.put(("status", f"Minecraft {version['id']} is running"))
            runner.launch(version, java_path, classpath, install, session)
            self.messages.put(("done", None))
        except Exception as error:
            # anything at all, otherwise the thread dies and the buttons stay greyed out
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
                self.status.config(text=f"{message} ({done}/{total})")
                self.progress.config(maximum=max(total, 1), value=done)
            elif kind == "status":
                self.status.config(text=data)
                self.progress.config(value=0)
            elif kind == "code":
                # The person has to type this code in at Microsoft's page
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
                messagebox.showerror("WayLauncher", data)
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
