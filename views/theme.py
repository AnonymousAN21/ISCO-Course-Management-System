"""Token desain ISCO: palet empat warna yang ceria dan dua font bundel.

Empat warna utama (CREAM, AQUA, BLUE, INDIGO) adalah palet dari klien. Warna
lain di bawahnya cuma turunan hasil campuran palet itu, supaya teks tetap
terbaca. Kecuali DANGER: merah koral sengaja ditambah karena aksi hapus dan
pesan error butuh warna yang jelas berbeda dari palet biru.
"""

import textwrap
import tkinter as tk
from tkinter import ttk

from . import fonts


def _rgb(color: str) -> list[int]:
    """Pecah warna hex '#rrggbb' jadi tiga angka 0 sampai 255."""
    return [int(pair, 16) for pair in textwrap.wrap(color.lstrip("#"), 2)]


def blend(color_a: str, color_b: str, ratio: float) -> str:
    """Campur dua warna hex. Ratio 0 = warna A, ratio 1 = warna B."""
    mixed = [
        round(a + (b - a) * ratio)
        for a, b in zip(_rgb(color_a), _rgb(color_b))
    ]
    return "#{:02x}{:02x}{:02x}".format(*mixed)


CREAM = "#F0EFE0"
AQUA = "#83D7EA"
BLUE = "#4688BD"
INDIGO = "#304B8E"

BG = CREAM
SURFACE = blend(CREAM, "#ffffff", 0.65)
ZEBRA = blend(SURFACE, AQUA, 0.16)
BORDER = blend(CREAM, INDIGO, 0.3)
INK = blend(INDIGO, "#000000", 0.4)
MUTED = blend(INDIGO, CREAM, 0.15)
SIDEBAR_MUTED = blend(CREAM, INDIGO, 0.25)
SIDEBAR_HOVER = blend(INDIGO, BLUE, 0.4)
SHADOW = blend(INDIGO, "#000000", 0.45)
DANGER = "#B73628"
DANGER_SOFT = blend(DANGER, CREAM, 0.85)

FONT_H1 = ("TkDefaultFont", 28)
FONT_H2 = ("TkDefaultFont", 18)
FONT_BRAND = ("TkDefaultFont", 34)
FONT_STAT = ("TkDefaultFont", 36)
FONT_BUTTON = ("TkDefaultFont", 13)
FONT_BODY = ("TkDefaultFont", 12)
FONT_BOLD = ("TkDefaultFont", 12, "bold")
FONT_ITALIC = ("TkDefaultFont", 12, "italic")
FONT_SMALL = ("TkDefaultFont", 10)
FONT_SMALL_ITALIC = ("TkDefaultFont", 10, "italic")

SPACE_SM = 16
SPACE_MD = 32
SPACE_LG = 64
RADIUS_SM = 4
RADIUS_MD = 8
RADIUS_LG = 16

SIDEBAR_WIDTH = 240
FOOTER_HEIGHT = 40


def load_fonts(root: tk.Misc) -> None:
    """Pilih font tampilan dan font isi, lalu isi ulang semua FONT_*.

    Nilai FONT_* di atas hanya cadangan sebelum Tk menyala. Font judul
    memakai Lilita One, font isi memakai Comic Neue (atau padanan sistem).
    """
    global FONT_H1, FONT_H2, FONT_BRAND, FONT_STAT, FONT_BUTTON
    global FONT_BODY, FONT_BOLD, FONT_ITALIC, FONT_SMALL, FONT_SMALL_ITALIC
    display = fonts.pick_family(root, fonts.DISPLAY_CHOICES)
    body = fonts.pick_family(root, fonts.BODY_CHOICES)
    FONT_H1 = (display, 28)
    FONT_H2 = (display, 18)
    FONT_BRAND = (display, 34)
    FONT_STAT = (display, 36)
    FONT_BUTTON = (display, 13)
    FONT_BODY = (body, 12)
    FONT_BOLD = (body, 12, "bold")
    FONT_ITALIC = (body, 12, "italic")
    FONT_SMALL = (body, 10)
    FONT_SMALL_ITALIC = (body, 10, "italic")


def apply_theme(root: tk.Tk) -> None:
    """Pasang font dan gaya ttk (tabel, scrollbar, combobox) ke aplikasi."""
    load_fonts(root)
    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure(
        "Isco.Treeview",
        background=SURFACE,
        fieldbackground=SURFACE,
        foreground=INK,
        rowheight=38,
        borderwidth=0,
        font=FONT_BODY,
    )
    style.layout("Isco.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
    style.map(
        "Isco.Treeview",
        background=[("selected", AQUA)],
        foreground=[("selected", INK)],
    )
    style.configure(
        "Isco.Treeview.Heading",
        background=INDIGO,
        foreground=CREAM,
        font=FONT_BOLD,
        relief="flat",
        padding=(8, 10),
    )
    style.map("Isco.Treeview.Heading", background=[("active", BLUE)])

    style.configure(
        "Isco.Vertical.TScrollbar",
        background=BORDER,
        troughcolor=SURFACE,
        bordercolor=SURFACE,
        lightcolor=BORDER,
        darkcolor=BORDER,
        arrowcolor=INDIGO,
        relief="flat",
    )
    style.map("Isco.Vertical.TScrollbar", background=[("active", BLUE)])

    style.configure(
        "Isco.TCombobox",
        fieldbackground=SURFACE,
        background=AQUA,
        foreground=INK,
        arrowcolor=INDIGO,
        bordercolor=INDIGO,
        lightcolor=INDIGO,
        darkcolor=INDIGO,
        padding=6,
    )
    style.map(
        "Isco.TCombobox",
        fieldbackground=[("readonly", SURFACE)],
        foreground=[("readonly", INK)],
        selectbackground=[("readonly", SURFACE)],
        selectforeground=[("readonly", INK)],
        bordercolor=[("focus", BLUE)],
    )

    root.option_add("*TCombobox*Listbox.background", SURFACE)
    root.option_add("*TCombobox*Listbox.foreground", INK)
    root.option_add("*TCombobox*Listbox.selectBackground", AQUA)
    root.option_add("*TCombobox*Listbox.selectForeground", INK)
    root.option_add("*TCombobox*Listbox.font", FONT_BODY)
