"""Kelas induk abstrak ISCO dan helper validasi yang dipakai bersama.

Semua kelas pengguna (mahasiswa, dosen) mewarisi User dari file ini, jadi
kontrak get_role_permissions() cuma didefinisikan satu kali di sini.
"""

from abc import ABC, abstractmethod
from typing import Any

from exceptions import InvalidDataError

type JsonDict = dict[str, Any]

GRADE_MIN = 0.0
GRADE_MAX = 4.0


def clean_text(value: str, label: str, min_length: int = 1) -> str:
    """Rapikan teks (buang spasi pinggir) dan pastikan panjangnya cukup."""
    cleaned = str(value).strip()
    if len(cleaned) < min_length:
        if min_length <= 1:
            raise InvalidDataError(f"{label} tidak boleh kosong.")
        raise InvalidDataError(f"{label} minimal {min_length} karakter.")
    return cleaned


def require_keys(data: JsonDict, *keys: str) -> None:
    """Pastikan semua field wajib ada di dictionary hasil baca JSON."""
    missing = [key for key in keys if key not in data]
    if missing:
        raise InvalidDataError(f"Field wajib belum ada: {', '.join(missing)}.")


def to_int(value: Any, label: str) -> int:
    """Ubah masukan (misal teks dari form) jadi bilangan bulat."""
    try:
        return int(str(value).strip())
    except ValueError as error:
        raise InvalidDataError(f"{label} harus berupa angka bulat.") from error


def to_float(value: Any, label: str) -> float:
    """Ubah masukan jadi desimal, koma ala Indonesia (3,5) juga diterima."""
    try:
        return float(str(value).strip().replace(",", "."))
    except ValueError as error:
        raise InvalidDataError(f"{label} harus berupa angka.") from error


class User(ABC):
    """Kontrak dasar semua pengguna ISCO.

    Kelas anak wajib meng-override get_role_permissions() supaya setiap
    peran punya daftar hak akses sendiri. ID dan nama disimpan privat,
    nama hanya bisa diganti lewat setter yang divalidasi.
    """

    role_label: str = "Pengguna"

    def __init__(self, user_id: str, name: str) -> None:
        self.__user_id = clean_text(user_id, "ID pengguna")
        self.name = name

    @property
    def user_id(self) -> str:
        """ID unik pengguna (NIM untuk mahasiswa, NIDN untuk dosen)."""
        return self.__user_id

    @property
    def name(self) -> str:
        """Nama lengkap pengguna."""
        return self.__name

    @name.setter
    def name(self, value: str) -> None:
        self.__name = clean_text(value, "Nama", min_length=3)

    @abstractmethod
    def get_role_permissions(self) -> list[str]:
        """Daftar hak akses sesuai peran, wajib diisi kelas anak."""

    def describe(self) -> str:
        """Ringkasan satu baris tentang pengguna ini."""
        return f"{self.role_label} {self.name} ({self.user_id})"
