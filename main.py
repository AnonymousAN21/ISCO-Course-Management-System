"""Titik masuk aplikasi ISCO (Integrated Student Community).

Jalankan dengan:  python main.py
File ini hanya merakit tiga lapisan MVC lalu menyalakan jendela utama.
"""

from pathlib import Path

from controllers import AppController
from models import AcademicService
from storage import JsonStorage
from views import AppWindow

DATA_FILE = Path(__file__).resolve().parent / "data" / "app_data.json"


def main() -> None:
    """Rakit Model, Controller, dan View lalu jalankan aplikasi."""
    storage = JsonStorage(DATA_FILE)
    controller = AppController(AcademicService(), storage)
    app = AppWindow(controller)
    app.mainloop()


if __name__ == "__main__":
    main()
