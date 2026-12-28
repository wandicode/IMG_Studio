# IMG_Studio

Aplikasi desktop Windows berbasis Python dan CustomTkinter untuk pemrosesan tanda tangan/gambar, konversi dokumen, kompresi file, dan editing PDF.

Codebase saat ini memakai gaya UI **Warm Studio Slate** dengan aksen burnt orange serta notifikasi internal CustomTkinter.

Snapshot dokumentasi ini diselaraskan dengan branch `main` pada commit `a907983`.

## Fitur utama

- **TTD & Gambar**: hapus latar, rapikan tepi, rotasi, resize, preview checkerboard, dan simpan PNG/JPG/WEBP.
- **Dokumen**:
  - Gambar → PDF
  - DOCX → PDF melalui LibreOffice, Word COM, WPS Office COM, lalu fallback Python.
  - Excel/CSV → PDF melalui LibreOffice lalu fallback Python.
  - PDF → DOCX melalui `pdf2docx`, lalu ekstraksi teks/gambar berbasis PyMuPDF.
  - PDF → Gambar.
- **Kompres**:
  - Mendukung JPG/WEBP, PNG, PDF, DOCX, dan TXT.
  - PDF teks/vektor mencoba kompresi struktural dan stream/gambar internal sebelum fallback raster.
  - Guard ukuran mempertahankan file asli bila kandidat kompresi tidak lebih kecil dan mencegah duplikasi yang tidak berguna.
- **Edit PDF**:
  - Preview dan thumbnail seluruh halaman.
  - Penempatan PNG TTD dengan drag, resize proporsional, rotasi, opacity, dan undo/redo.
  - Ekspor PDF baru melalui PyMuPDF.

Pesan pengguna disanitasi agar ringkas dan ramah. Detail engine, percobaan fallback, warning pustaka, stack/error mentah, dan riwayat worker tetap dicatat melalui logging, bukan ditampilkan sebagai teks teknis utama.

## Struktur utama

```text
IMG_Studio/
├── main.py
├── IMG_Studio.spec
├── app/
│   ├── compress/
│   │   ├── ops.py
│   │   ├── tab.py
│   │   ├── ops_parts/
│   │   └── tab_parts/
│   ├── edit_pdf/
│   │   ├── __init__.py
│   │   ├── models.py
│   │   ├── renderer.py
│   │   ├── exporter.py
│   │   ├── controller.py
│   │   ├── canvas_widget.py
│   │   ├── thumbnail_bar.py
│   │   ├── view.py
│   │   └── view_parts/
│   ├── services/
│   │   ├── doc_ops.py
│   │   ├── image_ops.py
│   │   └── doc_ops_parts/
│   └── ui/
│       ├── main_windows.py
│       ├── theme_orange.py
│       ├── notifications.py
│       ├── doc_tab.py
│       ├── image_tab.py
│       └── doc_tab_parts/
└── requirements.txt
```

## Instalasi & Menjalankan di Windows

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m py_compile main.py
.\.venv\Scripts\python.exe -m compileall -q main.py app
.\.venv\Scripts\python.exe main.py
```

### Dependensi eksternal opsional

- **LibreOffice**: dapat dipasang dan dideteksi dari `PATH`, Program Files, LocalAppData, atau registry Windows.
- **Microsoft Word**: dibutuhkan untuk jalur Word COM dan memakai `pywin32`/`docx2pdf`.
- **WPS Office**: dideteksi sebagai jalur COM opsional sebelum fallback Python.
- Konversi fallback Python tetap tersedia meskipun Office tidak terpasang.

## Build `.exe` (PyInstaller `--onedir`)

Build awal:

```powershell
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onedir --windowed --name IMG_Studio --collect-all customtkinter --collect-all pypdfium2 --collect-all pymupdf --collect-all pdf2docx --collect-all docx2pdf --hidden-import openpyxl --hidden-import reportlab --hidden-import docx --hidden-import win32com --hidden-import pythoncom main.py
```

Build ulang (tutup `IMG_Studio.exe` dulu):

```powershell
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean IMG_Studio.spec
```

## Distribusi, Shortcut & Ikon

- Hasil build di `dist\IMG_Studio\IMG_Studio.exe` beserta folder `_internal`.
- Shortcut desktop dapat mengarah ke executable dan memakai `snake.ico`.
- Ikon permanen `.exe` dikonfigurasi melalui `IMG_Studio.spec` atau opsi build awal.
