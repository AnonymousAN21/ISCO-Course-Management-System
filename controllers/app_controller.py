"""Controller ISCO: jembatan antara tampilan (View) dan logika bisnis (Model).

View tidak pernah menyentuh service atau berkas secara langsung. Setiap
aksi lewat controller, yang membungkusnya dengan try-except-else-finally,
menyimpan data kalau berhasil, lalu mengabari semua halaman supaya
menyegarkan diri.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from exceptions import IscoError, StorageError
from models import AcademicService, Course, CourseEnrollment, Lecturer, Student
from models.base import to_float, to_int
from storage import JsonStorage


@dataclass(frozen=True)
class Result:
    """Hasil sebuah aksi: berhasil atau tidak, plus pesan untuk pengguna."""

    ok: bool
    message: str
    data: Any = None


class AppController:
    """Pengatur alur: terima perintah dari View, jalankan lewat Model."""

    def __init__(self, service: AcademicService, storage: JsonStorage) -> None:
        self.__service = service
        self.__storage = storage
        self.__listeners: list[Callable[[], None]] = []
        self.startup_warning: str | None = None
        self.__load_initial_data()

    def subscribe(self, listener: Callable[[], None]) -> None:
        """Daftarkan fungsi yang dipanggil setiap kali data berubah."""
        self.__listeners.append(listener)

    def __notify(self) -> None:
        for listener in list(self.__listeners):
            listener()

    def __load_initial_data(self) -> None:
        """Muat data dari berkas, kalau rusak mulai kosong plus cadangan."""
        try:
            self.__service.load_dict(self.__storage.load())
        except IscoError as error:
            self.startup_warning = (
                f"Data lama tidak bisa dimuat ({error}) "
                "Aplikasi mulai dengan data kosong."
            )
            try:
                self.__storage.backup()
            except StorageError:
                self.startup_warning += " Cadangan berkas juga gagal dibuat."

    def __run(self, action: Callable[[], Any], success_message: str) -> Result:
        """Jalankan satu aksi dengan penanganan eksepsi terpadu.

        try     : jalankan aksi ke service.
        except  : eksepsi ISCO jadi pesan ramah, eksepsi lain ditahan supaya
                  aplikasi tidak crash.
        else    : aksi sukses, data disimpan ke berkas.
        finally : apa pun hasilnya, semua halaman disegarkan.
        """
        try:
            data = action()
        except IscoError as error:
            return Result(False, str(error))
        except Exception as error:
            return Result(False, f"Terjadi kesalahan tak terduga: {error}")
        else:
            return self.__save(success_message, data)
        finally:
            self.__notify()

    def __save(self, success_message: str, data: Any) -> Result:
        try:
            self.__storage.save(self.__service.to_dict())
        except StorageError as error:
            return Result(
                True,
                f"{success_message} Tapi gagal menyimpan ke berkas: {error}",
                data,
            )
        return Result(True, success_message, data)

    @staticmethod
    def _matches(keyword: str, *fields: str) -> bool:
        needle = keyword.strip().lower()
        return not needle or any(needle in field.lower() for field in fields)

    @property
    def max_credits(self) -> int:
        """Batas SKS per mahasiswa dalam satu semester."""
        return self.__service.MAX_CREDITS_PER_TERM

    def get_summary(self) -> dict[str, int]:
        """Hitungan untuk kartu statistik beranda."""
        return self.__service.summary()

    def get_course_occupancy(self) -> list[tuple[Course, int]]:
        """Isi kuota tiap mata kuliah, untuk grafik beranda."""
        return self.__service.occupancy()

    def get_top_students(self, limit: int = 5) -> list[Student]:
        """Mahasiswa dengan IPK tertinggi."""
        return self.__service.top_students(limit)

    def get_students(self, keyword: str = "") -> list[Student]:
        """Daftar mahasiswa, bisa difilter dengan NIM atau nama."""
        return [
            student
            for student in self.__service.students
            if self._matches(keyword, student.nim, student.name)
        ]

    def get_lecturers(self, keyword: str = "") -> list[Lecturer]:
        """Daftar dosen, bisa difilter dengan NIDN atau nama."""
        return [
            lecturer
            for lecturer in self.__service.lecturers
            if self._matches(keyword, lecturer.nidn, lecturer.name)
        ]

    def get_courses(self, keyword: str = "") -> list[Course]:
        """Daftar mata kuliah, bisa difilter dengan kode atau nama."""
        return [
            course
            for course in self.__service.courses
            if self._matches(keyword, course.code, course.name)
        ]

    def get_enrollments(self, keyword: str = "") -> list[CourseEnrollment]:
        """Daftar KRS, bisa difilter dengan NIM, nama, atau mata kuliah."""
        return [
            entry
            for entry in self.__service.enrollments
            if self._matches(
                keyword,
                entry.student.nim,
                entry.student.name,
                entry.course.code,
                entry.course.name,
            )
        ]

    def find_student(self, nim: str) -> Student | None:
        """Cari mahasiswa, None kalau tidak ada."""
        return next(
            (item for item in self.__service.students if item.nim == nim), None
        )

    def find_lecturer(self, nidn: str) -> Lecturer | None:
        """Cari dosen, None kalau tidak ada."""
        return next(
            (item for item in self.__service.lecturers if item.nidn == nidn),
            None,
        )

    def find_course(self, code: str) -> Course | None:
        """Cari mata kuliah, None kalau tidak ada."""
        return next(
            (item for item in self.__service.courses if item.code == code),
            None,
        )

    def enrollments_of_student(self, nim: str) -> list[CourseEnrollment]:
        """KRS milik satu mahasiswa."""
        return self.__service.enrollments_of_student(nim)

    def enrollments_of_course(self, code: str) -> list[CourseEnrollment]:
        """Peserta satu mata kuliah."""
        return self.__service.enrollments_of_course(code)

    def courses_of_lecturer(self, nidn: str) -> list[Course]:
        """Mata kuliah yang diampu satu dosen."""
        return self.__service.courses_of_lecturer(nidn)

    def credits_taken(self, nim: str) -> int:
        """Total SKS yang diambil satu mahasiswa."""
        return self.__service.credits_taken(nim)

    def add_student(self, nim: str, name: str, major: str) -> Result:
        """Tambah mahasiswa dari isian form."""
        return self.__run(
            lambda: self.__service.add_student(nim, name, major),
            f"Mahasiswa {name.strip()} ditambahkan.",
        )

    def add_student_from_json(self, json_string: str) -> Result:
        """Tambah mahasiswa dari teks JSON."""
        return self.__run(
            lambda: self.__service.add_student_from_json(json_string),
            "Mahasiswa dari JSON ditambahkan.",
        )

    def remove_student(self, nim: str) -> Result:
        """Hapus mahasiswa dan KRS-nya."""
        return self.__run(
            lambda: self.__service.remove_student(nim), "Mahasiswa dihapus."
        )

    def add_lecturer(self, nidn: str, name: str, department: str) -> Result:
        """Tambah dosen."""
        return self.__run(
            lambda: self.__service.add_lecturer(nidn, name, department),
            f"Dosen {name.strip()} ditambahkan.",
        )

    def remove_lecturer(self, nidn: str) -> Result:
        """Hapus dosen yang tidak sedang mengampu mata kuliah."""
        return self.__run(
            lambda: self.__service.remove_lecturer(nidn), "Dosen dihapus."
        )

    def add_course(
        self,
        code: str,
        name: str,
        credits: str,
        lecturer_id: str,
        quota: str,
        modules_text: str,
    ) -> Result:
        """Tambah mata kuliah. Modul silabus ditulis satu judul per baris."""
        titles = [
            line.strip() for line in modules_text.splitlines() if line.strip()
        ]
        return self.__run(
            lambda: self.__service.add_course(
                code=code,
                name=name,
                credits=to_int(credits, "SKS"),
                lecturer_id=lecturer_id,
                quota=to_int(quota, "Kuota"),
                modules_data=[{"title": title} for title in titles],
            ),
            f"Mata kuliah {name.strip()} ditambahkan.",
        )

    def remove_course(self, code: str) -> Result:
        """Hapus mata kuliah beserta KRS-nya."""
        return self.__run(
            lambda: self.__service.remove_course(code), "Mata kuliah dihapus."
        )

    def add_module(self, code: str, title: str, description: str) -> Result:
        """Tambah modul silabus ke mata kuliah."""
        return self.__run(
            lambda: self.__service.add_module(code, title, description),
            "Modul silabus ditambahkan.",
        )

    def enroll(self, nim: str, code: str) -> Result:
        """Daftarkan mahasiswa ke mata kuliah (isi KRS)."""
        return self.__run(
            lambda: self.__service.enroll(nim, code),
            "KRS berhasil didaftarkan.",
        )

    def drop_enrollment(self, nim: str, code: str) -> Result:
        """Batalkan KRS."""
        return self.__run(
            lambda: self.__service.drop_enrollment(nim, code),
            "KRS dibatalkan.",
        )

    def input_score(self, nim: str, code: str, score: str) -> Result:
        """Simpan nilai angka 0.00 sampai 4.00 untuk satu KRS."""
        return self.__run(
            lambda: self.__service.input_score(
                nim, code, to_float(score, "Nilai")
            ),
            "Nilai disimpan, IPK diperbarui.",
        )
