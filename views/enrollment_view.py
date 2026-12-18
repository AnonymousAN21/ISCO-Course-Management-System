"""Halaman KRS dan Nilai: daftarkan mahasiswa, input nilai, batalkan KRS."""

import tkinter as tk

from models import CourseEnrollment

from . import theme
from .base_page import BasePage
from .dialogs import FormField, option_id
from .widgets import Column, DataTable, RoundedButton, SearchBox


class EnrollmentView(BasePage):
    """Alur KRS: mahasiswa memilih mata kuliah, dosen mengisi nilai."""

    title = "KRS dan nilai"
    subtitle = "Daftarkan mahasiswa ke mata kuliah, lalu isi nilainya."

    def build(self) -> None:
        toolbar = tk.Frame(self, bg=theme.BG)
        toolbar.pack(fill="x", pady=(0, theme.SPACE_SM))
        self._search = SearchBox(toolbar, lambda _text: self.refresh())
        self._search.pack(side="left")
        RoundedButton(toolbar, "Batalkan KRS", self._drop, danger=True).pack(
            side="right"
        )
        RoundedButton(toolbar, "Input nilai", self._input_score).pack(
            side="right", padx=10
        )
        RoundedButton(
            toolbar, "Daftarkan KRS", self._enroll, primary=True
        ).pack(side="right")

        self._table = DataTable(
            self,
            [
                Column("nim", "NIM", 125),
                Column("student", "Mahasiswa", 190),
                Column("code", "Kode", 85),
                Column("course", "Mata kuliah", 215),
                Column("lecturer", "Dosen", 190),
                Column("credits", "SKS", 66, "center"),
                Column("score", "Nilai", 72, "center"),
                Column("letter", "Huruf", 72, "center"),
            ],
        )
        self._table.pack(fill="both", expand=True)

    def refresh(self) -> None:
        entries = self.controller.get_enrollments(self._search.get())
        self._table.set_rows(
            [
                (
                    e.key,
                    (
                        e.student.nim,
                        e.student.name,
                        e.course.code,
                        e.course.name,
                        e.lecturer.name,
                        e.course.credits,
                        f"{e.score:.2f}" if e.is_graded else "-",
                        e.grade_letter,
                    ),
                )
                for e in entries
            ]
        )

    def _selected(self) -> CourseEnrollment | None:
        key = self._table.selected_id()
        if key is None:
            return None
        nim, code = key.split("|")
        return next(
            (
                e
                for e in self.controller.enrollments_of_student(nim)
                if e.course.code == code
            ),
            None,
        )

    def _enroll(self) -> None:
        students = self.controller.get_students()
        courses = self.controller.get_courses()
        if not students or not courses:
            self.notify(
                "Butuh minimal satu mahasiswa dan satu mata kuliah.", False
            )
            return
        fields = [
            FormField(
                "student",
                "Mahasiswa",
                kind="combo",
                options=tuple(f"{s.nim} | {s.name}" for s in students),
            ),
            FormField(
                "course",
                "Mata kuliah",
                kind="combo",
                options=tuple(
                    f"{c.code} | {c.name} ({c.credits} SKS)" for c in courses
                ),
            ),
        ]
        self.open_form(
            "Daftarkan KRS",
            fields,
            lambda v: self.controller.enroll(
                option_id(v["student"]), option_id(v["course"])
            ),
            submit_label="Daftarkan",
            message=(
                f"Batas {self.controller.max_credits} SKS per mahasiswa dan "
                "kuota mata kuliah dicek otomatis."
            ),
        )

    def _input_score(self) -> None:
        entry = self._selected()
        if entry is None:
            self.warn_no_selection("KRS")
            return
        current = f"{entry.score:.2f}" if entry.is_graded else ""
        self.open_form(
            "Input nilai",
            [
                FormField(
                    "score",
                    "Nilai angka",
                    default=current,
                    hint="Skala 0.00 sampai 4.00, koma boleh dipakai.",
                )
            ],
            lambda v: self.controller.input_score(
                entry.student.nim, entry.course.code, v["score"]
            ),
            message=f"{entry.student.name} di {entry.course.name}.",
        )

    def _drop(self) -> None:
        entry = self._selected()
        if entry is None:
            self.warn_no_selection("KRS")
            return
        self.confirm(
            "Batalkan KRS",
            f"Batalkan {entry.course.name} milik {entry.student.name}? "
            "Nilainya ikut hilang.",
            lambda: self.controller.drop_enrollment(
                entry.student.nim, entry.course.code
            ),
            submit_label="Ya, batalkan KRS",
        )
