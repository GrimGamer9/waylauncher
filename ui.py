import random
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageColor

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

        # outline, then shadow, then face on top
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
    return image.resize((104, 104), Image.NEAREST)


def make_window(parent, title, size):
    window = tk.Toplevel(parent)
    window.title(title)

    width, height = size.split("x")
    x = parent.winfo_x() + (parent.winfo_width() - int(width)) // 2
    y = parent.winfo_y() + (parent.winfo_height() - int(height)) // 2
    window.geometry(f"{size}+{x}+{y}")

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

def scroll_frame(parent):
    canvas = tk.Canvas(parent, bg=THEME_BG, highlightthickness=0)
    bar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=bar.set)
    bar.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)

    inner = tk.Frame(canvas)
    inner_id = canvas.create_window(0, 0, window=inner, anchor="nw")

    def update_region(event):
        canvas.configure(scrollregion=canvas.bbox("all"))

    def update_width(event):
        canvas.itemconfig(inner_id, width=event.width)

    def on_wheel(event):
        if not str(event.widget).startswith(str(canvas)):
            return
        if inner.winfo_height() <= canvas.winfo_height():
            return
        if event.num == 4 or event.delta > 0:
            canvas.yview_scroll(-1, "units")
        else:
            canvas.yview_scroll(1, "units")

    inner.bind("<Configure>", update_region)
    canvas.bind("<Configure>", update_width)
    top = parent.winfo_toplevel()
    top.bind("<MouseWheel>", on_wheel, add="+")
    top.bind("<Button-4>", on_wheel, add="+")
    top.bind("<Button-5>", on_wheel, add="+")

    return inner

windowtitle = "WayLauncher"
