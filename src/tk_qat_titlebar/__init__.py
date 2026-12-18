"""tk-qat-titlebar: a custom title bar for Tkinter on Windows, with menus and a
Quick Access Toolbar (QAT) like the one in Office apps."""
from ._win32 import enable_dpi_awareness
from .titlebar import DARK, LIGHT, TEXTS_EN, TEXTS_JA, QatItem, Theme, TitleBar

__all__ = ["TitleBar", "Theme", "QatItem", "DARK", "LIGHT", "TEXTS_EN", "TEXTS_JA", "enable_dpi_awareness"]
__version__ = "0.2.0"
