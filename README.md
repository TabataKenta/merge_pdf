# 📄 PDF結合ツール

複数のPDFファイルをドラッグ＆ドロップで並び替えて、1つのPDFに結合できるデスクトップアプリです。

![Python](https://img.shields.io/badge/Python-3.8+-blue?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)

---

## ✨ 機能

- 📂 複数のPDFファイルを一括で追加
- 🖼️ 各PDFの1ページ目をサムネイル表示
- 🖱️ ドラッグ＆ドロップで順番を自由に並び替え
- 🔢 各ファイルのページ数を表示
- 🔗 選択した順番でPDFを1つに結合
- ⚡ バックグラウンド読み込みでUIがフリーズしない

---

## 🖥️ 動作環境

| 項目 | 要件 |
|------|------|
| Python | 3.8 以上 |
| OS | Windows / macOS / Linux |
| その他 | Poppler（pdf2image の動作に必要） |

---

## 🚀 セットアップ

### 1. リポジトリをクローン

```bash
git clone https://github.com/あなたのユーザー名/pdf-merger.git
cd pdf-merger
```

### 2. Popplerをインストール

`pdf2image` がPDFをサムネイル画像に変換するために **Poppler** が必要です。

<details>
<summary>🪟 Windows</summary>

1. [Poppler for Windows](https://github.com/oschwartz10612/poppler-windows/releases) から最新版をダウンロード
2. 解凍して任意の場所に置く（例：`C:\poppler`）
3. `C:\poppler\Library\bin` を環境変数 `PATH` に追加

</details>

<details>
<summary>🍎 macOS</summary>

```bash
brew install poppler
```

</details>

<details>
<summary>🐧 Linux (Ubuntu / Debian)</summary>

```bash
sudo apt install poppler-utils
```

</details>

### 3. Pythonライブラリをインストール

```bash
pip install -r requirements.txt
```

---

## ▶️ 使い方

```bash
python pdf_merger.py
```

### 操作手順

1. **「追加」ボタン** をクリックして、結合したいPDFファイルを選択する
2. 一覧に表示されたファイルを **ドラッグ＆ドロップ** で結合順に並び替える
3. 順番が決まったら **「結合」ボタン** をクリック
4. 保存先とファイル名を指定すると、結合済みPDFが出力される

> **ヒント**：「先頭を削除」「末尾を削除」ボタンでリストの先頭・末尾のファイルをすばやく除外できます。

---

## 📦 依存ライブラリ

| ライブラリ | 用途 |
|------------|------|
| `PyPDF2` | PDFの読み込み・結合 |
| `pdf2image` | PDFをサムネイル画像に変換 |
| `Pillow` | 画像処理 |
| `tkinter` | GUIフレームワーク（Python標準ライブラリ） |

---

## 📁 ファイル構成

```
pdf-merger/
├── pdf_merger.py     # メインスクリプト
├── requirements.txt  # 依存ライブラリ一覧
└── README.md         # このファイル
```

---

## 🛠️ トラブルシューティング

**サムネイルが表示されない / エラーが出る**
→ Popplerが正しくインストールされているか確認してください。

**`tkinter` が見つからないと言われる**
→ Linuxの場合は以下を実行してください：
```bash
sudo apt install python3-tk
```

**macOSでGUIが起動しない**
→ python.org から配布されているインストーラ版のPythonを使うと解決することがあります（Homebrewのpythonでは tkinter が動作しない場合があります）。

---

## 📄 ライセンス

[MIT License](LICENSE)