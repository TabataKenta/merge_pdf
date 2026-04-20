"""PDF結合ツール — リファクタリング版"""

from __future__ import annotations

import os
import threading
from dataclasses import dataclass, field
from typing import Optional

import tkinter as tk
from tkinter import filedialog, messagebox

from PyPDF2 import PdfReader, PdfMerger
from pdf2image import convert_from_path
from PIL import Image, ImageTk

# ── 定数 ──────────────────────────────────────────────────
THUMB_W = 100
THUMB_H = 140
ROW_HEIGHT = 160
WIN_INITIAL = "500x400"
WIN_MAX_RATIO = 0.8


# ── データモデル（UIに非依存） ────────────────────────────
@dataclass
class PDFItem:
    path: str
    name: str = field(init=False)
    pages: int = field(init=False, default=0)
    # thumbnail は UI スレッドで生成する必要があるため None で初期化
    _raw_thumb: Optional[Image.Image] = field(init=False, default=None, repr=False)
    thumbnail: Optional[ImageTk.PhotoImage] = field(init=False, default=None, repr=False)

    def __post_init__(self) -> None:
        self.name = os.path.basename(self.path)

    # ワーカースレッドで呼び出す（PIL Image だけ生成）
    def load_in_background(self) -> None:
        self._load_page_count()
        self._load_raw_thumbnail()

    def _load_page_count(self) -> None:
        try:
            reader = PdfReader(self.path)
            self.pages = len(reader.pages)
        except Exception:
            self.pages = -1

    def _load_raw_thumbnail(self) -> None:
        try:
            images = convert_from_path(self.path, first_page=1, last_page=1)
            self._raw_thumb = images[0].resize((THUMB_W, THUMB_H))
        except Exception:
            self._raw_thumb = Image.new("RGB", (THUMB_W, THUMB_H), "gray")

    # UI スレッドで呼び出す（PhotoImage を確定）
    def finalize_thumbnail(self) -> None:
        if self._raw_thumb is not None:
            self.thumbnail = ImageTk.PhotoImage(self._raw_thumb)

    @property
    def label(self) -> str:
        pages_str = str(self.pages) if self.pages >= 0 else "?"
        return f"{self.name}（{pages_str}ページ）"


# ── ドラッグ状態を独立したクラスで管理 ───────────────────
class DragState:
    def __init__(self) -> None:
        self.index: Optional[int] = None
        self.ghost: Optional[tk.Frame] = None
        self.offset_x: int = 0
        self.offset_y: int = 0

    @property
    def active(self) -> bool:
        return self.index is not None

    def reset(self) -> None:
        if self.ghost:
            self.ghost.destroy()
            self.ghost = None
        self.index = None


