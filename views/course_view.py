"""Halaman Mata Kuliah: daftar, tambah, modul silabus, hapus, peta silabus."""

import tkinter as tk

from models import Course

from . import theme
from .base_page import BasePage
from .dialogs import FormField, option_id
from .formatters import score_text
from .widgets import Column, DataTable, DetailPanel, RoundedButton, SearchBox


class CourseView(BasePage):
    """Kelola mata kuliah beserta modul silabusnya."""

    title = "Mata kuliah"
    subtitle = "Silabus tiap mata kuliah digambarkan sebagai rute pertemuan."

    def build(self) -> None:
        toolbar = tk.Frame(self, bg=theme.BG)
        toolbar.pack(fill="x", pady=(0, theme.SPACE_SM))
        self._search = SearchBox(toolbar, lambda _text: self.refresh())
        self._search.pack(side="left")
        RoundedButton(toolbar, "Hapus", self._delete, danger=True).pack(
            side="right"
        )
        RoundedButton(toolbar, "Tambah modul", self._add_module).pack(
            side="right", padx=10
        )
        RoundedButton(
            toolbar, "Tambah mata kuliah", self._add, primary=True
        ).pack(side="right")

        body = tk.Frame(self, bg=theme.BG)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=5, uniform="body")
        body.columnconfigure(1, weight=3, uniform="body")
        body.rowconfigure(0, weight=1)
        self._table = DataTable(
            body,
            [
                Column("code", "Kode", 90),
                Column("name", "Mata kuliah", 200),
                Column("credits", "SKS", 62, "center"),
                Column("lecturer", "Dosen", 150),
                Column("seats", "Peserta", 92, "center"),
                Column("modules", "Modul", 82, "center"),
            ],
        )
        self._table.grid(
            row=0, column=0, sticky="nsew", padx=(0, theme.SPACE_SM)
        )
        self._table.bind_select(self._show_detail)
        self._detail = DetailPanel(body)
        self._detail.grid(row=0, column=1, sticky="nsew")

    def _lecturer_name(self, course: Course) -> str:
        lecturer = self.controller.find_lecturer(course.lecturer_id)
        return lecturer.name if lecturer else "-"

    def _seats(self, course: Course) -> str:
        taken = len(self.controller.enrollments_of_course(course.code))
        return f"{taken}/{course.quota}"

    def refresh(self) -> None:
        courses = self.controller.get_courses(self._search.get())
        self._table.set_rows(
            [
                (
                    c.code,
                    (
                        c.code,
                        c.name,
                        c.credits,
                        self._lecturer_name(c),
                        self._seats(c),
                        len(c.modules),
                    ),
                )
                for c in courses
            ]
        )
        self._show_detail()

    def _selected(self) -> Course | None:
        code = self._table.selected_id()
        return None if code is None else self.controller.find_course(code)

    def _show_detail(self) -> None:
        course = self._selected()
        if course is None:
            self._detail.box.show_placeholder(
                "Pilih mata kuliah di tabel untuk melihat peta silabus dan "
                "pesertanya."
            )
            return
        route: list[str] = []
        for module in course.modules:
            if route:
                route.append("│")
            route.append(f"●  Pertemuan {module.number}: {module.title}")
        entries = self.controller.enrollments_of_course(course.code)
        self._detail.box.show(
            course.name,
            f"{course.code}, {course.credits} SKS, "
            f"dosen {self._lecturer_name(course)}",
            [
                ("Peta silabus", route),
                (
                    f"Peserta ({len(entries)} dari {course.quota})",
                    [f"{e.student.name}: {score_text(e)}" for e in entries],
                ),
            ],
        )

    def _add(self) -> None:
        lecturers = self.controller.get_lecturers()
        if not lecturers:
            self.notify(
                "Tambahkan dosen dulu sebelum membuat mata kuliah.", False
            )
            return
        options = tuple(f"{item.nidn} | {item.name}" for item in lecturers)
        fields = [
            FormField(
                "code",
                "Kode mata kuliah",
                hint="3 huruf lalu 4 angka, contoh CSP2171",
            ),
            FormField("name", "Nama mata kuliah"),
            FormField("credits", "SKS", default="3", hint="1 sampai 6"),
            FormField(
                "lecturer", "Dosen pengampu", kind="combo", options=options
            ),
            FormField("quota", "Kuota peserta", default="40"),
            FormField(
                "modules",
                "Modul silabus",
                kind="text",
                hint="Satu judul modul per baris, boleh dikosongkan dulu.",
            ),
        ]
        self.open_form(
            "Tambah mata kuliah",
            fields,
            lambda v: self.controller.add_course(
                v["code"],
                v["name"],
                v["credits"],
                option_id(v["lecturer"]),
                v["quota"],
                v["modules"],
            ),
        )

    def _add_module(self) -> None:
        course = self._selected()
        if course is None:
            self.warn_no_selection("mata kuliah")
            return
        fields = [
            FormField("title", "Judul modul"),
            FormField(
                "description", "Catatan singkat", hint="Boleh dikosongkan."
            ),
        ]
        self.open_form(
            "Tambah modul silabus",
            fields,
            lambda v: self.controller.add_module(
                course.code, v["title"], v["description"]
            ),
            message=f"Modul baru masuk ke rute {course.name}.",
        )

    def _delete(self) -> None:
        course = self._selected()
        if course is None:
            self.warn_no_selection("mata kuliah")
            return
        self.confirm(
            "Hapus mata kuliah",
            f"Hapus {course.name}? Modul silabus dan KRS pesertanya ikut "
            "terhapus.",
            lambda: self.controller.remove_course(course.code),
        )
