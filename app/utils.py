from __future__ import annotations

import os
import sys


def resource_path(relative_path: str) -> str:
    """Get absolute path to resource, works for dev and for PyInstaller bundle.

    When packaged with PyInstaller --onefile, resources are unpacked to sys._MEIPASS.
    """
    base_path = getattr(sys, "_MEIPASS", os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
    return os.path.join(base_path, relative_path)
