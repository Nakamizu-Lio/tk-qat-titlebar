# Changelog

This project follows [Semantic Versioning](https://semver.org/).

## 0.2.0 — unreleased
For apps that already have a menu bar and their own QAT settings.
- `set_menubar(menubar, access_keys=None)`: show the cascades of an existing `tk.Menu` menu bar; calling it again replaces the menus. `clear_menus()` removes them.
- `add_menu(..., access_key="f")`: an Alt key for labels with no Latin letter to underline (e.g. Japanese labels).
- Built-in **Reorder dialog** for the QAT: "Reorder…" in the ▾ menu (or `open_qat_reorder()`). Drag a row or use Move up / down, add and remove buttons; OK applies and calls `on_qat_change`. `qat_reorder=False` hides it for apps with their own dialog. New texts: `reorder`, `reorder_title`, `shown`, `available`, `add`, `remove`, `up`, `down`, `ok`, `cancel` (English and Japanese).
- `add_qat_menu_command(label, command)`: add your own commands to the ▾ menu (e.g. your own dialog).
- **Changed:** `qat_visible` keeps the order you give (it used to sort the buttons in the order they were added). A button switched on in the ▾ menu goes to the end.

## 0.1.0 — 2026-12-18
First version.
- `TitleBar`: replaces the Windows caption; keeps move, Snap, resize, minimize, maximize (stopping at the taskbar), the taskbar button and the standard window menu.
- Menus with Alt access keys.
- Quick Access Toolbar with a customize menu and an `on_qat_change` callback.
- `DARK` / `LIGHT` themes, `TEXTS_EN` / `TEXTS_JA`.
- Falls back to a plain strip on macOS / Linux.
- Maximized windows fit the work area of the monitor they are on, also when it is not the primary monitor (Windows adjusts `WM_GETMINMAXINFO` values for other monitors, which made the window spill over; the rectangle is now fixed in `WM_WINDOWPOSCHANGING`).
- Fixed: the window could not be closed after a button's tooltip was cancelled (hovering a button and leaving or clicking it within 0.6 s). The timer was cancelled through another widget, leaving a stale Tcl command that made `destroy()` fail.
- Fixed: a 1-pixel gap at the left and top of a maximized window on a monitor whose scaling differs from the app's (e.g. 150 % next to a 100 % primary). Windows stretches the window there and the odd border landed on a half pixel; the window now starts one pixel further out, as native windows do.
- `tests/manual/multi_monitor_check.py` now works in physical pixels, so it also drives monitors with different scaling.
