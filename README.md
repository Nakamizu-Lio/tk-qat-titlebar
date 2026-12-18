# tk-qat-titlebar

A custom title bar for **Tkinter** windows on **Windows**, with **menus** and a **Quick Access Toolbar** (QAT) — the row of small buttons you know from Office apps.

[日本語の説明はこちら (README.ja.md)](README.ja.md)

![Dark theme](docs/images/dark.png)
![Light theme with Japanese texts](docs/images/light_ja.png)

## Features
- Replaces the Windows caption with a Tk frame you can put menus and buttons in.
- Keeps what users expect from a normal window, because Windows still does the work:
  - drag to move, **Snap** (drag to the screen edges), drag a maximized window to restore it
  - double-click to maximize / restore, resize from every edge and corner
  - taskbar button, minimize, Alt+Tab
  - maximized windows stop at the taskbar
  - the standard **window menu**: click the icon, right-click the bar, or press Alt+Space; double-click the icon to close
- Menus with Alt access keys (`"&File"` → Alt+F).
- Quick Access Toolbar: the user picks which buttons are shown, and reorders them in a built-in dialog (drag a row, or Move up / down); you get a callback to save the choice.
- Dark and light themes, or your own colors. English and Japanese texts built in, or your own.
- Pure Python standard library (`tkinter` + `ctypes`). No other dependencies.
- On macOS / Linux nothing is removed: the bar becomes a plain strip with the menus and the QAT under the native title bar.

## Requirements
- Windows 10 or 11
- Python 3.9 or later, Tk 8.6 or 9.0

## Install
Not on PyPI yet. Install from GitHub:
```
pip install git+https://github.com/Nakamizu-Lio/tk-qat-titlebar.git
```
or copy `src/tk_qat_titlebar` into your project.

## Quick start
```python
import tkinter as tk
from tk_qat_titlebar import TitleBar, enable_dpi_awareness

enable_dpi_awareness()          # before tk.Tk(): sharp text at 125 %, 150 %, ...
root = tk.Tk()
root.geometry("800x500")

bar = TitleBar(root, title="My App")
bar.pack(side="top", fill="x")  # the bar must be the first thing at the top

file_menu = tk.Menu(root, tearoff=0)
file_menu.add_command(label="Exit", command=root.destroy)
bar.add_menu("&File", file_menu)

bar.add_qat_button("save", "Save", lambda: print("save"), glyph="\uE74E")
bar.add_qat_button("undo", "Undo", lambda: print("undo"), glyph="\uE7A7")

root.mainloop()
```
More in [`examples/`](examples): `minimal.py`, `menus_and_qat.py` (saves the QAT choice), `light_theme_japanese.py`.

Already have a menu bar? Pass it as it is: `bar.set_menubar(menubar)` instead of `root.config(menu=menubar)`.

Used in the author's own (private) desktop app for making karaoke videos.

## API
### `TitleBar(window, *, title=None, icon=None, theme=DARK, texts=None, on_qat_change=None, qat_customizable=True, custom_frame=None, qat_reorder=True)`
| Argument | Meaning |
|---|---|
| `window` | the `tk.Tk` or `tk.Toplevel` to decorate |
| `title` | window title (also used for the taskbar and Alt+Tab) |
| `icon` | a `tk.PhotoImage`, or a text/glyph. Default: a "≡" glyph |
| `theme` | `DARK`, `LIGHT`, or your own `Theme(...)` |
| `texts` | dict overriding the texts; `TEXTS_JA` for Japanese |
| `on_qat_change` | called with the list of shown QAT keys when the user changes them |
| `qat_customizable` | show the small arrow button that lets the user choose QAT buttons |
| `custom_frame` | `False` keeps the native caption (the bar is then a plain strip) |
| `qat_reorder` | show "Reorder…" in the ▾ menu, which opens the built-in Reorder dialog. Set `False` if you use your own dialog (see `add_qat_menu_command`) |

