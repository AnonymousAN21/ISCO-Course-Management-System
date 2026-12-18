"""Halaman Mahasiswa: daftar, tambah, tambah via JSON, hapus, dan detail."""

import tkinter as tk

from models import Student

from . import theme
from .base_page import BasePage
from .dialogs import FormField
from .formatters import humanize, score_text
from .widgets import Column, DataTable, DetailPanel, RoundedButton, SearchBox

SAMPLE_JSON = """{
  "nim": "250211060001",
  "name": "Nama Mahasiswa",
  "major": "Teknik Informatika"
}"""


class StudentView(BasePage):
    """Kelola data mahasiswa."""

    title = "Mahasiswa"
    subtitle = "Data mahasiswa, IPK, dan hak akses perannya."

    def build(self) -> None:
        toolbar = tk.Frame(self, bg=theme.BG)
        toolbar.pack(fill="x", pady=(0, theme.SPACE_SM))
        self._search = SearchBox(toolbar, lambda _text: self.refresh())
        self._search.pack(side="left")
        RoundedButton(toolbar, "Hapus", self._delete, danger=True).pack(
            side="right"
        )
        RoundedButton(toolbar, "Tambah via JSON", self._add_from_json).pack(
            side="right", padx=10
        )
        RoundedButton(
            toolbar, "Tambah mahasiswa", self._add, primary=True
        ).pack(side="right")

        body = tk.Frame(self, bg=theme.BG)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=5, uniform="body")
        body.columnconfigure(1, weight=3, uniform="body")
        body.rowconfigure(0, weight=1)
        self._table = DataTable(
            body,
            [
                Column("nim", "NIM", 130),
                Column("name", "Nama", 230),
                Column("major", "Program studi", 165),
                Column("gpa", "IPK", 60, "e"),
            ],
        )
        self._table.grid(
            row=0, column=0, sticky="nsew", padx=(0, theme.SPACE_SM)
        )
        self._table.bind_select(self._show_detail)
        self._detail = DetailPanel(body)
        self._detail.grid(row=0, column=1, sticky="nsew")

    def refresh(self) -> None:
        students = self.controller.get_students(self._search.get())
        self._table.set_rows(
            [
                (s.nim, (s.nim, s.name, s.major, f"{s.gpa:.2f}"))
                for s in students
            ]
        )
        self._show_detail()

    def _selected(self) -> Student | None:
        nim = self._table.selected_id()
        return None if nim is None else self.controller.find_student(nim)

    def _show_detail(self) -> None:
        student = self._selected()
        if student is None:
            self._detail.box.show_placeholder(
                "Pilih mahasiswa di tabel untuk melihat detail dan KRS-nya."
            )
            return
        entries = self.controller.enrollments_of_student(student.nim)
        credits = self.controller.credits_taken(student.nim)
        self._detail.box.show(
            student.name,
            f"Mahasiswa angkatan {student.entry_year}, NIM {student.nim}",
            [
                (
                    "Ringkasan",
                    [
                        f"Program studi: {student.major}",
                        f"IPK: {student.gpa:.2f}",
                        f"SKS diambil: {credits}",
                    ],
                ),
                (
                    "Hak akses peran",
                    [
                        humanize(item)
                        for item in student.get_role_permissions()
                    ],
                ),
                (
                    "Mata kuliah",
                    [
                        f"{e.course.code} {e.course.name}: {score_text(e)}"
                        for e in entries
                    ],
                ),
            ],
        )

    def _add(self) -> None:
        fields = [
            FormField(
                "nim", "NIM", hint="12 digit angka, contoh 250211060069"
            ),
            FormField("name", "Nama lengkap"),
            FormField("major", "Program studi", default="Teknik Informatika"),
        ]
        self.open_form(
            "Tambah mahasiswa",
            fields,
            lambda v: self.controller.add_student(
                v["nim"], v["name"], v["major"]
            ),
        )

    def _add_from_json(self) -> None:
        fields = [
            FormField("json", "Teks JSON", kind="text", default=SAMPLE_JSON)
        ]
        self.open_form(
            "Tambah mahasiswa via JSON",
            fields,
            lambda v: self.controller.add_student_from_json(v["json"]),
            message="Tempel data satu mahasiswa. Wajib: nim, name, major.",
        )

    def _delete(self) -> None:
        student = self._selected()
        if student is None:
            self.warn_no_selection("mahasiswa")
            return
        self.confirm(
            "Hapus mahasiswa",
            f"Hapus {student.name}? KRS dan nilainya ikut terhapus.",
            lambda: self.controller.remove_student(student.nim),
        )
