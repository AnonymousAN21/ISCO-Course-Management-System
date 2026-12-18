"""Fungsi kecil untuk mengubah data jadi teks yang enak dibaca di layar."""

from models import CourseEnrollment


def humanize(permission: str) -> str:
    """Ubah 'lihat_jadwal' jadi 'Lihat jadwal'."""
    return permission.replace("_", " ").capitalize()


def shorten(text: str, limit: int) -> str:
    """Potong teks panjang dan tambahkan elipsis."""
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def score_text(entry: CourseEnrollment) -> str:
    """Nilai KRS sebagai teks, misalnya '3.50 (B+)' atau 'belum dinilai'."""
    if not entry.is_graded:
        return "belum dinilai"
    return f"{entry.score:.2f} ({entry.grade_letter})"
