"""Shared colours, fonts, styles and UI helpers for Sadanservice Taxi."""
import tkinter as tk
from tkinter import ttk
from pathlib import Path

from mysql.connector import Error
from PIL import Image, ImageOps, ImageTk

ASSET_DIR = Path(__file__).resolve().parent

BLACK = "#000000"
WHITE = "#FFFFFF"
GREY_BG = "#F6F6F6"
GREY_LINE = "#E2E2E2"
MUTED = "#6B6B6B"
CRIMSON = "#DC143C"      # Nepal flag crimson
BLUE = "#2A5CC2"         # Nepal flag blue, lightened so it shows on black
FONT = "Times New Roman"

STATUS_COLORS = {
    "pending": "#FFF4D6",
    "accepted": "#DDEFFF",
    "completed": "#DFF3E4",
    "cancelled": "#F6DADA",
}


def npr(value):
    return f"NPR {float(value):,.0f}"


def fmt_time(value):
    return value.strftime("%d %b, %I:%M %p") if value else ""


def setup_styles(root):
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    root.option_add("*TCombobox*Listbox.font", (FONT, 13))

    style.configure("TEntry", padding=10, font=(FONT, 13),
                    fieldbackground=GREY_BG, bordercolor=GREY_BG,
                    lightcolor=GREY_BG, darkcolor=GREY_BG)
    style.map("TEntry", bordercolor=[("focus", BLACK)],
              lightcolor=[("focus", BLACK)], darkcolor=[("focus", BLACK)])
    style.configure("TCombobox", padding=9, font=(FONT, 13),
                    fieldbackground=GREY_BG, background=GREY_BG,
                    bordercolor=GREY_BG, arrowcolor=BLACK)
    style.configure("Primary.TButton", padding=(16, 12),
                    font=(FONT, 13, "bold"), background=BLACK,
                    foreground=WHITE, borderwidth=0)
    style.map("Primary.TButton", background=[("active", CRIMSON)])
    style.configure("Secondary.TButton", padding=(14, 9), font=(FONT, 12),
                    background=GREY_BG, foreground=BLACK, borderwidth=0)
    style.map("Secondary.TButton", background=[("active", GREY_LINE)])
    style.configure("Danger.TButton", padding=(14, 9), font=(FONT, 12),
                    background="#F6DADA", foreground=CRIMSON, borderwidth=0)
    style.map("Danger.TButton", background=[("active", "#EFC2C2")])
    style.configure("Treeview", font=(FONT, 12), rowheight=30)
    style.configure("Treeview.Heading", font=(FONT, 12, "bold"))
    style.configure("TNotebook", background=GREY_BG, borderwidth=0)
    style.configure("TNotebook.Tab", font=(FONT, 13, "bold"), padding=(20, 9))


class Page(tk.Frame):
    """Base class for every screen. Handles optional auto-refresh."""

    def __init__(self, master, app):
        super().__init__(master, bg=GREY_BG)
        self.app = app
        self._job = None

    def refresh(self):
        pass

    def auto_refresh(self, ms=5000):
        try:
            self.refresh()
        except Error:
            pass          # keep the screen alive if MySQL hiccups
        self._job = self.after(ms, lambda: self.auto_refresh(ms))

    def destroy(self):
        if self._job:
            self.after_cancel(self._job)
            self._job = None
        super().destroy()


# ------------------------------------------------------------------ decoration
def border_strip(parent, height=3):
    """A plain thin accent line under the header."""
    line = tk.Frame(parent, bg=CRIMSON, height=height)
    line.pack(fill="x")
    return line


class HeroBanner(tk.Canvas):
    """Dashboard banner with a responsive Kathmandu taxi background."""

    def __init__(self, parent, title, subtitle="", height=96):
        super().__init__(parent, height=height, bg=BLACK, highlightthickness=0)
        self.title, self.subtitle, self.h = title, subtitle, height
        self._hero_photo = None
        self._hero_path = ASSET_DIR / "Background_img.jpeg"
        self.bind("<Configure>", lambda e: self.draw())

    def set_text(self, title, subtitle=""):
        self.title, self.subtitle = title, subtitle
        self.draw()

    def draw(self):
        self.delete("all")
        w = max(self.winfo_width(), 700)
        h = max(self.h, 96)

        if self._hero_path.exists():
            try:
                with Image.open(self._hero_path) as source:
                    image = ImageOps.fit(
                        source.convert("RGB"),
                        (w, h),
                        method=Image.Resampling.LANCZOS,
                        centering=(0.5, 0.5),
                    )
                self._hero_photo = ImageTk.PhotoImage(image, master=self)
                self.create_image(w // 2, h // 2,
                                  image=self._hero_photo, anchor="center")
                self.create_rectangle(0, 0, w, h, fill=BLACK, outline="",
                                      stipple="gray50")
            except Exception:
                self.configure(bg=BLACK)

        self.create_text(40, h * 0.38, text=self.title, fill=WHITE,
                         anchor="w", font=(FONT, 28, "bold"))
        self.create_text(42, h * 0.76, text=self.subtitle, fill="#BBBBBB",
                         anchor="w", font=(FONT, 14))


