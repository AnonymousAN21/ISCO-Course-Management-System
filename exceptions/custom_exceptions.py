"""Hirarki eksepsi kustom untuk aplikasi ISCO.

Semua error yang sengaja dilempar aplikasi ini mewarisi IscoError, jadi
controller cukup menangkap satu kelas induk lalu menampilkan pesannya
ke pengguna tanpa bikin aplikasi crash.
"""


class IscoError(Exception):
    """Induk dari seluruh eksepsi kustom ISCO."""


class ValidationError(IscoError):
    """Dilempar kalau masukan data tidak lolos aturan validasi."""


class InvalidDataError(ValidationError):
    """Data umum yang kosong, terlalu pendek, atau formatnya keliru."""


class InvalidNIMError(ValidationError):
    """NIM tidak sesuai format 12 digit angka."""

    def __init__(self, nim: str) -> None:
        if nim:
            message = f"NIM '{nim}' tidak valid, harus 12 digit angka."
        else:
            message = "NIM wajib diisi, 12 digit angka."
        super().__init__(message)
        self.nim = nim


class InvalidNIDNError(ValidationError):
    """NIDN tidak sesuai format 10 digit angka."""

    def __init__(self, nidn: str) -> None:
        if nidn:
            message = f"NIDN '{nidn}' tidak valid, harus 10 digit angka."
        else:
            message = "NIDN wajib diisi, 10 digit angka."
        super().__init__(message)
        self.nidn = nidn


class InvalidGradeError(ValidationError):
    """Nilai atau IPK berada di luar rentang 0.00 sampai 4.00."""

    def __init__(self, label: str, value: float) -> None:
        super().__init__(
            f"{label} harus di antara 0.00 dan 4.00, bukan {value}."
        )
        self.value = value


class DuplicateDataError(IscoError):
    """Data dengan ID yang sama sudah ada."""

    def __init__(self, label: str, key: str) -> None:
        super().__init__(f"{label} dengan ID '{key}' sudah terdaftar.")


class DataNotFoundError(IscoError):
    """Data yang dicari tidak ditemukan."""

    def __init__(self, label: str, key: str) -> None:
        super().__init__(f"{label} '{key}' tidak ditemukan.")


class DataInUseError(IscoError):
    """Data tidak bisa dihapus karena masih dipakai data lain."""


class EnrollmentError(IscoError):
    """Induk untuk semua masalah saat proses pengisian KRS."""


class AlreadyEnrolledError(EnrollmentError):
    """Mahasiswa sudah terdaftar di mata kuliah yang sama."""

    def __init__(self, student_name: str, course_name: str) -> None:
        super().__init__(f"{student_name} sudah terdaftar di {course_name}.")


class CourseFullError(EnrollmentError):
    """Kuota mata kuliah sudah penuh."""

    def __init__(self, course_name: str, quota: int) -> None:
        super().__init__(f"Kuota {course_name} sudah penuh ({quota} peserta).")


class CreditLimitError(EnrollmentError):
    """Total SKS mahasiswa melewati batas per semester."""

    def __init__(self, used: int, requested: int, limit: int) -> None:
        super().__init__(
            f"SKS tidak cukup: sudah {used} SKS, tambah {requested} SKS "
            f"melewati batas {limit} SKS."
        )


class StorageError(IscoError):
    """Gagal membaca atau menulis berkas data."""
