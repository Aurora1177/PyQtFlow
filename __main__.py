"""Entry when running: python -m qt_ui_builder (add parent of this package to PYTHONPATH, e.g. cd src from monorepo)."""

from __future__ import annotations

import sys

from PyQt6.QtWidgets import QApplication

from .main_window import DesignerMainWindow


def main() -> None:
    print("[PyQtFlow] 设计器已启动（不依赖 WebEngine）")
    app = QApplication(sys.argv)
    win = DesignerMainWindow()
    win.show()
    sys.exit(app.exec())
