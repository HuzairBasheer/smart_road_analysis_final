"""
Auto-configures pytesseract's tesseract binary path so the app works out-of-the-box
on Windows without the user having to manually edit their system PATH.

Background: pytesseract calls the `tesseract` command-line binary. On Linux it's
found via apt (`sudo apt-get install tesseract-ocr`) and lands on PATH automatically.
On Windows, the installer (https://github.com/UB-Mannheim/tesseract/wiki) does NOT
add it to PATH by default, which is what caused the TesseractNotFoundError.

This module checks common install locations on each OS and configures pytesseract
directly, so as long as Tesseract is installed (anywhere standard), the app just works.
"""
import shutil
import platform
import os
import pytesseract

_CONFIGURED = False


def ensure_tesseract_configured():
    global _CONFIGURED
    if _CONFIGURED:
        return
    _CONFIGURED = True

    # If it's already resolvable on PATH, nothing to do.
    if shutil.which("tesseract") is not None:
        return

    system = platform.system()
    candidates = []

    if system == "Windows":
        candidates = [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe"),
            os.path.expandvars(r"%USERPROFILE%\AppData\Local\Tesseract-OCR\tesseract.exe"),
        ]
    elif system == "Darwin":  # macOS (Homebrew)
        candidates = ["/opt/homebrew/bin/tesseract", "/usr/local/bin/tesseract"]
    else:  # Linux
        candidates = ["/usr/bin/tesseract", "/usr/local/bin/tesseract"]

    for path in candidates:
        if path and os.path.exists(path):
            pytesseract.pytesseract.tesseract_cmd = path
            return

    # Nothing found - leave it, pytesseract will raise its normal error with a
    # message pointing at the README's Tesseract install link.
