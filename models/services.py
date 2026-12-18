"""Service layer ISCO: seluruh alur bisnis akademik dikoordinasikan di sini.

AcademicService memegang semua data (mahasiswa, dosen, mata kuliah, KRS),
menjalankan aturan bisnis, lalu melempar eksepsi kustom kalau ada yang
dilanggar. Service tidak tahu apa pun soal tampilan maupun berkas.
"""

from collections.abc import Iterable

from exceptions import (
    AlreadyEnrolledError,
    CourseFullError,
    CreditLimitError,
    DataInUseError,
    DataNotFoundError,
    DuplicateDataError,
    InvalidDataError,
)

from .base import JsonDict, require_keys
from .domain import Course, CourseEnrollment, Lecturer, Student


class AcademicService:
    """Pengelola data dan aturan bisnis akademik ISCO."""

    MAX_CREDITS_PER_TERM = 24

    def __init__(self) -> None:
        self.__students: dict[str, Student] = {}
        self.__lecturers: dict[str, Lecturer] = {}
        self.__courses: dict[str, Course] = {}
        self.__enrollments: list[CourseEnrollment] = []

    @staticmethod
    def _find[T](collection: dict[str, T], key: str, label: str) -> T:
        """Ambil item lewat ID, lempar DataNotFoundError kalau tidak ada."""
        try:
            return collection[key]
        except KeyError as error:
            raise DataNotFoundError(label, key) from error

    @staticmethod
    def _register[T](
        collection: dict[str, T], key: str, item: T, label: str
    ) -> T:
        """Simpan item baru, tolak kalau ID-nya sudah dipakai."""
        if key in collection:
            raise DuplicateDataError(label, key)
        collection[key] = item
        return item

    @property
    def students(self) -> list[Student]:
        """Semua mahasiswa, urut NIM."""
        return sorted(
            self.__students.values(), key=lambda student: student.nim
        )

    @property
    def lecturers(self) -> list[Lecturer]:
        """Semua dosen, urut NIDN."""
        return sorted(
            self.__lecturers.values(), key=lambda lecturer: lecturer.nidn
        )

    @property
    def courses(self) -> list[Course]:
        """Semua mata kuliah, urut kode."""
        return sorted(self.__courses.values(), key=lambda course: course.code)

    @property
    def enrollments(self) -> list[CourseEnrollment]:
        """Semua KRS, urut NIM lalu kode mata kuliah."""
        return sorted(self.__enrollments, key=lambda entry: entry.key)

    def find_student(self, nim: str) -> Student:
        """Cari mahasiswa berdasarkan NIM."""
        return self._find(self.__students, nim, "Mahasiswa")

    def find_lecturer(self, nidn: str) -> Lecturer:
        """Cari dosen berdasarkan NIDN."""
        return self._find(self.__lecturers, nidn, "Dosen")

    def find_course(self, code: str) -> Course:
        """Cari mata kuliah berdasarkan kode."""
        return self._find(self.__courses, code, "Mata kuliah")

    def find_enrollment(self, nim: str, code: str) -> CourseEnrollment:
        """Cari KRS berdasarkan NIM dan kode mata kuliah."""
        for entry in self.__enrollments:
            if entry.key == f"{nim}|{code}":
                return entry
        raise DataNotFoundError("KRS", f"{nim}|{code}")

    def enrollments_of_student(self, nim: str) -> list[CourseEnrollment]:
        """Semua KRS milik satu mahasiswa."""
        return [
            entry for entry in self.enrollments if entry.student.nim == nim
        ]

    def enrollments_of_course(self, code: str) -> list[CourseEnrollment]:
        """Semua peserta satu mata kuliah."""
        return [
            entry for entry in self.enrollments if entry.course.code == code
        ]

    def courses_of_lecturer(self, nidn: str) -> list[Course]:
        """Mata kuliah yang diampu satu dosen."""
        return [
            course for course in self.courses if course.lecturer_id == nidn
        ]

    def credits_taken(self, nim: str) -> int:
        """Total SKS yang sedang diambil seorang mahasiswa."""
        return sum(
            entry.course.credits for entry in self.enrollments_of_student(nim)
        )

    def summary(self) -> dict[str, int]:
        """Hitungan ringkas untuk kartu statistik di beranda."""
        return {
            "students": len(self.__students),
            "lecturers": len(self.__lecturers),
            "courses": len(self.__courses),
            "enrollments": len(self.__enrollments),
        }

    def occupancy(self) -> list[tuple[Course, int]]:
        """Pasangan (mata kuliah, jumlah peserta) untuk grafik kuota."""
        return [
            (course, len(self.enrollments_of_course(course.code)))
            for course in self.courses
        ]

    def top_students(self, limit: int = 5) -> list[Student]:
        """Mahasiswa dengan IPK tertinggi (hanya yang sudah punya nilai)."""
        ranked = [student for student in self.students if student.gpa > 0]
        return sorted(ranked, key=lambda student: student.gpa, reverse=True)[
            :limit
        ]

    def add_student(self, nim: str, name: str, major: str) -> Student:
        """Daftarkan mahasiswa baru."""
        student = Student(nim, name, major)
        return self._register(
            self.__students, student.nim, student, "Mahasiswa"
        )

    def add_student_from_json(self, json_string: str) -> Student:
        """Daftarkan mahasiswa baru dari teks JSON (classmethod Student)."""
        student = Student.from_json_string(json_string)
        return self._register(
            self.__students, student.nim, student, "Mahasiswa"
        )

    def remove_student(self, nim: str) -> Student:
        """Hapus mahasiswa beserta seluruh KRS miliknya."""
        student = self.find_student(nim)
        self.__enrollments = [
            entry for entry in self.__enrollments if entry.student.nim != nim
        ]
        del self.__students[nim]
        return student

    def add_lecturer(self, nidn: str, name: str, department: str) -> Lecturer:
        """Daftarkan dosen baru."""
        lecturer = Lecturer(nidn, name, department)
        return self._register(
            self.__lecturers, lecturer.nidn, lecturer, "Dosen"
        )

    def remove_lecturer(self, nidn: str) -> Lecturer:
        """Hapus dosen, ditolak kalau masih mengampu mata kuliah."""
        lecturer = self.find_lecturer(nidn)
        teaching = self.courses_of_lecturer(nidn)
        if teaching:
            raise DataInUseError(
                f"{lecturer.name} masih mengampu {len(teaching)} mata kuliah. "
                "Hapus atau pindahkan mata kuliahnya dulu."
            )
        del self.__lecturers[nidn]
        return lecturer

    def add_course(
        self,
        code: str,
        name: str,
        credits: int,
        lecturer_id: str,
        quota: int = 40,
        modules_data: list[JsonDict] | None = None,
    ) -> Course:
        """Buat mata kuliah baru. Dosen pengampu harus sudah terdaftar."""
        self.find_lecturer(lecturer_id)
        course = Course(code, name, credits, lecturer_id, quota, modules_data)
        return self._register(
            self.__courses, course.code, course, "Mata kuliah"
        )

    def remove_course(self, code: str) -> Course:
        """Hapus mata kuliah, KRS terkait ikut hilang, IPK dihitung ulang."""
        course = self.find_course(code)
        affected = [
            entry.student for entry in self.enrollments_of_course(code)
        ]
        self.__enrollments = [
            entry for entry in self.__enrollments if entry.course.code != code
        ]
        del self.__courses[code]
        for student in affected:
            self._refresh_gpa(student)
        return course

    def add_module(
        self, code: str, title: str, description: str = ""
    ) -> Course:
        """Tambah modul silabus ke sebuah mata kuliah."""
        course = self.find_course(code)
        course.add_module(title, description)
        return course

    def enroll(self, nim: str, code: str) -> CourseEnrollment:
        """Proses KRS: mahasiswa mengambil mata kuliah.

        Aturan yang dicek berurutan: duplikat, kuota, lalu batas SKS.
        """
        student = self.find_student(nim)
        course = self.find_course(code)
        lecturer = self.find_lecturer(course.lecturer_id)
        if any(entry.key == f"{nim}|{code}" for entry in self.__enrollments):
            raise AlreadyEnrolledError(student.name, course.name)
        if len(self.enrollments_of_course(code)) >= course.quota:
            raise CourseFullError(course.name, course.quota)
        used = self.credits_taken(nim)
        if used + course.credits > self.MAX_CREDITS_PER_TERM:
            raise CreditLimitError(
                used, course.credits, self.MAX_CREDITS_PER_TERM
            )
        entry = CourseEnrollment(student, course, lecturer)
        self.__enrollments.append(entry)
        return entry

    def drop_enrollment(self, nim: str, code: str) -> CourseEnrollment:
        """Batalkan KRS dan hitung ulang IPK mahasiswanya."""
        entry = self.find_enrollment(nim, code)
        self.__enrollments.remove(entry)
        self._refresh_gpa(entry.student)
        return entry

    def input_score(
        self, nim: str, code: str, score: float
    ) -> CourseEnrollment:
        """Isi nilai sebuah KRS lalu perbarui IPK mahasiswa."""
        entry = self.find_enrollment(nim, code)
        entry.score = score
        self._refresh_gpa(entry.student)
        return entry

    @staticmethod
    def calculate_weighted_gpa(grades: Iterable[tuple[float, int]]) -> float:
        """Hitung IPK berbobot SKS dari pasangan (nilai, sks)."""
        total_credits = 0
        total_points = 0.0
        for score, credits in grades:
            total_credits += credits
            total_points += score * credits
        if total_credits == 0:
            return 0.0
        return round(total_points / total_credits, 2)

    def _refresh_gpa(self, student: Student) -> None:
        """Hitung ulang IPK dari semua KRS yang sudah bernilai."""
        grades = [
            (entry.score, entry.course.credits)
            for entry in self.enrollments_of_student(student.nim)
            if entry.score is not None
        ]
        student.gpa = self.calculate_weighted_gpa(grades)

    def to_dict(self) -> JsonDict:
        """Ubah seluruh isi service jadi dictionary siap simpan."""
        return {
            "students": [student.to_dict() for student in self.students],
            "lecturers": [lecturer.to_dict() for lecturer in self.lecturers],
            "courses": [course.to_dict() for course in self.courses],
            "enrollments": [entry.to_dict() for entry in self.enrollments],
        }

    def load_dict(self, data: JsonDict) -> None:
        """Muat isi service dari dictionary hasil baca JSON.

        Semua objek dibangun dulu di variabel sementara. Kalau ada yang
        gagal, isi service yang lama tidak berubah sama sekali.
        """
        try:
            students = {
                item.nim: item
                for item in map(Student.from_dict, data.get("students", []))
            }
            lecturers = {
                item.nidn: item
                for item in map(Lecturer.from_dict, data.get("lecturers", []))
            }
            courses = {
                item.code: item
                for item in map(Course.from_dict, data.get("courses", []))
            }
            enrollments = [
                self._restore_enrollment(item, students, lecturers, courses)
                for item in data.get("enrollments", [])
            ]
        except (TypeError, AttributeError, ValueError) as error:
            raise InvalidDataError(
                "Isi berkas data tidak sesuai format ISCO."
            ) from error
        self.__students = students
        self.__lecturers = lecturers
        self.__courses = courses
        self.__enrollments = enrollments

    @classmethod
    def _restore_enrollment(
        cls,
        item: JsonDict,
        students: dict[str, Student],
        lecturers: dict[str, Lecturer],
        courses: dict[str, Course],
    ) -> CourseEnrollment:
        """Sambungkan ID di data tersimpan kembali ke objek aslinya."""
        require_keys(item, "nim", "course_code", "lecturer_id")
        return CourseEnrollment.from_dict(
            item,
            student=cls._find(students, item["nim"], "Mahasiswa"),
            course=cls._find(courses, item["course_code"], "Mata kuliah"),
            lecturer=cls._find(lecturers, item["lecturer_id"], "Dosen"),
        )
