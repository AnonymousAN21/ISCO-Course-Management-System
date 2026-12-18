"""Dialog profil pengembang yang terbuka dari footer aplikasi."""

import math
import tkinter as tk
import webbrowser
from dataclasses import dataclass
from pathlib import Path

from . import theme
from .widgets import RoundedButton, center_over, fade_in


@dataclass(frozen=True)
class DeveloperProfile:
    """Data diri pengembang aplikasi."""

    name: str
    nim: str
    linkedin_url: str
    photo_path: Path


DEVELOPER = DeveloperProfile(
    name="Reeve Andrew Gracio Tangel",
    nim="250211060069",
    linkedin_url="https://www.linkedin.com/in/andrew-tangel-a6161b410/",
    photo_path=Path(__file__).resolve().parent.parent
    / "assets"
    / "developer_photo.png",
)


class DeveloperDialog(tk.Toplevel):
    """Kartu profil pengembang: foto, cincin berdenyut, NIM, LinkedIn."""

    PHOTO_SIZE = 240
    CANVAS_SIZE = 300

    def __init__(
        self, parent: tk.Misc, profile: DeveloperProfile = DEVELOPER
    ) -> None:
        super().__init__(parent, bg=theme.BG)
        self.withdraw()
        self.title("Tentang pengembang")
        self.transient(parent.winfo_toplevel())
        self.resizable(False, False)
        self.configure(highlightthickness=3, highlightbackground=theme.INDIGO)
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass

        self._profile = profile
        self._photo: tk.PhotoImage | None = None
        self._time = 0.0
        self._job: str | None = None

        body = tk.Frame(
            self, bg=theme.BG, padx=theme.SPACE_LG, pady=theme.SPACE_MD
        )
        body.pack()
        self._canvas = tk.Canvas(
            body,
            width=self.CANVAS_SIZE,
            height=self.CANVAS_SIZE,
            bg=theme.BG,
            highlightthickness=0,
        )
        self._canvas.pack()
        middle = self.CANVAS_SIZE / 2
        self._canvas.create_oval(
            middle - 130,
            middle - 130,
            middle + 130,
            middle + 130,
            fill=theme.AQUA,
            outline="",
        )
        self._rings = [
            self._canvas.create_oval(
                self.CANVAS_SIZE / 2 - radius,
                self.CANVAS_SIZE / 2 - radius,
                self.CANVAS_SIZE / 2 + radius,
                self.CANVAS_SIZE / 2 + radius,
                outline=theme.BLUE,
                width=width,
            )
            for radius, width in ((126, 3), (136, 2), (145, 2))
        ]
        self._draw_photo()

        tk.Label(
            body,
            text=profile.name,
            font=theme.FONT_H2,
            fg=theme.INDIGO,
            bg=theme.BG,
        ).pack(pady=(theme.SPACE_SM, 2))
        tk.Label(
            body,
            text=f"NIM {profile.nim}",
            font=theme.FONT_BOLD,
            fg=theme.INK,
            bg=theme.BG,
        ).pack()
        tk.Label(
            body,
            text="Capstone Project PBO (CSP2171), Universitas Sam Ratulangi",
            font=theme.FONT_SMALL_ITALIC,
            fg=theme.MUTED,
            bg=theme.BG,
        ).pack(pady=(4, theme.SPACE_SM))

        link = tk.Label(
            body,
            text=profile.linkedin_url,
            font=theme.FONT_SMALL,
            fg=theme.MUTED,
            bg=theme.BG,
            cursor="hand2",
        )
        link.pack(pady=(0, theme.SPACE_SM))
        link.bind("<Enter>", lambda _e: link.configure(fg=theme.BLUE))
        link.bind("<Leave>", lambda _e: link.configure(fg=theme.MUTED))
        link.bind("<Button-1>", lambda _e: self._open_linkedin())

        buttons = tk.Frame(body, bg=theme.BG)
        buttons.pack()
        RoundedButton(
            buttons, "Buka LinkedIn", self._open_linkedin, primary=True
        ).pack(side="left", padx=6)
        RoundedButton(buttons, "Tutup", self.destroy).pack(side="left", padx=6)

        self.bind("<Escape>", lambda _event: self.destroy())
        center_over(self, parent)
        self.deiconify()
        self.wait_visibility()
        self.grab_set()
        fade_in(self)
        self._pulse()

    def _draw_photo(self) -> None:
        """Tampilkan foto, atau inisial di lingkaran kalau berkas hilang."""
        middle = self.CANVAS_SIZE / 2
        try:
            self._photo = tk.PhotoImage(file=str(self._profile.photo_path))
        except tk.TclError:
            self._canvas.create_oval(
                middle - 100,
                middle - 100,
                middle + 100,
                middle + 100,
                fill=theme.AQUA,
                outline=theme.INDIGO,
                width=3,
            )
            initials = "".join(
                word[0] for word in self._profile.name.split()[:2]
            )
            self._canvas.create_text(
                middle,
                middle,
                text=initials,
                font=theme.FONT_BRAND,
                fill=theme.INDIGO,
            )
            return
        self._canvas.create_image(middle, middle, image=self._photo)

    def _pulse(self) -> None:
        """Cincin di sekeliling foto berdenyut halus (biru ke indigo)."""
        for index, ring in enumerate(self._rings):
            level = (math.sin(self._time - index * 0.8) + 1) / 2
            self._canvas.itemconfigure(
                ring, outline=theme.blend(theme.BLUE, theme.INDIGO, level)
            )
        self._time += 0.12
        self._job = self.after(50, self._pulse)

    def _open_linkedin(self) -> None:
        webbrowser.open(self._profile.linkedin_url)

    def destroy(self) -> None:
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None
        super().destroy()
