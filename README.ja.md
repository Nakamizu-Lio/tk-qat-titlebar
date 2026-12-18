# tk-qat-titlebar

**Windows** で動く **Tkinter** の窓に、自作のタイトルバーを付ける部品です。タイトルバーに **メニュー** と **クイック アクセス ツール バー**(QAT。Office のアプリにある、よく使うボタンを並べる所)を置けます。

[English README](README.md)

![暗いテーマ](docs/images/dark.png)
![明るいテーマ・日本語](docs/images/light_ja.png)

## できること
- Windows のタイトルバーを、メニューやボタンを置ける Tk の部品に置き換えます。
- 普通の窓と同じ動きは、Windows に任せたまま残ります。
  - ドラッグで移動、**スナップ**(画面の端へドラッグ)、最大化した窓をドラッグして元に戻す
  - ダブルクリックで最大化・元に戻す、四辺と四隅で大きさを変える
  - タスクバーのボタン、最小化、Alt+Tab
  - 最大化してもタスクバーに重ならない
  - Windows 標準の **窓のメニュー**: アイコンをクリック、タイトルバーを右クリック、または Alt+Space。アイコンのダブルクリックで閉じる
- メニューは Alt キーで開けます(`"&File"` なら Alt+F)。
- QAT: 並べるボタンを使う人が選べます。▾ の「並べ替え…」で開く窓で、行をドラッグして(または ↑上へ・↓下へ で)並べ替えもできます。選んだ内容と並び順は、保存用の関数(コールバック)で受け取れます。自分の並べ替えの窓を使うアプリは、`qat_reorder=False` で部品の窓を出さないようにできます。
- 暗い・明るいテーマ、または好きな色。文言は英語と日本語を用意してあり、差し替えもできます。
- 標準の Python だけで動きます(`tkinter` と `ctypes`)。ほかの部品は要りません。
- macOS・Linux では何も消しません。普通のタイトルバーの下に、メニューと QAT の帯として出ます。

## 動く環境
- Windows 10・11
- Python 3.9 以降、Tk 8.6・9.0

## 入れ方
まだ PyPI にはありません。GitHub から入れます。
```
pip install git+https://github.com/Nakamizu-Lio/tk-qat-titlebar.git
```
または、`src/tk_qat_titlebar` を自分のプロジェクトに写して使います。

## 使い方
```python
import tkinter as tk
from tk_qat_titlebar import TitleBar, TEXTS_JA, enable_dpi_awareness

enable_dpi_awareness()          # tk.Tk() の前に。拡大率 125%・150% でも文字がぼやけない
root = tk.Tk()
root.geometry("800x500")

bar = TitleBar(root, title="マイアプリ", texts=TEXTS_JA)
bar.pack(side="top", fill="x")  # いちばん上に置く

file_menu = tk.Menu(root, tearoff=0)
file_menu.add_command(label="終了", command=root.destroy)
bar.add_menu("ファイル(&F)", file_menu)

bar.add_qat_button("save", "保存", lambda: print("保存"), glyph="\uE74E")
bar.add_qat_button("undo", "元に戻す", lambda: print("元に戻す"), glyph="\uE7A7")

root.mainloop()
```
日本語を表示するときは、`dataclasses.replace(DARK, font=("Yu Gothic UI", 9))` のように、日本語の文字がある書体を指定してください。
ほかの例は [`examples/`](examples) にあります。

もうメニューバーがあるアプリでは、`root.config(menu=menubar)` の代わりに `bar.set_menubar(menubar)` と渡すだけで、そのメニューがタイトルバーに並びます。日本語の名前のメニューは、`bar.set_menubar(menubar, access_keys={"ファイル": "f"})` のように Alt キーを決められます。

作者が自分で作っている非公開のデスクトップアプリ(カラオケ動画を作るアプリ)で使っています。

## 使い方の詳細
引数・メソッドの一覧は [README.md の API](README.md#api) を見てください。

## 知っておいてほしいこと
- **Tk のイベント処理の中から、「終わるまで戻らない」Windows の命令を呼ばないでください**(`WM_NCLBUTTONDOWN` を `SendMessage` で送る、`TrackPopupMenu` など)。待っている間に Tk が Python を呼び、Python が `PyEval_RestoreThread: ... the GIL is released` で落ちます。`PostMessage` を使ってください。この部品は `PostMessage` だけを使っています。
- `wm attributes -toolwindow`・`wm transient`・`wm overrideredirect` は、`TitleBar` を作る前に設定してください。後から変えると、Tk が窓の枠を作り直すことがあります(未確認)。
- Tk は窓にタイトルバーがあるつもりで大きさを計算するので、数ピクセルずれます。この部品は、窓の `geometry()`・`minsize()`・`maxsize()` を包んで、ずれを直しています。
- 最大化したときに(どのモニターでも)タスクバーで止めるため、窓の処理を差し替えています。窓を閉じたとき(または `bar.detach()`)に元に戻します。

## できないこと
- Windows 11 の **スナップレイアウト**(最大化ボタンにマウスを乗せると出る表)は出ません。
- メニューを開いたまま、隣のメニュー名にマウスを乗せても切り替わりません。
- マウスを数ピクセル動かしてから、窓が動き始めます(Windows のドラッグの決まり)。
- Alt キーの文字の下線は、いつも出ています。

## 確かめたこと
| 環境 | 状態 |
|---|---|
| Windows 11・Python 3.14・Tk 9.0・拡大率 100% | 確認済み(自動テストと手での確認) |
| モニター 2 台(主モニター 1920×1080 ＋ 4K、どちらも 100%): 移動、どちらのモニターでの最大化も | 確認済み(手と `tests/manual/multi_monitor_check.py`) |
| 拡大率 125%・150%・200% | 手で確認済み |
| Win+Shift+←/→(最大化したまま別のモニターへ移す) | 手で確認済み |
| 拡大率がモニターごとに違う場合(主モニター 100% ＋ 4K 150%): 移動、最大化、閉じる | 確認済み(自動テスト、`tests/manual/multi_monitor_check.py`、画面の端のピクセルの確認)。150% のモニターでは Windows が窓を引き伸ばすので、文字が少しぼやけます(拡大率の違うモニターに対応していない、ほかのアプリと同じ)。拡大率の違うモニターの左や上に、さらに別のモニターがある場合は **まだ** |
| Windows で Python 3.9・3.11・3.13・3.14(Tk 8.6 と 9.0) | GitHub の自動チェック(`windows-latest`、モニター 1 台)で自動テストが通る。`tests/manual` のマウスの確認は、そこでは流していない |
| Linux | GitHub の自動チェックで、読み込めることと計算だけのテストを確認。画面がないので、窓を作るテストは飛ばしている。macOS は **まだ** |
| Windows 10 | **まだ** |
| PyInstaller で exe にしたアプリ | **まだ** |

## テスト
```
set PYTHONPATH=src
python -m unittest discover -s tests -v
```
`tests/manual/mouse_check.py` は、ドラッグ・スナップ・窓のメニューを **本物のマウス** で確かめます(15 秒ほど、マウスが勝手に動きます)。`tests/manual/multi_monitor_check.py` は、主モニター以外のモニターでの最大化を確かめます(モニターが 2 台要ります)。

## ライセンス
[MIT](LICENSE) © 2026 Nakamizu-Lio
