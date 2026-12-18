"""Komponen UI kecil yang dipakai ulang di semua halaman ISCO."""

import math
import tkinter as tk
from collections.abc import Callable
from dataclasses import dataclass
from tkinter import font as tkfont
from tkinter import ttk

from . import theme


def ease_out(progress: float) -> float:
    """Kurva gerak yang melambat di akhir (0 sampai 1)."""
    return 1 - (1 - progress) ** 3


def rounded_points(
    x1: float, y1: float, x2: float, y2: float, radius: float
) -> list[float]:
    """Titik poligon persegi bersudut bulat (dipakai dengan smooth=True)."""
    points = [
        (x1 + radius, y1),
        (x2 - radius, y1),
        (x2, y1),
        (x2, y1 + radius),
        (x2, y2 - radius),
        (x2, y2),
        (x2 - radius, y2),
        (x1 + radius, y2),
        (x1, y2),
        (x1, y2 - radius),
        (x1, y1 + radius),
        (x1, y1),
    ]
    return [value for point in points for value in point]


def center_over(window: tk.Toplevel, parent: tk.Misc) -> None:
    """Letakkan jendela di tengah jendela induknya."""
    window.update_idletasks()
    width = max(window.winfo_reqwidth(), window.winfo_width())
    height = window.winfo_reqheight()
    root = parent.winfo_toplevel()
    x = root.winfo_rootx() + (root.winfo_width() - width) // 2
    y = root.winfo_rooty() + (root.winfo_height() - height) // 3
    window.geometry(f"+{max(x, 0)}+{max(y, 0)}")


def fade_in(window: tk.Toplevel, steps: int = 8) -> None:
    """Munculkan jendela pelan-pelan (dilewati kalau tidak didukung)."""

    def tick(step: int) -> None:
        if not window.winfo_exists():
            return
        try:
            window.attributes("-alpha", ease_out(step / steps))
        except tk.TclError:
            return
        if step < steps:
            window.after(16, tick, step + 1)

    tick(0)


def styled_entry(
    parent: tk.Misc, variable: tk.StringVar | None = None, width: int = 30
) -> tk.Entry:
    """Kolom isian bertema, bingkainya berubah biru saat difokus."""
    return tk.Entry(
        parent,
        textvariable=variable,
        width=width,
        font=theme.FONT_BODY,
        bg=theme.SURFACE,
        fg=theme.INK,
        insertbackground=theme.INDIGO,
        selectbackground=theme.AQUA,
        selectforeground=theme.INK,
        relief="flat",
        highlightthickness=2,
        highlightbackground=theme.BORDER,
        highlightcolor=theme.BLUE,
    )


