"""Kelas-kelas konkret ISCO.

Isi file ini: Student dan Lecturer (turunan User), SyllabusModule dan Course
(relasi Composition), serta CourseEnrollment (relasi Aggregation).
"""

import json
import re
from typing import Self, override

from exceptions import (
    InvalidDataError,
    InvalidGradeError,
    InvalidNIDNError,
    InvalidNIMError,
)

from .base import (
    GRADE_MAX,
    GRADE_MIN,
    JsonDict,
    User,
    clean_text,
    require_keys,
    to_float,
    to_int,
)


class Student(User):
    """Mahasiswa ISCO.

    IPK disimpan di atribut privat __gpa dan hanya bisa diubah lewat setter
    yang menolak angka di luar 0.00 sampai 4.00.
    """

    role_label = "Mahasiswa"
    NIM_PATTERN = re.compile(r"\d{12}")

    def __init__(
        self, nim: str, name: str, major: str, gpa: float = 0.0
    ) -> None:
        nim = str(nim).strip()
        if not self.validate_nim(nim):
            raise InvalidNIMError(nim)
        super().__init__(nim, name)
        self.major = clean_text(major, "Program studi")
        self.__gpa = 0.0
        self.gpa = gpa

    @property
    def nim(self) -> str:
        """Nomor Induk Mahasiswa (sama dengan user_id)."""
        return self.user_id

    @property
    def entry_year(self) -> int:
        """Tahun angkatan, diambil dari dua digit pertama NIM."""
        return 2000 + int(self.nim[:2])

    @property
    def gpa(self) -> float:
        """IPK mahasiswa pada skala 0.00 sampai 4.00."""
        return self.__gpa

    @gpa.setter
    def gpa(self, value: float) -> None:
        if not GRADE_MIN <= value <= GRADE_MAX:
            raise InvalidGradeError("IPK", value)
        self.__gpa = round(float(value), 2)

    @override
    def get_role_permissions(self) -> list[str]:
        return ["lihat_jadwal", "ambil_mata_kuliah", "lihat_nilai"]

    def to_dict(self) -> JsonDict:
        """Ubah ke dictionary supaya bisa disimpan sebagai JSON."""
        return {
            "nim": self.nim,
            "name": self.name,
            "major": self.major,
            "gpa": self.gpa,
        }

    @staticmethod
    def validate_nim(nim: str) -> bool:
        """Cek format NIM: tepat 12 digit angka."""
        return bool(Student.NIM_PATTERN.fullmatch(str(nim).strip()))

    @classmethod
    def from_dict(cls, data: JsonDict) -> Self:
        """Bangun Student dari dictionary hasil baca JSON."""
        require_keys(data, "nim", "name", "major")
        return cls(
            nim=data["nim"],
            name=data["name"],
            major=data["major"],
            gpa=to_float(data.get("gpa", 0.0), "IPK"),
        )

    @classmethod
    def from_json_string(cls, json_string: str) -> Self:
        """Bikin Student langsung dari teks JSON, misalnya hasil tempel."""
        try:
            data = json.loads(json_string)
        except json.JSONDecodeError as error:
            raise InvalidDataError(
                f"Teks JSON tidak valid: {error.msg}."
            ) from error
        if not isinstance(data, dict):
            raise InvalidDataError("JSON harus berupa objek, contoh: { ... }.")
        return cls.from_dict(data)


class Lecturer(User):
    """Dosen ISCO yang mengampu mata kuliah."""

    role_label = "Dosen"
    NIDN_PATTERN = re.compile(r"\d{10}")

    def __init__(self, nidn: str, name: str, department: str) -> None:
        nidn = str(nidn).strip()
        if not self.validate_nidn(nidn):
            raise InvalidNIDNError(nidn)
        super().__init__(nidn, name)
        self.department = clean_text(department, "Departemen")

    @property
    def nidn(self) -> str:
        """Nomor Induk Dosen Nasional (sama dengan user_id)."""
        return self.user_id

    @override
    def get_role_permissions(self) -> list[str]:
        return ["kelola_mata_kuliah", "input_nilai", "lihat_mahasiswa"]

    def to_dict(self) -> JsonDict:
        """Ubah ke dictionary supaya bisa disimpan sebagai JSON."""
        return {
            "nidn": self.nidn,
            "name": self.name,
            "department": self.department,
        }

    @staticmethod
    def validate_nidn(nidn: str) -> bool:
        """Cek format NIDN: tepat 10 digit angka."""
        return bool(Lecturer.NIDN_PATTERN.fullmatch(str(nidn).strip()))

    @classmethod
    def from_dict(cls, data: JsonDict) -> Self:
        """Bangun Lecturer dari dictionary hasil baca JSON."""
        require_keys(data, "nidn", "name", "department")
        return cls(data["nidn"], data["name"], data["department"])


