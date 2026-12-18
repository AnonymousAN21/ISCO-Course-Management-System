"""Penyimpanan data ISCO ke berkas JSON memakai pathlib.Path dan json."""

import json
from pathlib import Path

from exceptions import StorageError
from models.base import JsonDict


class JsonStorage:
    """Baca dan tulis status aplikasi ke satu berkas JSON."""

    def __init__(self, file_path: Path) -> None:
        self.__file_path = Path(file_path)

    @property
    def file_path(self) -> Path:
        """Lokasi berkas data."""
        return self.__file_path

    def load(self) -> JsonDict:
        """Baca isi berkas. Berkas belum ada atau kosong = data kosong."""
        if not self.__file_path.exists():
            return {}
        try:
            content = self.__file_path.read_text(encoding="utf-8")
            data = json.loads(content) if content.strip() else {}
        except json.JSONDecodeError as error:
            raise StorageError(
                f"Berkas data rusak ({error.msg}, baris {error.lineno})."
            ) from error
        except OSError as error:
            raise StorageError(
                f"Berkas data tidak bisa dibaca: {error}"
            ) from error
        else:
            if not isinstance(data, dict):
                raise StorageError("Isi berkas data harus berupa objek JSON.")
            return data

    def save(self, data: JsonDict) -> None:
        """Tulis lewat berkas sementara supaya hasilnya tidak setengah jadi."""
        temp_path = self.__file_path.with_suffix(".tmp")
        try:
            self.__file_path.parent.mkdir(parents=True, exist_ok=True)
            payload = json.dumps(data, indent=2, ensure_ascii=False)
            temp_path.write_text(payload, encoding="utf-8")
            temp_path.replace(self.__file_path)
        except (OSError, TypeError) as error:
            raise StorageError(f"Data gagal disimpan: {error}") from error
        finally:
            temp_path.unlink(missing_ok=True)

    def backup(self) -> Path | None:
        """Salin berkas yang ada ke .bak sebelum menimpa berkas rusak."""
        if not self.__file_path.exists():
            return None
        backup_path = self.__file_path.with_suffix(".bak")
        try:
            backup_path.write_bytes(self.__file_path.read_bytes())
        except OSError as error:
            raise StorageError(
                f"Cadangan data gagal dibuat: {error}"
            ) from error
        return backup_path