class RoundedButton(tk.Canvas):
    """Tombol pil yang 'chunky': naik saat di-hover, turun saat ditekan."""

    HEIGHT = 50
    BODY_HEIGHT = 36
    LIFT = 3
    DEPTH = 5

    def __init__(
        self,
        parent: tk.Misc,
        text: str,
        command: Callable[[], None],
        primary: bool = False,
        danger: bool = False,
    ) -> None:
        label_font = tkfont.Font(font=theme.FONT_BUTTON)
        self._width = label_font.measure(text) + theme.SPACE_MD + 8
        super().__init__(
            parent,
            width=self._width,
            height=self.HEIGHT,
            bg=parent.cget("bg"),
            highlightthickness=0,
            cursor="hand2",
        )
        self._command = command
        if primary:
            self._rest = (theme.INDIGO, theme.CREAM, theme.INDIGO)
            self._hover = (theme.AQUA, theme.INK, theme.INDIGO)
        elif danger:
            self._rest = (theme.SURFACE, theme.DANGER, theme.DANGER)
            self._hover = (theme.DANGER, theme.CREAM, theme.DANGER)
        else:
            self._rest = (theme.SURFACE, theme.INK, theme.INDIGO)
            self._hover = (theme.AQUA, theme.INK, theme.INDIGO)
        underside = theme.blend(theme.DANGER, "#000000", 0.4)
        underside = underside if danger else theme.SHADOW
        self._progress = 0.0
        self._target = 0.0
        self._offset = 0.0
        self._job: str | None = None
        self._pressed = False

        top = self.LIFT
        bottom = top + self.BODY_HEIGHT
        radius = self.BODY_HEIGHT / 2
        self.create_polygon(
            rounded_points(
                2,
                top + self.DEPTH,
                self._width - 2,
                bottom + self.DEPTH,
                radius,
            ),
            smooth=True,
            fill=underside,
        )
        self._body = self.create_polygon(
            rounded_points(2, top, self._width - 2, bottom, radius),
            smooth=True,
            width=2,
        )
        self._label = self.create_text(
            self._width / 2,
            (top + bottom) / 2,
            text=text,
            font=theme.FONT_BUTTON,
        )
        self._paint()

        self.bind("<Enter>", lambda _event: self._animate(1.0))
        self.bind("<Leave>", lambda _event: self._animate(0.0))
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<ButtonRelease-1>", self._release)

    def _paint(self) -> None:
        """Warnai dan geser tombol sesuai progres hover dan status tekan."""
        mix = self._progress
        fill, text, outline = (
            theme.blend(rest, hover, mix)
            for rest, hover in zip(self._rest, self._hover)
        )
        self.itemconfigure(self._body, fill=fill, outline=outline)
        self.itemconfigure(self._label, fill=text)
        wanted = self.DEPTH - 1 if self._pressed else -self.LIFT * mix
        for item in (self._body, self._label):
            self.move(item, 0, wanted - self._offset)
        self._offset = wanted

    def _animate(self, target: float) -> None:
        self._target = target
        if self._job is None:
            self._step()

    def _step(self) -> None:
        delta = self._target - self._progress
        if abs(delta) < 0.04:
            self._progress = self._target
            self._job = None
        else:
            self._progress += delta * 0.45
            self._job = self.after(16, self._step)
        self._paint()

    def _press(self, _event: tk.Event) -> None:
        self._pressed = True
        self._paint()

    def _release(self, event: tk.Event) -> None:
        if not self._pressed:
            return
        self._pressed = False
        self._paint()
        if 0 <= event.x <= self._width and 0 <= event.y <= self.HEIGHT:
            self._command()

    def destroy(self) -> None:
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None
        super().destroy()


class NavButton(tk.Canvas):
    """Item menu sidebar berbentuk pil: aqua saat aktif, biru saat hover."""

    HEIGHT = 48

    def __init__(
        self, parent: tk.Misc, text: str, command: Callable[[], None]
    ) -> None:
        super().__init__(
            parent,
            height=self.HEIGHT,
            bg=theme.INDIGO,
            highlightthickness=0,
            cursor="hand2",
        )
        self._text = text
        self._active = False
        self._hover = False
        self.bind("<Configure>", lambda _event: self._draw())
        self.bind("<Enter>", lambda _event: self._set_hover(True))
        self.bind("<Leave>", lambda _event: self._set_hover(False))
        self.bind("<Button-1>", lambda _event: command())

    def _set_hover(self, hover: bool) -> None:
        self._hover = hover
        self._draw()

    def set_active(self, active: bool) -> None:
        """Tandai item ini sebagai halaman yang sedang dibuka."""
        self._active = active
        self._draw()

    def _draw(self) -> None:
        self.delete("all")
        width = self.winfo_width()
        fill = None
        if self._active:
            fill = theme.AQUA
        elif self._hover:
            fill = theme.SIDEBAR_HOVER
        if fill is not None:
            self.create_polygon(
                rounded_points(4, 4, width - 4, self.HEIGHT - 4, 20),
                smooth=True,
                fill=fill,
            )
        self.create_text(
            24,
            self.HEIGHT / 2,
            anchor="w",
            text=f"●   {self._text}",
            font=theme.FONT_BOLD if self._active else theme.FONT_BODY,
            fill=theme.INK if self._active else theme.CREAM,
        )


