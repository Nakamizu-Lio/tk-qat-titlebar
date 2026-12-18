"""The smallest example: a window with a custom title bar."""
import tkinter as tk

from tk_qat_titlebar import TitleBar, enable_dpi_awareness

enable_dpi_awareness()          # before tk.Tk(): sharp text at 125 %, 150 %, ...
root = tk.Tk()
root.geometry("640x400")

bar = TitleBar(root, title="Minimal example")
bar.pack(side="top", fill="x")  # the bar must be the first thing at the top

tk.Label(root, text="Drag the title bar, double-click it, right-click it.").pack(expand=True)
root.mainloop()
