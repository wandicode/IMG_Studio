# IMG_Studio

Aplikasi desktop berbasis Python (CustomTkinter) untuk pemrosesan citra TTD dan konversi dokumen.

- Tema UI: burnt orange (`app/ui/theme_orange.py`).
- Layanan dokumen: dimodularisasi di `app/services/doc_ops_parts/` dengan `app/services/doc_ops.py` sebagai facade.

## Instalasi & Menjalankan

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe main.py
```

## Build `.exe` (PyInstaller `--onedir`)

Build awal:

```powershell
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onedir --windowed --name IMG_Studio --collect-all customtkinter --collect-all pypdfium2 --hidden-import openpyxl --hidden-import reportlab --hidden-import docx main.py
```

Build ulang (tutup `IMG_Studio.exe` dulu):

```powershell
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean IMG_Studio.spec
```

## Distribusi, Shortcut & Ikon

- Hasil build di `dist\IMG_Studio\IMG_Studio.exe` beserta folder `_internal`.
- Shortcut desktop di `C:\Users\wan\OneDrive\Desktop\IMG_Studio.lnk`.
- Ubah ikon di Properties `.lnk` hanya untuk shortcut; ikon permanen `.exe` pakai `--icon` / `icon=` di `IMG_Studio.spec` lalu build ulang.
