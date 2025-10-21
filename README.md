# Umapyoi Event Scanner

A Python GUI app that detects an event image layout (template) and OCRs variable texts, then allows querying character/support card data from `umapyoi.net`.

## Features
- OpenCV template matching to detect an event card matching a reference template
- OCR via Tesseract (via `pytesseract`) to extract title, choices, effect
- Tkinter GUI with a "Scan Event" button
- Simple API client for Umapyoi characters and support cards
- Packaged via PyInstaller or installed via a Linux installer script

## Requirements
- OS: Linux
- System packages:
  - Tesseract OCR
  - OpenGL library (libGL) for OpenCV
- Python 3.10+

## Quick Start (Dev)
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m app
```

By default the GUI will look for a template at `assets/template.png`. You can select a template and an input image using the Browse buttons. The app will save a debug overlay image next to the scanned image in a `_debug/` folder.

## Building a single-file executable
```bash
./scripts/build.pyinstaller.sh
# Output: dist/umapyoi-event-scanner
```

## Install script (user-level)
```bash
./installer/install.sh
umapyoi-event-scanner
```

## Umapyoi API usage
See `app/umapyoi_client.py`. Example usage inside a Python shell:
```python
from app.umapyoi_client import UmapyoiClient
client = UmapyoiClient()
chars = client.list_characters()
print(chars[0])
```

## Notes
- You must provide a suitable template image under `assets/template.png` that matches the layout you want to detect ("image 1"). Adjust `DEFAULT_REGIONS` in `app/scanner.py` to match your template.
- For Japanese OCR, install language data (e.g., `tesseract-ocr-jpn`). The code uses `lang="eng+jpn"` by default.