def top_bar(parent, role_label, name, on_logout):
    bar = tk.Frame(parent, bg=BLACK, padx=30, pady=16)
    bar.pack(fill="x")
    logo = tk.Label(bar, text="Sadanservice Taxi", bg=BLACK, fg=WHITE,
                    font=(FONT, 26, "bold"), cursor="hand2")
    logo.pack(side="left")
    tk.Label(bar, text=f"   {role_label}", bg=BLACK, fg="#AAAAAA",
             font=(FONT, 14)).pack(side="left", pady=(8, 0))
    ttk.Button(bar, text="Log out", style="Secondary.TButton",
               command=on_logout).pack(side="right")
    tk.Label(bar, text=name, bg=BLACK, fg=WHITE,
             font=(FONT, 13)).pack(side="right", padx=18)
    try:                                   # secret: click the logo 5 times
        from sadanserviceeastereggs import logo_easter_egg
        logo_easter_egg(logo, bar)
    except Exception:
        pass
    border_strip(parent)


def card(parent, **pack_opts):
    return tk.Frame(parent, bg=WHITE, padx=24, pady=22,
                    highlightthickness=1, highlightbackground=GREY_LINE)


def stat_card(parent, title):
    box = tk.Frame(parent, bg=WHITE, highlightthickness=1,
                   highlightbackground=GREY_LINE)
    tk.Frame(box, bg=CRIMSON, height=3).pack(fill="x")
    inner = tk.Frame(box, bg=WHITE, padx=22, pady=10)
    inner.pack(fill="both")
    tk.Label(inner, text=title, bg=WHITE, fg=MUTED,
             font=(FONT, 12)).pack(anchor="w")
    value = tk.Label(inner, text="0", bg=WHITE, fg=BLACK,
                     font=(FONT, 24, "bold"))
    value.pack(anchor="w")
    return box, value


def make_tree(parent, columns, height=12):
    """columns: list of (key, title, width). Returns (frame, tree)."""
    frame = tk.Frame(parent, bg=WHITE)
    tree = ttk.Treeview(frame, columns=[c[0] for c in columns],
                        show="headings", height=height)
    sb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=sb.set)
    for key, title, width in columns:
        tree.heading(key, text=title)
        tree.column(key, width=width, anchor="w")
    tree.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")
    for tag, color in STATUS_COLORS.items():
        tree.tag_configure(tag, background=color)
    return frame, tree


def fill_tree(tree, rows):
    """rows: list of (iid, values, tag). Keeps the current selection."""
    selected = tree.selection()
    tree.delete(*tree.get_children())
    for iid, values, tag in rows:
        tree.insert("", "end", iid=str(iid), values=values,
                    tags=(tag,) if tag else ())
    keep = [s for s in selected if tree.exists(s)]
    if keep:
        tree.selection_set(keep)


class FitBackground(tk.Canvas):
    """A Tkinter canvas that crops an image to fill its area exactly."""

    def __init__(self, parent, filename, tint=None, **kwargs):
        super().__init__(parent, highlightthickness=0, **kwargs)
        self._image_path = ASSET_DIR / filename
        self._photo = None
        self._tint = tint
        self.bind("<Configure>", self._on_configure)

    def _on_configure(self, event):
        width = max(1, event.width)
        height = max(1, event.height)
        if not self._image_path.exists():
            self.configure(bg=BLACK)
            return

        try:
            with Image.open(self._image_path) as source:
                image = ImageOps.fit(
                    source.convert("RGB"),
                    (width, height),
                    method=Image.Resampling.LANCZOS,
                    centering=(0.5, 0.5),
                )
            self._photo = ImageTk.PhotoImage(image, master=self)
            self.delete("all")
            self.create_image(width // 2, height // 2,
                              image=self._photo, anchor="center")
            if self._tint:
                self.create_rectangle(0, 0, width, height,
                                      fill=self._tint, outline="",
                                      stipple="gray25")
        except Exception:
            self.configure(bg=BLACK)
