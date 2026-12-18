"""Halaman Dosen: daftar, tambah, hapus, dan detail mata kuliah yang diampu."""

import tkinter as tk

from models import Course, Lecturer

from . import theme
from .base_page import BasePage
from .dialogs import FormField
from .formatters import humanize
from .widgets import Column, DataTable, DetailPanel, RoundedButton, SearchBox


class LecturerView(BasePage):
    """Kelola data dosen."""

    title = "Dosen"
    subtitle = "Dosen pengampu dan mata kuliah yang mereka pegang."

    def build(self) -> None:
        toolbar = tk.Frame(self, bg=theme.BG)
        toolbar.pack(fill="x", pady=(0, theme.SPACE_SM))
        self._search = SearchBox(toolbar, lambda _text: self.refresh())
        self._search.pack(side="left")
        RoundedButton(toolbar, "Hapus", self._delete, danger=True).pack(
            side="right"
        )
        RoundedButton(toolbar, "Tambah dosen", self._add, primary=True).pack(
            side="right", padx=10
        )

        body = tk.Frame(self, bg=theme.BG)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=5, uniform="body")
        body.columnconfigure(1, weight=3, uniform="body")
        body.rowconfigure(0, weight=1)
        self._table = DataTable(
            body,
            [
                Column("nidn", "NIDN", 120),
                Column("name", "Nama", 260),
                Column("department", "Departemen", 150),
                Column("courses", "Mata kuliah", 110, "center"),
            ],
        )
        self._table.grid(
            row=0, column=0, sticky="nsew", padx=(0, theme.SPACE_SM)
        )
        self._table.bind_select(self._show_detail)
        self._detail = DetailPanel(body)
        self._detail.grid(row=0, column=1, sticky="nsew")

    def refresh(self) -> None:
        lecturers = self.controller.get_lecturers(self._search.get())
        self._table.set_rows(
            [
                (
                    item.nidn,
                    (
                        item.nidn,
                        item.name,
                        item.department,
                        len(self.controller.courses_of_lecturer(item.nidn)),
                    ),
                )
                for item in lecturers
            ]
        )
        self._show_detail()

    def _course_line(self, course: Course) -> str:
        taken = len(self.controller.enrollments_of_course(course.code))
        return f"{course.code} {course.name}, {taken} peserta"

    def _selected(self) -> Lecturer | None:
        nidn = self._table.selected_id()
        return None if nidn is None else self.controller.find_lecturer(nidn)

    def _show_detail(self) -> None:
        lecturer = self._selected()
        if lecturer is None:
            self._detail.box.show_placeholder(
                "Pilih dosen di tabel untuk melihat mata kuliah yang diampu."
            )
            return
        courses = self.controller.courses_of_lecturer(lecturer.nidn)
        self._detail.box.show(
            lecturer.name,
            f"Dosen {lecturer.department}, NIDN {lecturer.nidn}",
            [
                (
                    "Hak akses peran",
                    [
                        humanize(item)
                        for item in lecturer.get_role_permissions()
                    ],
                ),
                (
                    "Mata kuliah diampu",
                    [self._course_line(c) for c in courses],
                ),
            ],
        )

    def _add(self) -> None:
        fields = [
            FormField("nidn", "NIDN", hint="10 digit angka"),
            FormField("name", "Nama lengkap beserta gelar"),
            FormField(
                "department", "Departemen", default="Teknik Informatika"
            ),
        ]
        self.open_form(
            "Tambah dosen",
            fields,
            lambda v: self.controller.add_lecturer(
                v["nidn"], v["name"], v["department"]
            ),
        )

    def _delete(self) -> None:
        lecturer = self._selected()
        if lecturer is None:
            self.warn_no_selection("dosen")
            return
        self.confirm(
            "Hapus dosen",
            f"Hapus {lecturer.name}? Dosen yang masih mengampu mata kuliah "
            "tidak bisa dihapus.",
            lambda: self.controller.remove_lecturer(lecturer.nidn),
        )