Methods and properties:
- `add_menu(label, menu, *, access_key=None)` — add a `tk.Menu`; `&` marks the access key. `access_key` sets an Alt key without underlining (for labels with no Latin letter, e.g. `add_menu("ファイル", m, access_key="f")`).
- `set_menubar(menubar, access_keys=None)` — use the cascades of an existing menu bar (the `tk.Menu` you would pass to `window.config(menu=...)`). Call it again after rebuilding the menu bar. A cascade's `underline` marks its Alt key; `access_keys` maps labels to keys, e.g. `{"ファイル": "f"}`.
- `clear_menus()` — remove all menus.
- `open_menu(index)` — open a menu from code.
- `add_qat_button(key, label, command, *, glyph=None, image=None, visible=True)` — `visible` is the default state.
- `qat_visible` — get / set the keys of the shown QAT buttons, in order (e.g. restore a saved choice).
- `open_qat_reorder()` — open the built-in Reorder dialog from code. The user drags rows (or uses the buttons) to reorder, adds and removes buttons; OK applies and calls `on_qat_change`, Cancel changes nothing.
- `add_qat_menu_command(label, command)` — add a command to the ▾ menu, e.g. your own dialog.
- `set_title(text)`, `set_theme(theme)`, `toggle_maximize()`.

`Theme` fields: `bg`, `fg`, `fg_inactive`, `hover_bg`, `pressed_bg`, `close_hover_bg`, `close_hover_fg`, `separator`, `tooltip_bg`, `tooltip_fg`, `font`, `height` (at 100 %). Use `dataclasses.replace(DARK, font=("Yu Gothic UI", 9))` to change a few.

Icons: the examples use glyphs of **Segoe Fluent Icons** / **Segoe MDL2 Assets**, fonts that ship with Windows. They are not included in this package.

## Things to know
- **Never call a blocking Win32 function from a Tk event handler** (for example `SendMessage` of `WM_NCLBUTTONDOWN`, or `TrackPopupMenu`). While it blocks, Tk keeps calling into Python and Python aborts with `PyEval_RestoreThread: ... the GIL is released`. Use `PostMessage`. This package only posts.
- Create the `TitleBar` after setting `wm attributes -toolwindow`, `wm transient` or `wm overrideredirect`: changing those later may make Tk rebuild the window frame (not verified).
- Tk still believes the window has a caption, so its sizes would be a few pixels off. The package corrects this by wrapping the window's `geometry()`, `minsize()` and `maxsize()`.
- The package subclasses the window procedure (to stop maximized windows at the taskbar, on every monitor). It is removed when the window is destroyed, or with `bar.detach()`.

## Limitations
- The Windows 11 **Snap Layouts** flyout (hovering the maximize button) does not appear.
- While a menu is open, moving the mouse to another menu name does not switch menus.
- The window starts moving after the pointer moves a few pixels (the system drag threshold).
- Access-key underlines are always shown.

## Tested
| | Status |
|---|---|
| Windows 11, Python 3.14, Tk 9.0, 100 % scaling | tested (automatic tests and by hand) |
| Two monitors (1920×1080 primary + 4K secondary, both 100 %): moving, maximizing on either one | tested (by hand and with `tests/manual/multi_monitor_check.py`) |
| 125 % / 150 % / 200 % scaling | tested by hand |
| Win+Shift+Left / Right (moving a maximized window to the other monitor) | tested by hand |
| Monitors with different scaling at the same time (100 % primary + 150 % 4K): moving, maximizing, closing | tested (automatic tests, `tests/manual/multi_monitor_check.py`, pixel checks of the screen edges). On the 150 % monitor Windows stretches the window, so text there is slightly blurred, as in any system-DPI-aware app. A monitor to the left of or above a scaled monitor is **not tested yet** |
| Python 3.9, 3.11, 3.13, 3.14 on Windows (Tk 8.6 and 9.0) | automatic tests pass on GitHub Actions (`windows-latest`, one monitor). The mouse checks in `tests/manual` are not run there |
| Linux | GitHub Actions checks that the package imports and the pure helpers pass; there is no display, so the window tests are skipped. macOS: **not tested yet** |
| Windows 10 | **not tested yet** |
| Apps frozen with PyInstaller | **not tested yet** |

## Tests
```
set PYTHONPATH=src
python -m unittest discover -s tests -v
```
`tests/manual/mouse_check.py` checks dragging, snapping and the window menu with the **real mouse** (it moves your pointer for about 15 seconds). `tests/manual/multi_monitor_check.py` checks maximizing on a monitor that is not the primary one (needs two monitors).

## License
[MIT](LICENSE) © 2026 Nakamizu-Lio
