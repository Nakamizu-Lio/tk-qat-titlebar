"""Make the screenshots used in the README (Windows only, needs Pillow).

    python tools/screenshots.py
"""
import ctypes
import os
import sys
import tkinter as tk
from dataclasses import replace

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

from PIL import ImageGrab  # noqa: E402

from tk_qat_titlebar import DARK, LIGHT, TEXTS_JA, TitleBar, enable_dpi_awareness  # noqa: E402
from tk_qat_titlebar import _win32 as w32  # noqa: E402

OUT = os.path.join(ROOT, "docs", "images")


def build(theme, texts, title, menus, qat, body, font=None):
    root = tk.Tk()
    root.geometry("760x300+200+200")
    root.attributes("-topmost", True)
    bar = TitleBar(root, title=title, theme=theme, texts=texts)
    bar.pack(side="top", fill="x")
    for label in menus:
        bar.add_menu(label, tk.Menu(root, tearoff=0))
    for key, label, glyph in qat:
        bar.add_qat_button(key, label, lambda: None, glyph=glyph)
    tk.Label(root, text=body, font=font or ("Segoe UI", 10)).pack(expand=True)
    return root, bar


def shoot(root, bar, name):
    def grab():
        ctypes.windll.user32.SetCursorPos(5, 5)  # keep the pointer away from the buttons
        root.lift()
        root.focus_force()
        root.update()
        root.after(400, lambda: (ImageGrab.grab(bbox=w32.visible_rect(bar._hwnd), all_screens=True)
                                 .save(os.path.join(OUT, name)), root.destroy()))
    root.after(800, grab)
    root.mainloop()


def main():
    enable_dpi_awareness()
    os.makedirs(OUT, exist_ok=True)
    qat = [("save", "Save", "\uE74E"), ("undo", "Undo", "\uE7A7"), ("redo", "Redo", "\uE7A6")]
    root, bar = build(DARK, None, "My App", ["&File", "&Edit", "&View", "&Help"], qat,
                      "Menus and a Quick Access Toolbar in the title bar")
    shoot(root, bar, "dark.png")
    jp = ("Yu Gothic UI", 9)
    root, bar = build(replace(LIGHT, font=jp), TEXTS_JA, "マイアプリ",
                      ["ファイル(&F)", "編集(&E)", "表示(&V)", "ヘルプ(&H)"],
                      [("save", "保存", "\uE74E"), ("undo", "元に戻す", "\uE7A7"), ("redo", "やり直し", "\uE7A6")],
                      "明るいテーマ・日本語の例", font=("Yu Gothic UI", 10))
    shoot(root, bar, "light_ja.png")
    print("saved to", OUT)


if __name__ == "__main__":
    main()
