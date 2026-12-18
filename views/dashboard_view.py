"""Halaman Beranda: banner ceria, statistik, kuota kelas, peringkat IPK."""

import math
import tkinter as tk

from models import Course

from . import theme
from .base_page import BasePage
from .formatters import shorten
from .widgets import Panel, ease_out, rounded_points


class HeroBanner(tk.Canvas):
    """Banner gradasi biru dengan gelembung melayang dan rute putus-putus."""

    HEIGHT = 176
    BUBBLES = (
        (0.70, 0.26, 24, 0.0),
        (0.78, 0.60, 14, 1.6),
        (0.84, 0.20, 16, 3.1),
        (0.91, 0.52, 30, 4.4),
        (0.97, 0.16, 12, 2.2),
    )

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(
            parent, height=self.HEIGHT, bg=theme.INDIGO, highlightthickness=0
        )
        self._bubbles: list[tuple[int, float, float, float, float]] = []
        self._time = 0.0
        self._job: str | None = None
        self.bind("<Configure>", self._draw)
        self._float()

    def _draw(self, event: tk.Event) -> None:
        width, height = event.width, event.height
        self.delete("all")
        bottom = theme.blend(theme.INDIGO, theme.BLUE, 0.6)
        for top in range(0, height, 4):
            shade = theme.blend(theme.INDIGO, bottom, top / height)
            self.create_rectangle(
                0, top, width, top + 4, fill=shade, outline=""
            )

        self._bubbles = []
        for x_ratio, y_ratio, radius, phase in self.BUBBLES:
            cx, cy = width * x_ratio, height * y_ratio
            item = self.create_oval(
                cx - radius,
                cy - radius,
                cx + radius,
                cy + radius,
                fill=theme.blend(theme.BLUE, theme.AQUA, 0.35),
                outline=theme.AQUA,
                width=2,
            )
            self._bubbles.append((item, cx, cy, radius, phase))

        route = [
            (x, height - 30 + math.sin(x / 70) * 11)
            for x in range(0, width + 1, 10)
        ]
        flat_route = [value for point in route for value in point]
        self.create_line(
            *flat_route, fill=theme.CREAM, width=3, dash=(2, 8), smooth=True
        )
        for x, y in route[10::14]:
            self.create_oval(
                x - 7,
                y - 7,
                x + 7,
                y + 7,
                fill=theme.AQUA,
                outline=theme.INDIGO,
                width=3,
            )

        self.create_text(
            theme.SPACE_MD,
            56,
            anchor="w",
            text="Halo, selamat datang di ISCO!",
            font=theme.FONT_H1,
            fill=theme.AQUA,
        )
        self.create_text(
            theme.SPACE_MD,
            100,
            anchor="w",
            text="Pantau perjalanan akademik kampusmu di satu tempat.",
            font=theme.FONT_ITALIC,
            fill=theme.CREAM,
        )

    def _float(self) -> None:
        """Gerakkan gelembung naik turun pelan-pelan."""
        for item, cx, cy, radius, phase in self._bubbles:
            lift = math.sin(self._time + phase) * 8
            self.coords(
                item,
                cx - radius,
                cy - radius + lift,
                cx + radius,
                cy + radius + lift,
            )
        self._time += 0.06
        self._job = self.after(50, self._float)

    def destroy(self) -> None:
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None
        super().destroy()


class StatCard(tk.Canvas):
    """Kartu angka statistik berwarna dengan animasi hitung naik."""

    HEIGHT = 116
    DEPTH = 6

    def __init__(
        self,
        parent: tk.Misc,
        label: str,
        fill: str,
        number_color: str,
        text_color: str,
    ) -> None:
        super().__init__(
            parent, height=self.HEIGHT, bg=theme.BG, highlightthickness=0
        )
        self._label = label
        self._colors = (fill, number_color, text_color)
        self._shown = 0
        self._job: str | None = None
        self.bind("<Configure>", lambda _event: self._draw())

    def _draw(self) -> None:
        width = self.winfo_width()
        fill, number_color, text_color = self._colors
        body_bottom = self.HEIGHT - self.DEPTH - 2
        self.delete("all")
        self.create_polygon(
            rounded_points(
                3, 4 + self.DEPTH, width - 4, body_bottom + self.DEPTH, 22
            ),
            smooth=True,
            fill=theme.SHADOW,
        )
        self.create_polygon(
            rounded_points(3, 4, width - 4, body_bottom, 22),
            smooth=True,
            fill=fill,
            outline=theme.INDIGO,
            width=2,
        )
        self.create_text(
            theme.SPACE_SM + 8,
            46,
            anchor="w",
            text=str(self._shown),
            font=theme.FONT_STAT,
            fill=number_color,
        )
        self.create_text(
            theme.SPACE_SM + 8,
            86,
            anchor="w",
            text=self._label,
            font=theme.FONT_BOLD,
            fill=text_color,
        )

    def reset(self) -> None:
        """Kembalikan angka ke 0 supaya animasi hitung naik bisa diulang."""
        self._shown = 0
        self._draw()

    def set_value(self, value: int) -> None:
        """Hitung naik atau turun dari angka yang tampil ke nilai baru."""
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None
        start = self._shown
        steps = 14

        def tick(step: int) -> None:
            self._shown = round(
                start + (value - start) * ease_out(step / steps)
            )
            self._draw()
            if step < steps:
                self._job = self.after(24, tick, step + 1)

        if start != value:
            tick(0)