class SyllabusModule:
    """Satu modul silabus. Hidupnya menempel pada Course pemiliknya."""

    def __init__(self, number: int, title: str, description: str = "") -> None:
        self.number = number
        self.title = clean_text(title, "Judul modul")
        self.description = str(description).strip()

    def to_dict(self) -> JsonDict:
        """Ubah ke dictionary supaya bisa disimpan sebagai JSON."""
        return {
            "number": self.number,
            "title": self.title,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, number: int, data: JsonDict) -> Self:
        """Bangun modul dari dictionary, nomor mengikuti urutan di Course."""
        require_keys(data, "title")
        return cls(number, data["title"], data.get("description", ""))


class Course:
    """Mata kuliah dengan relasi Composition ke SyllabusModule.

    Objek SyllabusModule dibuat di dalam Course (di konstruktor atau lewat
    add_module) dan tidak pernah dipinjam dari luar. Kalau Course dibuang,
    modul-modulnya ikut hilang.
    """

    CODE_PATTERN = re.compile(r"[A-Z]{3}\d{4}")
    MIN_CREDITS = 1
    MAX_CREDITS = 6
    MIN_QUOTA = 1
    MAX_QUOTA = 200

    def __init__(
        self,
        code: str,
        name: str,
        credits: int,
        lecturer_id: str,
        quota: int = 40,
        modules_data: list[JsonDict] | None = None,
    ) -> None:
        code = str(code).strip().upper()
        if not self.validate_code(code):
            raise InvalidDataError(
                "Kode mata kuliah harus 3 huruf lalu 4 angka, contoh CSP2171."
            )
        self.__code = code
        self.name = clean_text(name, "Nama mata kuliah", min_length=3)
        self.lecturer_id = clean_text(lecturer_id, "Dosen pengampu")
        self.credits = credits
        self.quota = quota
        self.__modules: list[SyllabusModule] = [
            SyllabusModule.from_dict(number, item)
            for number, item in enumerate(modules_data or [], start=1)
        ]

    @property
    def code(self) -> str:
        """Kode mata kuliah, tidak bisa diubah setelah dibuat."""
        return self.__code

    @property
    def credits(self) -> int:
        """Bobot SKS mata kuliah."""
        return self.__credits

    @credits.setter
    def credits(self, value: int) -> None:
        if not self.MIN_CREDITS <= value <= self.MAX_CREDITS:
            raise InvalidDataError(
                f"SKS harus antara {self.MIN_CREDITS} sampai "
                f"{self.MAX_CREDITS}."
            )
        self.__credits = value

    @property
    def quota(self) -> int:
        """Jumlah maksimal peserta."""
        return self.__quota

    @quota.setter
    def quota(self, value: int) -> None:
        if not self.MIN_QUOTA <= value <= self.MAX_QUOTA:
            raise InvalidDataError(
                f"Kuota harus antara {self.MIN_QUOTA} sampai {self.MAX_QUOTA}."
            )
        self.__quota = value

    @property
    def modules(self) -> tuple[SyllabusModule, ...]:
        """Salinan read-only daftar modul, urut sesuai pertemuan."""
        return tuple(self.__modules)

    def add_module(self, title: str, description: str = "") -> SyllabusModule:
        """Buat modul baru langsung di dalam Course ini."""
        module = SyllabusModule(len(self.__modules) + 1, title, description)
        self.__modules.append(module)
        return module

    def to_dict(self) -> JsonDict:
        """Ubah ke dictionary (termasuk semua modulnya) untuk disimpan."""
        return {
            "code": self.code,
            "name": self.name,
            "credits": self.credits,
            "lecturer_id": self.lecturer_id,
            "quota": self.quota,
            "modules": [module.to_dict() for module in self.__modules],
        }

    @staticmethod
    def validate_code(code: str) -> bool:
        """Cek format kode mata kuliah: 3 huruf kapital + 4 angka."""
        return bool(Course.CODE_PATTERN.fullmatch(str(code).strip()))

    @classmethod
    def from_dict(cls, data: JsonDict) -> Self:
        """Bangun Course dari dictionary hasil baca JSON."""
        require_keys(data, "code", "name", "credits", "lecturer_id")
        return cls(
            code=data["code"],
            name=data["name"],
            credits=to_int(data["credits"], "SKS"),
            lecturer_id=data["lecturer_id"],
            quota=to_int(data.get("quota", 40), "Kuota"),
            modules_data=data.get("modules", []),
        )


