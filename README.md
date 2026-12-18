# ISCO (Integrated Student Community)

Aplikasi desktop berbasis **Tkinter** untuk mengelola mahasiswa, dosen, mata kuliah, KRS, dan nilai.
Dibuat sebagai Capstone Project 2 Minggu mata kuliah Pemrograman Berorientasi Objek (CSP2171),
Universitas Sam Ratulangi, dengan domain **Opsi A: Smart Academic & Course Management System**.

Tampilannya ceria dan bergaya "sticker": palet empat warna (`#F0EFE0` krem, `#83D7EA` aqua,
`#4688BD` biru, `#304B8E` indigo), font **Lilita One** untuk judul dan **Comic Neue** untuk isi,
tombol pil yang naik saat di-hover, gelembung dan kompas yang bergerak, serta transisi halaman.

## Fitur

- **Beranda**: statistik animasi, grafik isi kuota mata kuliah, peringkat IPK.
- **Mahasiswa**: tambah (form atau tempel JSON), hapus, cari, lihat detail dan hak akses peran.
- **Dosen**: tambah, hapus (ditolak kalau masih mengampu mata kuliah), lihat mata kuliah yang diampu.
- **Mata kuliah**: tambah beserta modul silabus, tambah modul, hapus, silabus tampil sebagai "rute" pertemuan.
- **KRS dan nilai**: daftarkan KRS (cek duplikat, kuota, batas 24 SKS), input nilai 0.00 sampai 4.00,
  IPK dihitung ulang otomatis (berbobot SKS).
- **Footer**: klik "Dikembangkan oleh ..." untuk membuka profil pengembang.
- Semua perubahan otomatis tersimpan ke `data/app_data.json`.

## Kebutuhan

| Kebutuhan | Versi |
|---|---|
| Python | **3.12 atau lebih baru** (memakai sintaks `type`, generik `def f[T]`, dan `typing.override`) |
| pip | 23.0 atau lebih baru (bawaan Python 3.12, hanya dibutuhkan kalau mau membuat virtual environment) |
| Tkinter / Tk | 8.6 (sudah ikut di installer Python untuk Windows dan macOS) |
| Library tambahan | **Tidak ada**, semuanya pustaka standar |
| Font | Sudah dibundel di `assets/fonts` (lisensi OFL), tidak perlu dipasang manual |

## Cara menjalankan

```bash
# 1. masuk ke folder proyek
cd isco_capstone_project

# 2. (opsional) buat virtual environment
python -m venv .venv
# Windows : .venv\Scripts\activate
# macOS/Linux : source .venv/bin/activate

# 3. (opsional) pasang requirements, isinya kosong karena tidak ada dependensi
pip install -r requirements.txt

# 4. jalankan
python main.py
```

Pengguna **Linux (Ubuntu/Debian)** perlu memasang Tkinter dulu: `sudo apt install python3-tk`.
Di sebagian sistem perintahnya `python3 main.py`.

## Struktur proyek (MVC)

```
isco_capstone_project/
├── main.py                  titik masuk, merakit Model, Controller, View
├── models/                  MODEL
│   ├── base.py              User(ABC) + helper validasi
│   ├── domain.py            Student, Lecturer, Course, SyllabusModule, CourseEnrollment
│   └── services.py          AcademicService: alur bisnis KRS, nilai, IPK
├── views/                   VIEW (Tkinter)
│   ├── app_window.py        jendela utama, sidebar, footer, notifikasi
│   ├── base_page.py         BasePage(ABC): kerangka semua halaman
│   ├── *_view.py            halaman Beranda, Mahasiswa, Dosen, Mata kuliah, KRS
│   ├── dialogs.py           dialog form serbaguna
│   ├── developer_dialog.py  profil pengembang
│   ├── widgets.py           komponen UI yang dipakai ulang
│   ├── theme.py             palet warna, ukuran font, dan spasi
│   ├── fonts.py             pemuat font bawaan proyek
│   └── formatters.py        helper teks tampilan
├── controllers/
│   └── app_controller.py    CONTROLLER: penghubung View dan Model, penanganan eksepsi
├── exceptions/
│   └── custom_exceptions.py hirarki eksepsi kustom
├── storage/
│   └── persistence.py       JsonStorage (json + pathlib.Path)
├── assets/                  foto pengembang dan font (Lilita One, Comic Neue)
└── data/app_data.json       data contoh (fiktif)
```

Alur data: **View** memanggil **Controller**, Controller meneruskan ke **AcademicService** (Model),
lalu hasilnya disimpan lewat **JsonStorage**. Setelah itu Controller memberi tahu semua halaman
untuk menyegarkan tampilan. View tidak pernah menyentuh Model atau berkas secara langsung.

## Letak konsep PBO

| Konsep | Lokasi |
|---|---|
| Abstraksi | `models/base.py`: `User(ABC)` dengan `@abstractmethod get_role_permissions()`; `views/base_page.py`: `BasePage(ABC)` |
| Pewarisan dan delegasi | `Student` dan `Lecturer` di `models/domain.py`, memanggil `super().__init__()` dan meng-override dengan `@override` |
| Composition | `Course` membuat sendiri objek `SyllabusModule` (di konstruktor dan `add_module`) |
| Aggregation | `CourseEnrollment` menerima `Student`, `Course`, `Lecturer` dari luar lewat parameter |
| Enkapsulasi | `__gpa`, `__score`, `__credits`, `__quota` dengan getter dan setter ber-validasi (nilai 0.00 sampai 4.00) |
| Instance, class, static method | `add_module()`; `from_json_string()` dan `from_dict()`; `validate_nim()`, `validate_code()`, `score_to_letter()` |
| Eksepsi kustom | `exceptions/custom_exceptions.py`: 14 kelas bertingkat dari `IscoError` |
| try-except-else-finally | `AppController.__run()` dan `JsonStorage.save()` |
| Persistensi | `storage/persistence.py` memakai `json` dan `pathlib.Path` |
| Type hints | seluruh kode, termasuk `type JsonDict = ...` dan `Self` (Python 3.12) |

## Skenario demo eksepsi

1. **Mahasiswa**, Tambah mahasiswa, isi NIM `123`: ditolak (`InvalidNIMError`).
2. **KRS dan nilai**, Daftarkan KRS ke `CSP2191` (kuotanya 3 dan sudah penuh): ditolak (`CourseFullError`).
3. **KRS dan nilai**, pilih satu baris, Input nilai `4,5`: ditolak (`InvalidGradeError`).
4. **Dosen**, hapus dosen yang masih mengampu mata kuliah: ditolak (`DataInUseError`).
5. Rusak-rusakan `data/app_data.json` lalu jalankan ulang: aplikasi tetap jalan dengan data kosong,
   berkas lama dicadangkan ke `app_data.bak`.

## Catatan font

Font dibundel di `assets/fonts` dan didaftarkan otomatis saat aplikasi menyala (Windows dan Linux, tanpa
library tambahan). Di macOS atau kalau pendaftaran gagal, aplikasi memakai font sistem yang mirip
(Chalkboard SE, Comic Sans MS, atau Trebuchet MS), jadi tetap jalan tanpa error.
Lilita One dan Comic Neue berlisensi SIL Open Font License (lihat berkas `OFL_*.txt`).

## Reset data

Hapus isi `data/app_data.json` (atau hapus berkasnya) untuk mulai dari data kosong.

## Pengembang

**Reeve Andrew Gracio Tangel**, NIM 250211060069,
[LinkedIn](https://www.linkedin.com/in/andrew-tangel-a6161b410/)
