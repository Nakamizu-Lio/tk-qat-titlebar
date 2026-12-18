"""Light theme, Japanese texts and a font with Japanese characters."""
import tkinter as tk
from dataclasses import replace

from tk_qat_titlebar import LIGHT, TEXTS_JA, TitleBar, enable_dpi_awareness

enable_dpi_awareness()
root = tk.Tk()
root.geometry("800x480")

theme = replace(LIGHT, font=("Yu Gothic UI", 9))
bar = TitleBar(root, title="明るいテーマの例", theme=theme, texts=TEXTS_JA)
bar.pack(side="top", fill="x")

m = tk.Menu(root, tearoff=0, font=("Yu Gothic UI", 9))
m.add_command(label="開く…")
m.add_command(label="保存")
m.add_separator()
m.add_command(label="終了", command=root.destroy)
bar.add_menu("ファイル(&F)", m)

bar.add_qat_button("save", "保存", lambda: None, glyph="\uE74E")
bar.add_qat_button("undo", "元に戻す", lambda: None, glyph="\uE7A7")

tk.Label(root, text="タイトル欄をドラッグ・ダブルクリック・右クリックしてみてください。",
         font=("Yu Gothic UI", 10)).pack(expand=True)
root.mainloop()