class CourseEnrollment:
    """Pendaftaran satu mahasiswa ke satu mata kuliah (relasi Aggregation).

    Student, Course, dan Lecturer dibuat di luar lalu cuma dipegang sebagai
    referensi. Menghapus enrollment tidak menghapus ketiganya. Nilai
    disimpan privat di __score dengan skala 0.00 sampai 4.00.
    """

    GRADE_SCALE = (
        (4.0, "A"),
        (3.5, "B+"),
        (3.0, "B"),
        (2.5, "C+"),
        (2.0, "C"),
        (1.0, "D"),
        (0.0, "E"),
    )

    def __init__(
        self,
        student: Student,
        course: Course,
        lecturer: Lecturer,
        score: float | None = None,
    ) -> None:
        self.__student = student
        self.__course = course
        self.__lecturer = lecturer
        self.__score: float | None = None
        self.score = score

    @property
    def student(self) -> Student:
        """Mahasiswa peserta (referensi, bukan salinan)."""
        return self.__student

    @property
    def course(self) -> Course:
        """Mata kuliah yang diambil (referensi, bukan salinan)."""
        return self.__course

    @property
    def lecturer(self) -> Lecturer:
        """Dosen pengampu saat mahasiswa mendaftar."""
        return self.__lecturer

    @property
    def key(self) -> str:
        """Kunci unik pendaftaran, format 'NIM|KODE_MK'."""
        return f"{self.student.nim}|{self.course.code}"

    @property
    def score(self) -> float | None:
        """Nilai angka 0.00 sampai 4.00, None kalau belum dinilai."""
        return self.__score

    @score.setter
    def score(self, value: float | None) -> None:
        if value is not None and not GRADE_MIN <= value <= GRADE_MAX:
            raise InvalidGradeError("Nilai", value)
        self.__score = None if value is None else round(float(value), 2)

    @property
    def is_graded(self) -> bool:
        """True kalau nilai sudah diinput."""
        return self.__score is not None

    @property
    def grade_letter(self) -> str:
        """Nilai huruf (A, B+, dst) dari nilai angka."""
        return self.score_to_letter(self.__score)

    def to_dict(self) -> JsonDict:
        """Simpan hanya ID referensinya, bukan seluruh objek."""
        return {
            "nim": self.student.nim,
            "course_code": self.course.code,
            "lecturer_id": self.lecturer.nidn,
            "score": self.score,
        }

    @staticmethod
    def score_to_letter(score: float | None) -> str:
        """Konversi nilai angka ke huruf, tanda '-' kalau belum dinilai."""
        if score is None:
            return "-"
        for threshold, letter in CourseEnrollment.GRADE_SCALE:
            if score >= threshold:
                return letter
        return "E"

    @classmethod
    def from_dict(
        cls,
        data: JsonDict,
        student: Student,
        course: Course,
        lecturer: Lecturer,
    ) -> Self:
        """Bangun enrollment dari data tersimpan, objek rujukan dari luar."""
        score = data.get("score")
        return cls(
            student,
            course,
            lecturer,
            None if score is None else to_float(score, "Nilai"),
        )