class CompassIcon(tk.Canvas):
    """Kompas kecil yang jarumnya bergoyang pelan, maskot sidebar."""

    SIZE = 92

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(
            parent,
            width=self.SIZE,
            height=self.SIZE,
            bg=parent.cget("bg"),
            highlightthickness=0,
        )
        self._center = self.SIZE / 2
        self._time = 0.0
        self._job: str | None = None
        self._draw_dial()
        self._north = self.create_polygon(0, 0, 0, 0, 0, 0, fill=theme.AQUA)
        self._south = self.create_polygon(0, 0, 0, 0, 0, 0, fill=theme.CREAM)
        self.create_oval(
            self._center - 5,
            self._center - 5,
            self._center + 5,
            self._center + 5,
            fill=theme.INDIGO,
            outline=theme.AQUA,
            width=2,
        )
        self._swing()

    def _draw_dial(self) -> None:
        edge = self.SIZE - 4
        self.create_oval(
            4, 4, edge, edge, fill=theme.BLUE, outline=theme.AQUA, width=3
        )
        for degrees in range(0, 360, 90):
            angle = math.radians(degrees)
            self.create_line(
                self._center + math.sin(angle) * 33,
                self._center - math.cos(angle) * 33,
                self._center + math.sin(angle) * 38,
                self._center - math.cos(angle) * 38,
                fill=theme.CREAM,
                width=3,
                capstyle="round",
            )

    def _needle(self, degrees: float, length: float) -> list[float]:
        angle = math.radians(degrees)
        dx, dy = math.sin(angle), -math.cos(angle)
        cx = cy = self._center
        tip = (cx + dx * length, cy + dy * length)
        left = (cx - dy * 6, cy + dx * 6)
        right = (cx + dy * 6, cy - dx * 6)
        return [*tip, *left, *right]

    def _swing(self) -> None:
        degrees = 24 * math.sin(self._time) + 7 * math.sin(self._time * 2.7)
        self.coords(self._north, *self._needle(degrees, 29))
        self.coords(self._south, *self._needle(degrees + 180, 24))
        self._time += 0.07
        self._job = self.after(45, self._swing)

    def destroy(self) -> None:
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None
        super().destroy()


class Divider(tk.Canvas):
    """Garis pemisah tipis dengan potongan berwarna tebal di ujung kiri."""

    def __init__(
        self,
        parent: tk.Misc,
        line: str = theme.BORDER,
        accent: str = theme.BLUE,
    ) -> None:
        super().__init__(
            parent, height=6, bg=parent.cget("bg"), highlightthickness=0
        )
        self._line = line
        self._accent = accent
        self.bind("<Configure>", self._draw)

    def _draw(self, event: tk.Event) -> None:
        self.delete("all")
        self.create_line(0, 3, event.width, 3, fill=self._line, width=2)
        self.create_line(
            3, 3, 76, 3, fill=self._accent, width=6, capstyle="round"
        )


class PageHeader(tk.Frame):
    """Judul halaman dengan teks pendamping dan garis pemisah."""

    def __init__(self, parent: tk.Misc, title: str, subtitle: str) -> None:
        super().__init__(parent, bg=theme.BG)
        tk.Label(
            self, text=title, font=theme.FONT_H1, fg=theme.INDIGO, bg=theme.BG
        ).pack(anchor="w")
        tk.Label(
            self,
            text=subtitle,
            font=theme.FONT_ITALIC,
            fg=theme.MUTED,
            bg=theme.BG,
        ).pack(anchor="w", pady=(0, 10))
        Divider(self).pack(fill="x")