# ── メインアプリ ──────────────────────────────────────────
class App:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("PDF結合ツール")
        self.root.minsize(400, 300)
        self.root.geometry(WIN_INITIAL)

        self.items: list[PDFItem] = []
        self.drag = DragState()
        self._loading_label: Optional[tk.Label] = None

        self._build_ui()

    # ── UI構築 ────────────────────────────────────────────
    def _build_ui(self) -> None:
        # スクロール可能なリストエリア
        container = tk.Frame(self.root)
        container.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(container)
        scrollbar = tk.Scrollbar(container, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.list_frame = tk.Frame(self.canvas)
        self.canvas.create_window((0, 0), window=self.list_frame, anchor="nw")
        self.list_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )

        # ボタンエリア
        btn_frame = tk.Frame(self.root)
        btn_frame.pack(pady=5)

        buttons = [
            ("追加", self._on_add),
            ("先頭を削除", self._on_remove_top),
            ("末尾を削除", self._on_remove_bottom),
            ("結合", self._on_merge),
        ]
        for label, cmd in buttons:
            tk.Button(btn_frame, text=label, command=cmd).pack(side="left", padx=5)

    # ── ファイル追加 ──────────────────────────────────────
    def _on_add(self) -> None:
        paths = filedialog.askopenfilenames(filetypes=[("PDF", "*.pdf")])
        if not paths:
            return
        self._show_loading(True)
        threading.Thread(target=self._load_files_worker, args=(list(paths),), daemon=True).start()

    def _load_files_worker(self, paths: list[str]) -> None:
        for path in paths:
            item = PDFItem(path)
            item.load_in_background()
            # UI更新はメインスレッドへ委譲
            self.root.after(0, self._on_item_ready, item)
        self.root.after(0, self._show_loading, False)

    def _on_item_ready(self, item: PDFItem) -> None:
        item.finalize_thumbnail()
        self.items.append(item)
        self._refresh()

    # ── 削除 ─────────────────────────────────────────────
    def _on_remove_top(self) -> None:
        if self.items:
            self.items.pop(0)
            self._refresh()

    def _on_remove_bottom(self) -> None:
        if self.items:
            self.items.pop()
            self._refresh()

    # ── リスト再描画 ──────────────────────────────────────
    def _refresh(self) -> None:
        for widget in self.list_frame.winfo_children():
            widget.destroy()

        for i, item in enumerate(self.items):
            self._create_row(i, item)

        self._fit_window()

    def _create_row(self, index: int, item: PDFItem) -> tk.Frame:
        row = tk.Frame(self.list_frame, bd=1, relief="solid", height=ROW_HEIGHT)
        row.pack(fill="x", padx=5, pady=5)

        if item.thumbnail:
            tk.Label(row, image=item.thumbnail).pack(side="left")

        tk.Label(row, text=item.label, anchor="w").pack(side="left", padx=10)

        # ドラッグイベント（子ウィジェットにも同じバインドを伝播させる）
        for widget in (row, *row.winfo_children()):
            widget.bind("<Button-1>",       lambda e, idx=index: self._drag_start(e, idx))
            widget.bind("<B1-Motion>",      self._drag_move)
            widget.bind("<ButtonRelease-1>", self._drag_drop)

        return row

    # ── ドラッグ＆ドロップ ────────────────────────────────
    def _drag_start(self, event: tk.Event, index: int) -> None:
        self.drag.index = index
        self.drag.offset_x = event.x_root - event.widget.winfo_rootx()
        self.drag.offset_y = event.y_root - event.widget.winfo_rooty()

        item = self.items[index]
        ghost = tk.Frame(self.root, bd=2, relief="raised", bg="white")

        if item.thumbnail:
            tk.Label(ghost, image=item.thumbnail, bg="white").pack(side="left")
        tk.Label(ghost, text=item.label, bg="white", anchor="w").pack(side="left", padx=10)

        ghost.place(
            x=event.x_root - self.root.winfo_rootx() - self.drag.offset_x,
            y=event.y_root - self.root.winfo_rooty() - self.drag.offset_y,
        )
        self.drag.ghost = ghost

    def _drag_move(self, event: tk.Event) -> None:
        if not self.drag.active or self.drag.ghost is None:
            return
        self.drag.ghost.place(
            x=event.x_root - self.root.winfo_rootx() - self.drag.offset_x,
            y=event.y_root - self.root.winfo_rooty() - self.drag.offset_y,
        )

    def _drag_drop(self, event: tk.Event) -> None:
        if not self.drag.active:
            return

        # キャンバス相対 Y 座標からドロップ先を計算
        canvas_y = self.canvas.canvasy(
            event.y_root - self.canvas.winfo_rooty()
        )
        target = int(canvas_y // ROW_HEIGHT)
        target = max(0, min(target, len(self.items) - 1))

        src = self.drag.index
        self.drag.reset()

        if target != src:
            item = self.items.pop(src)
            self.items.insert(target, item)

        self._refresh()

    # ── PDF結合 ───────────────────────────────────────────
    def _on_merge(self) -> None:
        if len(self.items) < 2:
            messagebox.showerror("エラー", "2つ以上のPDFが必要です。")
            return

        out_path = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF", "*.pdf")])
        if not out_path:
            return

        merger = PdfMerger()
        try:
            for item in self.items:
                merger.append(item.path)
            with open(out_path, "wb") as f:
                merger.write(f)
            messagebox.showinfo("完了", "PDFを結合しました。")
        except Exception as exc:
            messagebox.showerror("エラー", f"結合に失敗しました：\n{exc}")
        finally:
            merger.close()

    # ── ユーティリティ ────────────────────────────────────
    def _show_loading(self, visible: bool) -> None:
        if visible:
            if self._loading_label is None:
                self._loading_label = tk.Label(self.root, text="読み込み中...", fg="blue")
                self._loading_label.pack()
        else:
            if self._loading_label is not None:
                self._loading_label.destroy()
                self._loading_label = None

    def _fit_window(self) -> None:
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        w = min(self.root.winfo_reqwidth(), int(sw * WIN_MAX_RATIO))
        h = min(self.root.winfo_reqheight(), int(sh * WIN_MAX_RATIO))
        self.root.geometry(f"{w}x{h}")


# ── エントリポイント ──────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()