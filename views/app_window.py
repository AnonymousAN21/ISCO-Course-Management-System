"""Jendela utama ISCO: sidebar, area halaman, footer, dan notifikasi."""

import tkinter as tk
from datetime import datetime

from controllers import AppController

from . import fonts, theme
from .base_page import BasePage
from .course_view import CourseView
from .dashboard_view import DashboardView
from .developer_dialog import DEVELOPER, DeveloperDialog
from .enrollment_view import EnrollmentView
from .lecturer_view import LecturerView
from .student_view import StudentView
from .widgets import CompassIcon, Divider, NavButton, Toast


class AppWindow(tk.Tk):
    """Jendela utama yang merangkai semua halaman ke controller."""

    PREFERRED_SIZE = (1280, 780)
    PAGE_SPECS = (
        ("dashboard", "Beranda", DashboardView),
        ("students", "Mahasiswa", StudentView),
        ("lecturers", "Dosen", LecturerView),
        ("courses", "Mata kuliah", CourseView),
        ("enrollments", "KRS dan nilai", EnrollmentView),
    )

    def __init__(self, controller: AppController) -> None:
        fonts.register_bundled_fonts()
        super().__init__()
        self._controller = controller
        self.title("ISCO - Integrated Student Community")
        self.configure(bg=theme.BG)
        self.minsize(980, 600)
        self._center_on_screen()
        theme.apply_theme(self)

        self._pages: dict[str, BasePage] = {}
        self._nav: dict[str, NavButton] = {}
        self._current_key: str | None = None

        self._build_footer()
        self._build_sidebar()
        self._build_stage()
        self._toast = Toast(self)

        controller.subscribe(self._refresh_pages)
        self.show_page("dashboard")
        if controller.startup_warning:
            self.after(
                600,
                lambda: self._toast.show(controller.startup_warning, False),
            )

    def _center_on_screen(self) -> None:
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        width = min(self.PREFERRED_SIZE[0], screen_width - 60)
        height = min(self.PREFERRED_SIZE[1], screen_height - 120)
        x = (screen_width - width) // 2
        y = max((screen_height - height) // 3, 0)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _build_footer(self) -> None:
        footer = tk.Frame(self, bg=theme.INDIGO, height=theme.FOOTER_HEIGHT)
        footer.pack(side="bottom", fill="x")
        footer.pack_propagate(False)
        tk.Frame(footer, bg=theme.AQUA, height=3).pack(side="top", fill="x")
        tk.Label(
            footer,
            text=f"© {datetime.now().year} ISCO, capstone PBO (CSP2171)",
            font=theme.FONT_SMALL,
            fg=theme.SIDEBAR_MUTED,
            bg=theme.INDIGO,
        ).pack(side="left", padx=theme.SPACE_SM)

        credit = tk.Label(
            footer,
            text=f"Dikembangkan oleh {DEVELOPER.name}  (klik untuk profil)",
            font=theme.FONT_SMALL,
            fg=theme.SIDEBAR_MUTED,
            bg=theme.INDIGO,
            cursor="hand2",
        )
        credit.pack(side="right", padx=theme.SPACE_SM)
        credit.bind("<Enter>", lambda _e: credit.configure(fg=theme.AQUA))
        credit.bind(
            "<Leave>", lambda _e: credit.configure(fg=theme.SIDEBAR_MUTED)
        )
        credit.bind("<Button-1>", lambda _e: DeveloperDialog(self))

    def _build_sidebar(self) -> None:
        sidebar = tk.Frame(self, bg=theme.INDIGO, width=theme.SIDEBAR_WIDTH)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        CompassIcon(sidebar).pack(pady=(30, 6))
        tk.Label(
            sidebar,
            text="ISCO",
            font=theme.FONT_BRAND,
            fg=theme.AQUA,
            bg=theme.INDIGO,
        ).pack()
        tk.Label(
            sidebar,
            text="Integrated Student Community",
            font=theme.FONT_SMALL_ITALIC,
            fg=theme.SIDEBAR_MUTED,
            bg=theme.INDIGO,
        ).pack(pady=(0, theme.SPACE_MD))
        Divider(sidebar, line=theme.BLUE, accent=theme.AQUA).pack(
            fill="x", padx=theme.SPACE_SM, pady=(0, theme.SPACE_SM)
        )

        for key, label, _page_class in self.PAGE_SPECS:
            button = NavButton(
                sidebar, label, lambda page=key: self.show_page(page)
            )
            button.pack(fill="x", padx=8, pady=2)
            self._nav[key] = button

    def _build_stage(self) -> None:
        content = tk.Frame(
            self, bg=theme.BG, padx=theme.SPACE_MD, pady=theme.SPACE_MD - 6
        )
        content.pack(side="left", fill="both", expand=True)
        for key, _label, page_class in self.PAGE_SPECS:
            self._pages[key] = page_class(
                content, self._controller, self._notify
            )

    def _notify(self, message: str, ok: bool = True) -> None:
        self._toast.show(message, ok)

    def _refresh_pages(self) -> None:
        for page in self._pages.values():
            page.refresh()

    def show_page(self, key: str) -> None:
        """Pindah ke halaman lain dengan efek geser singkat."""
        if key == self._current_key:
            return
        if self._current_key is not None:
            self._pages[self._current_key].place_forget()
            self._nav[self._current_key].set_active(False)
        self._current_key = key
        self._nav[key].set_active(True)
        page = self._pages[key]
        page.on_show()
        self._slide_in(page, 36)

    def _slide_in(self, page: BasePage, offset: float) -> None:
        if page is not self._pages[self._current_key]:
            return
        page.place(x=round(offset), y=0, relwidth=1, relheight=1)
        if offset > 0:
            following = offset * 0.6
            self.after(
                16, self._slide_in, page, following if following >= 1 else 0
            )
