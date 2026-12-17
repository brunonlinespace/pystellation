from __future__ import annotations

import sys
from importlib.resources import files

from PySide6.QtWidgets import QApplication

from . import __version__
from .main_window import MainWindow
from .theme import apply_theme


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Pystellation")
    app.setOrganizationName("brunonlinespace")
    app.setApplicationVersion(__version__)
    apply_theme(app)
    window = MainWindow()
    icon = files("pystellation").joinpath("assets/pystellation_logo.png")
    window.set_icon(icon)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
