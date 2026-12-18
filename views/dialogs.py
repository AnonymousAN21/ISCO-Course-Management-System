"""Dialog form serbaguna: satu kelas untuk semua isian data di ISCO."""

import tkinter as tk
from collections.abc import Callable
from dataclasses import dataclass
from tkinter import ttk

from controllers import Result

from . import theme
from .widgets import RoundedButton, center_over, fade_in, styled_entry


@dataclass(frozen=True)
class FormField:
    """Deskripsi satu isian: kind bisa 'entry', 'combo', atau 'text'."""

    key: str
    label: str
    kind: str = "entry"
    options: tuple[str, ...] = ()
    default: str = ""
    hint: str = ""


def option_id(option: str) -> str:
    """Ambil ID dari pilihan combobox berformat 'ID | keterangan'."""
    return option.split(" | ")[0].strip()


class FormDialog(tk.Toplevel):
    """Dialog modal berisi isian dinamis.

    Tombol simpan memanggil on_submit(values). Kalau hasilnya gagal, pesan
    errornya tampil di dalam dialog. Kalau berhasil, dialog menutup dan
    on_success(pesan) dipanggil.
    """

    DIALOG_WIDTH = 520

    def __init__(
        self,
        parent: tk.Misc,
        title: str,
        fields: list[FormField],
        on_submit: Callable[[dict[str, str]], Result],
        on_success: Callable[[str], None],
        submit_label: str = "Simpan",
        message: str = "",
        danger: bool = False,
    ) -> None:
        super().__init__(parent, bg=theme.BG)
        self.withdraw()
        self.title(title)
        self.transient(parent.winfo_toplevel())
        self.resizable(False, False)
        self.minsize(self.DIALOG_WIDTH, 0)
        self.configure(highlightthickness=3, highlightbackground=theme.INDIGO)
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass

        self._fields = fields
        self._on_submit = on_submit
        self._on_success = on_success
        self._inputs: dict[str, tk.Widget] = {}

        body = tk.Frame(
            self, bg=theme.BG, padx=theme.SPACE_MD, pady=theme.SPACE_MD
        )
        body.pack(fill="both", expand=True)
        tk.Label(
            body,
            text=title,
            font=theme.FONT_H2,
            fg=theme.INDIGO,
            bg=theme.BG,
        ).pack(anchor="w")
        if message:
            tk.Label(
                body,
                text=message,
                font=theme.FONT_BODY,
                fg=theme.INK,
                bg=theme.BG,
                wraplength=self.DIALOG_WIDTH - 2 * theme.SPACE_MD,
                justify="left",
            ).pack(anchor="w", pady=(10, 0))
        for field in fields:
            self._add_field(body, field)

        self._error = tk.Label(
            body,
            text="",
            font=theme.FONT_BODY,
            fg=theme.DANGER,
            bg=theme.BG,
            wraplength=self.DIALOG_WIDTH - 2 * theme.SPACE_MD,
            justify="left",
        )
        self._error.pack(anchor="w", pady=(12, 0))

        buttons = tk.Frame(body, bg=theme.BG)
        buttons.pack(fill="x", pady=(theme.SPACE_SM, 0))
        RoundedButton(
            buttons,
            submit_label,
            self._submit,
            primary=not danger,
            danger=danger,
        ).pack(side="right")
        RoundedButton(buttons, "Batal", self.destroy).pack(
            side="right", padx=10
        )

        self.bind("<Escape>", lambda _event: self.destroy())
        self.bind("<Return>", self._on_return)
        center_over(self, parent)
        self.deiconify()
        self.wait_visibility()
        self.grab_set()
        fade_in(self)
        first = next(iter(self._inputs.values()), None)
        if first is not None:
            first.focus_set()

    def _add_field(self, parent: tk.Frame, field: FormField) -> None:
        tk.Label(
            parent,
            text=field.label,
            font=theme.FONT_BOLD,
            fg=theme.INK,
            bg=theme.BG,
        ).pack(anchor="w", pady=(theme.SPACE_SM, 4))
        if field.kind == "combo":
            widget: tk.Widget = ttk.Combobox(
                parent,
                values=list(field.options),
                state="readonly",
                style="Isco.TCombobox",
                font=theme.FONT_BODY,
            )
            widget.set(
                field.default or (field.options[0] if field.options else "")
            )
            widget.pack(fill="x")
        elif field.kind == "text":
            widget = tk.Text(
                parent,
                height=6,
                font=theme.FONT_BODY,
                bg=theme.SURFACE,
                fg=theme.INK,
                insertbackground=theme.INDIGO,
                selectbackground=theme.AQUA,
                selectforeground=theme.INK,
                relief="flat",
                highlightthickness=2,
                highlightbackground=theme.BORDER,
                highlightcolor=theme.BLUE,
                padx=8,
                pady=8,
            )
            widget.insert("1.0", field.default)
            widget.pack(fill="x")
        else:
            variable = tk.StringVar(value=field.default)
            widget = styled_entry(parent, variable)
            widget.pack(fill="x", ipady=7)
        if field.hint:
            tk.Label(
                parent,
                text=field.hint,
                font=theme.FONT_SMALL_ITALIC,
                fg=theme.MUTED,
                bg=theme.BG,
            ).pack(anchor="w", pady=(3, 0))
        self._inputs[field.key] = widget

    def _read_values(self) -> dict[str, str]:
        values: dict[str, str] = {}
        for key, widget in self._inputs.items():
            if isinstance(widget, tk.Text):
                values[key] = widget.get("1.0", "end").strip()
            else:
                values[key] = widget.get().strip()
        return values

    def _on_return(self, _event: tk.Event) -> None:
        if not isinstance(self.focus_get(), tk.Text):
            self._submit()

    def _submit(self) -> None:
        result = self._on_submit(self._read_values())
        if result.ok:
            self.destroy()
            self._on_success(result.message)
        else:
            self._error.configure(text=result.message)