class SearchBox(tk.Frame):
    """Kolom cari yang langsung memanggil callback setiap kali teks berubah."""

    def __init__(
        self, parent: tk.Misc, on_change: Callable[[str], None]
    ) -> None:
        super().__init__(parent, bg=theme.BG)
        self._variable = tk.StringVar()
        tk.Label(
            self,
            text="Cari",
            font=theme.FONT_BOLD,
            fg=theme.INDIGO,
            bg=theme.BG,
        ).pack(side="left", padx=(0, 10))
        styled_entry(self, self._variable, width=26).pack(side="left", ipady=7)
        self._variable.trace_add(
            "write", lambda *_args: on_change(self._variable.get())
        )

    def get(self) -> str:
        """Teks pencarian saat ini."""
        return self._variable.get()


class Panel(tk.Frame):
    """Kotak berbingkai, isinya diletakkan lewat self.body."""

    def __init__(self, parent: tk.Misc, title: str | None = None) -> None:
        super().__init__(
            parent,
            bg=theme.SURFACE,
            highlightthickness=2,
            highlightbackground=theme.BORDER,
        )
        if title:
            tk.Label(
                self,
                text=title,
                font=theme.FONT_H2,
                fg=theme.INDIGO,
                bg=theme.SURFACE,
            ).pack(anchor="w", padx=theme.SPACE_SM, pady=(12, 2))
        self.body = tk.Frame(self, bg=theme.SURFACE)
        self.body.pack(
            fill="both", expand=True, padx=theme.SPACE_SM, pady=(4, 12)
        )


@dataclass(frozen=True)
class Column:
    """Definisi satu kolom tabel."""

    key: str
    heading: str
    width: int
    anchor: str = "w"


class DataTable(tk.Frame):
    """Tabel bergaris zebra dengan scrollbar, dibangun di atas ttk.Treeview."""

    def __init__(self, parent: tk.Misc, columns: list[Column]) -> None:
        super().__init__(
            parent,
            bg=theme.SURFACE,
            highlightthickness=2,
            highlightbackground=theme.BORDER,
        )
        self._columns = columns
        self._tree = ttk.Treeview(
            self,
            columns=[column.key for column in columns],
            show="headings",
            selectmode="browse",
            style="Isco.Treeview",
        )
        for column in columns:
            self._tree.heading(
                column.key, text=column.heading, anchor=column.anchor
            )
            self._tree.column(
                column.key,
                width=column.width,
                minwidth=40,
                anchor=column.anchor,
            )
        self._tree.tag_configure("odd", background=theme.ZEBRA)
        scrollbar = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self._tree.yview,
            style="Isco.Vertical.TScrollbar",
        )
        self._tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self._tree.pack(side="left", fill="both", expand=True)
        self._tree.bind("<Configure>", self._fit_columns)

    def _fit_columns(self, event: tk.Event) -> None:
        """Skalakan lebar kolom secara proporsional agar pas dengan tabel."""
        total = sum(column.width for column in self._columns)
        for column in self._columns:
            self._tree.column(
                column.key, width=int(column.width * event.width / total)
            )

    def set_rows(self, rows: list[tuple[str, tuple]]) -> None:
        """Ganti isi tabel. Tiap baris berupa (id_baris, nilai_kolom)."""
        selected = self.selected_id()
        self._tree.delete(*self._tree.get_children())
        for index, (row_id, values) in enumerate(rows):
            self._tree.insert(
                "",
                "end",
                iid=row_id,
                values=values,
                tags=("odd",) if index % 2 else (),
            )
        if selected is not None and self._tree.exists(selected):
            self._tree.selection_set(selected)

    def selected_id(self) -> str | None:
        """ID baris yang sedang dipilih, None kalau belum ada."""
        selection = self._tree.selection()
        return selection[0] if selection else None

    def bind_select(self, callback: Callable[[], None]) -> None:
        """Panggil callback setiap kali pilihan baris berubah."""
        self._tree.bind("<<TreeviewSelect>>", lambda _event: callback())