class QuotaChart(tk.Canvas):
    """Grafik batang pil: seberapa penuh kuota tiap mata kuliah."""

    ROW_HEIGHT = 46
    MAX_ROWS = 6
    BAR_WIDTH = 16

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, bg=theme.SURFACE, highlightthickness=0)
        self._rows: list[tuple[Course, int]] = []
        self.bind("<Configure>", lambda _event: self._draw())

    def update_rows(self, rows: list[tuple[Course, int]]) -> None:
        """Pasang data baru lalu gambar ulang."""
        self._rows = sorted(rows, key=lambda row: row[1], reverse=True)[
            : self.MAX_ROWS
        ]
        self.configure(height=max(len(self._rows), 1) * self.ROW_HEIGHT)
        self._draw()

    def _draw(self) -> None:
        self.delete("all")
        width = self.winfo_width()
        if not self._rows:
            self.create_text(
                4,
                16,
                anchor="w",
                text="Belum ada mata kuliah. Tambahkan lewat menu di kiri.",
                font=theme.FONT_ITALIC,
                fill=theme.MUTED,
            )
            return
        cap = self.BAR_WIDTH / 2
        track_left = int(width * 0.5) + cap
        track_right = width - 70 - cap
        label_chars = max(int(width * 0.5) // 9, 12)
        track_color = theme.blend(theme.SURFACE, theme.INDIGO, 0.12)
        for index, (course, count) in enumerate(self._rows):
            middle = index * self.ROW_HEIGHT + self.ROW_HEIGHT / 2
            self.create_text(
                0,
                middle,
                anchor="w",
                text=shorten(f"{course.code}  {course.name}", label_chars),
                font=theme.FONT_BODY,
                fill=theme.INK,
            )
            self.create_line(
                track_left,
                middle,
                track_right,
                middle,
                width=self.BAR_WIDTH,
                capstyle="round",
                fill=track_color,
            )
            ratio = min(count / course.quota, 1.0)
            if ratio > 0:
                self.create_line(
                    track_left,
                    middle,
                    track_left + (track_right - track_left) * ratio,
                    middle,
                    width=self.BAR_WIDTH,
                    capstyle="round",
                    fill=theme.DANGER if ratio >= 1 else theme.BLUE,
                )
            self.create_text(
                width,
                middle,
                anchor="e",
                text=f"{count}/{course.quota}",
                font=theme.FONT_BOLD,
                fill=theme.MUTED,
            )


class DashboardView(BasePage):
    """Beranda ISCO."""

    show_header = False
    STAT_SPECS = (
        ("students", "Mahasiswa", theme.AQUA, theme.INK, theme.INK),
        ("lecturers", "Dosen", theme.INDIGO, theme.AQUA, theme.CREAM),
        ("courses", "Mata kuliah", theme.SURFACE, theme.BLUE, theme.INK),
        ("enrollments", "KRS terdaftar", theme.BLUE, theme.CREAM, theme.INK),
    )

    def build(self) -> None:
        HeroBanner(self).pack(fill="x")

        stats = tk.Frame(self, bg=theme.BG)
        stats.pack(fill="x", pady=theme.SPACE_SM)
        self._cards: dict[str, StatCard] = {}
        for column, (key, label, *colors) in enumerate(self.STAT_SPECS):
            stats.columnconfigure(column, weight=1, uniform="stat")
            card = StatCard(stats, label, *colors)
            card.grid(row=0, column=column, sticky="ew", padx=6)
            self._cards[key] = card

        lower = tk.Frame(self, bg=theme.BG)
        lower.pack(fill="both", expand=True)
        lower.columnconfigure(0, weight=3, uniform="lower")
        lower.columnconfigure(1, weight=2, uniform="lower")
        lower.rowconfigure(0, weight=1)

        quota_panel = Panel(lower, "Isi kuota mata kuliah")
        quota_panel.grid(row=0, column=0, sticky="nsew", padx=6)
        self._quota = QuotaChart(quota_panel.body)
        self._quota.pack(fill="x")

        ranking_panel = Panel(lower, "Peringkat IPK")
        ranking_panel.grid(row=0, column=1, sticky="nsew", padx=6)
        self._ranking = ranking_panel.body

    def on_show(self) -> None:
        for card in self._cards.values():
            card.reset()
        self.refresh()

    def refresh(self) -> None:
        summary = self.controller.get_summary()
        for key, card in self._cards.items():
            card.set_value(summary[key])
        self._quota.update_rows(self.controller.get_course_occupancy())
        self._render_ranking()

    def _render_ranking(self) -> None:
        for child in self._ranking.winfo_children():
            child.destroy()
        top = self.controller.get_top_students(5)
        if not top:
            tk.Label(
                self._ranking,
                text="Belum ada nilai. Input nilai di menu KRS dan nilai.",
                font=theme.FONT_ITALIC,
                fg=theme.MUTED,
                bg=theme.SURFACE,
                wraplength=300,
                justify="left",
            ).pack(anchor="w")
            return
        for rank, student in enumerate(top, start=1):
            row = tk.Frame(self._ranking, bg=theme.SURFACE)
            row.pack(fill="x", pady=8)
            tk.Label(
                row,
                text=str(rank),
                width=2,
                font=theme.FONT_H2,
                fg=theme.BLUE,
                bg=theme.SURFACE,
            ).pack(side="left")
            tk.Label(
                row,
                text=shorten(student.name, 26),
                font=theme.FONT_BODY,
                fg=theme.INK,
                bg=theme.SURFACE,
            ).pack(side="left", padx=(6, 0))
            tk.Label(
                row,
                text=f"{student.gpa:.2f}",
                font=theme.FONT_BOLD,
                fg=theme.INDIGO,
                bg=theme.SURFACE,
            ).pack(side="right")
