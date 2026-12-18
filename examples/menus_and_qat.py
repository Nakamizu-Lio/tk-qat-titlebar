"""Menus and a Quick Access Toolbar whose choice is saved between runs."""
import json
import os
import tkinter as tk

from tk_qat_titlebar import TitleBar, enable_dpi_awareness

SETTINGS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "qat_settings.json")

enable_dpi_awareness()
root = tk.Tk()
root.geometry("900x560")

status = tk.StringVar(value="Click a menu item or a toolbar button.")


def say(text):
    status.set(text)


def save_qat(keys):
    with open(SETTINGS, "w", encoding="utf-8") as f:
        json.dump(keys, f)


bar = TitleBar(root, title="Menus and QAT example", on_qat_change=save_qat)
bar.pack(side="top", fill="x")

file_menu = tk.Menu(root, tearoff=0)
file_menu.add_command(label="New", accelerator="Ctrl+N", command=lambda: say("File > New"))
file_menu.add_command(label="Open...", accelerator="Ctrl+O", command=lambda: say("File > Open"))
file_menu.add_command(label="Save", accelerator="Ctrl+S", command=lambda: say("File > Save"))
file_menu.add_separator()
file_menu.add_command(label="Exit", command=root.destroy)
bar.add_menu("&File", file_menu)

edit_menu = tk.Menu(root, tearoff=0)
edit_menu.add_command(label="Undo", command=lambda: say("Edit > Undo"))
edit_menu.add_command(label="Redo", command=lambda: say("Edit > Redo"))
bar.add_menu("&Edit", edit_menu)

help_menu = tk.Menu(root, tearoff=0)
help_menu.add_command(label="About", command=lambda: say("Help > About"))
bar.add_menu("&Help", help_menu)

# Glyphs from the Segoe Fluent Icons / Segoe MDL2 Assets font that ships with Windows
bar.add_qat_button("save", "Save", lambda: say("QAT: Save"), glyph="\uE74E")
bar.add_qat_button("undo", "Undo", lambda: say("QAT: Undo"), glyph="\uE7A7")
bar.add_qat_button("redo", "Redo", lambda: say("QAT: Redo"), glyph="\uE7A6")
bar.add_qat_button("play", "Play", lambda: say("QAT: Play"), glyph="\uE768", visible=False)
bar.add_qat_button("share", "Share", lambda: say("QAT: Share"), glyph="\uE72D", visible=False)

if os.path.exists(SETTINGS):
    with open(SETTINGS, encoding="utf-8") as f:
        bar.qat_visible = json.load(f)

tk.Label(root, textvariable=status, anchor="w", padx=12, pady=8).pack(side="bottom", fill="x")
tk.Label(root, text="Use the small arrow at the end of the toolbar to choose which buttons are shown.\n"
                    "Alt+F / Alt+E / Alt+H open the menus.").pack(expand=True)
root.mainloop()