class DetailBox(tk.Text):
    """Kotak teks read-only untuk menampilkan detail data yang dipilih."""

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(
            parent,
            bg=theme.SURFACE,
            fg=theme.INK,
            font=theme.FONT_BODY,
            relief="flat",
            wrap="word",
            highlightthickness=0,
            cursor="arrow",
            padx=theme.SPACE_SM,
            pady=theme.SPACE_SM,
            width=1,
            height=1,
            spacing1=2,
            spacing3=3,
            state="disabled",
        )
        self.tag_configure(
            "title", font=theme.FONT_H2, foreground=theme.INDIGO
        )
        self.tag_configure(
            "subtitle",
            font=theme.FONT_ITALIC,
            foreground=theme.MUTED,
            spacing3=10,
        )
        self.tag_configure(
            "heading",
            font=theme.FONT_BOLD,
            foreground=theme.INK,
            background=theme.AQUA,
        )
        self.tag_configure("gap", spacing1=14, spacing3=4)
        self.tag_configure("item", lmargin1=10, lmargin2=24)
        self.tag_configure(
            "muted", foreground=theme.MUTED, font=theme.FONT_ITALIC
        )

    def show(
        self,
        title: str,
        subtitle: str,
        sections: list[tuple[str, list[str]]],
    ) -> None:
        """Tampilkan judul, keterangan, dan bagian berisi daftar baris."""
        self.configure(state="normal")
        self.delete("1.0", "end")
        self.insert("end", f"{title}\n", "title")
        self.insert("end", f"{subtitle}\n", "subtitle")
        for heading, lines in sections:
            self.insert("end", f" {heading} ", ("heading", "gap"))
            self.insert("end", "\n", "gap")
            if not lines:
                self.insert("end", "Belum ada.\n", ("item", "muted"))
            for line in lines:
                self.insert("end", f"{line}\n", "item")
        self.configure(state="disabled")

    def show_placeholder(self, message: str) -> None:
        """Tampilkan ajakan untuk memilih data saat belum ada yang dipilih."""
        self.configure(state="normal")
        self.delete("1.0", "end")
        self.insert("end", message, "muted")
        self.configure(state="disabled")


class DetailPanel(Panel):
    """Panel berisi DetailBox, siap ditempel di sisi kanan tabel."""

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent)
        self.body.pack_configure(padx=0, pady=0)
        self.box = DetailBox(self.body)
        self.box.pack(fill="both", expand=True)


class Toast(tk.Label):
    """Notifikasi singkat yang meluncur naik dari pojok kanan bawah."""

    HOLD_MS = 2800

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(
            parent,
            font=theme.FONT_BOLD,
            padx=theme.SPACE_SM,
            pady=12,
            highlightthickness=3,
            wraplength=420,
            justify="left",
        )
        self._job: str | None = None

    def show(self, message: str, ok: bool = True) -> None:
        """Munculkan pesan. ok=False memberi warna koral."""
        self.configure(
            text=message,
            bg=theme.INDIGO if ok else theme.DANGER,
            fg=theme.CREAM,
            highlightbackground=theme.AQUA if ok else theme.DANGER_SOFT,
        )
        if self._job is not None:
            self.after_cancel(self._job)
        self._move(30, 0, 9, self._hold)

    def _hold(self) -> None:
        self._job = self.after(
            self.HOLD_MS, lambda: self._move(0, 40, 8, self.place_forget)
        )

    def _place_at(self, offset: float) -> None:
        self.place(
            relx=1.0,
            rely=1.0,
            x=-theme.SPACE_MD,
            y=-(theme.FOOTER_HEIGHT + theme.SPACE_SM) + round(offset),
            anchor="se",
        )
        self.lift()

    def _move(
        self, start: float, end: float, steps: int, on_done: Callable[[], None]
    ) -> None:
        def tick(step: int) -> None:
            progress = ease_out(step / steps)
            self._place_at(start + (end - start) * progress)
            if step < steps:
                self._job = self.after(16, tick, step + 1)
            else:
                on_done()

        tick(0)
