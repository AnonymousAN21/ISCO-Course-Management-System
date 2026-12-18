"""Pemuat font: daftarkan font bawaan proyek, lalu pilih yang tersedia.

Font disimpan di assets/fonts (lisensi OFL). Windows dan Linux bisa
mendaftarkannya langsung dari Python tanpa pustaka tambahan. Kalau gagal
atau di macOS, dipakai font bawaan sistem yang punya karakter serupa.
"""

import ctypes
import ctypes.util
import sys
import tkinter as tk
from pathlib import Path
from tkinter import font as tkfont

FONT_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"
FR_PRIVATE = 0x10

DISPLAY_CHOICES = (
    "Lilita One",
    "Chalkboard SE",
    "Comic Sans MS",
    "Trebuchet MS",
)
BODY_CHOICES = ("Comic Neue", "Chalkboard SE", "Comic Sans MS", "Trebuchet MS")


def register_bundled_fonts() -> int:
    """Daftarkan semua .ttf di assets/fonts, kembalikan jumlah sukses."""
    files = sorted(FONT_DIR.glob("*.ttf"))
    if sys.platform == "win32":
        return sum(_register_on_windows(path) for path in files)
    if sys.platform.startswith("linux"):
        return sum(_register_on_linux(path) for path in files)
    return 0


def _register_on_windows(path: Path) -> bool:
    try:
        added = ctypes.windll.gdi32.AddFontResourceExW(
            str(path), FR_PRIVATE, 0
        )
    except (AttributeError, OSError):
        return False
    return added > 0


def _register_on_linux(path: Path) -> bool:
    library = ctypes.util.find_library("fontconfig")
    if library is None:
        return False
    try:
        fontconfig = ctypes.CDLL(library)
        return bool(
            fontconfig.FcConfigAppFontAddFile(None, str(path).encode())
        )
    except (AttributeError, OSError):
        return False


def pick_family(root: tk.Misc, choices: tuple[str, ...]) -> str:
    """Pilih font pertama dari daftar yang benar-benar terpasang."""
    installed = set(tkfont.families(root))
    for name in choices:
        if name in installed:
            return name
    return tkfont.nametofont("TkDefaultFont", root).actual("family")
