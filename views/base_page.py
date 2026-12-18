"""Kerangka dasar halaman: setiap halaman ISCO mewarisi BasePage."""

import tkinter as tk
from abc import ABC, abstractmethod
from collections.abc import Callable

from controllers import AppController, Result

from . import theme
from .dialogs import FormDialog, FormField
from .widgets import PageHeader


class BasePage(tk.Frame, ABC):
    """Halaman abstrak dengan pola template.

    Konstruktor membuat header lalu memanggil build(). Kelas anak cukup
    mengisi build() untuk menyusun widget dan refresh() untuk memuat ulang
    data.
    """

    title: str = ""
    subtitle: str = ""
    show_header: bool = True

    def __init__(
        self,
        parent: tk.Misc,
        controller: AppController,
        notify: Callable[..., None],
    ) -> None:
        super().__init__(parent, bg=theme.BG)
        self.controller = controller
        self.notify = notify
        if self.show_header:
            PageHeader(self, self.title, self.subtitle).pack(
                fill="x", pady=(0, theme.SPACE_SM)
            )
        self.build()

    @abstractmethod
    def build(self) -> None:
        """Susun semua widget halaman ini."""

    @abstractmethod
    def refresh(self) -> None:
        """Muat ulang data dari controller ke tampilan."""

    def on_show(self) -> None:
        """Dipanggil tiap kali halaman dibuka lewat menu."""
        self.refresh()

    def open_form(
        self,
        title: str,
        fields: list[FormField],
        handler: Callable[[dict[str, str]], Result],
        submit_label: str = "Simpan",
        message: str = "",
    ) -> None:
        """Buka dialog isian, hasil sukses otomatis tampil sebagai toast."""
        FormDialog(
            self,
            title=title,
            fields=fields,
            on_submit=handler,
            on_success=self.notify,
            submit_label=submit_label,
            message=message,
        )

    def confirm(
        self,
        title: str,
        message: str,
        action: Callable[[], Result],
        submit_label: str = "Hapus",
    ) -> None:
        """Buka dialog konfirmasi (merah) tanpa isian."""
        FormDialog(
            self,
            title=title,
            fields=[],
            on_submit=lambda _values: action(),
            on_success=self.notify,
            submit_label=submit_label,
            message=message,
            danger=True,
        )

    def warn_no_selection(self, noun: str) -> None:
        """Toast pengingat saat tombol aksi ditekan tanpa memilih baris."""
        self.notify(f"Pilih {noun} di tabel dulu, ya.", False)
