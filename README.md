# OCR to Excel (Streamlit + Tesseract)

Simple Streamlit app to extract text from images using Tesseract and export to Excel.

## Quick start

1. Install Tesseract OCR:
   - **Windows:** Download the installer from UB Mannheim builds or tesseract-ocr.github.io and install. Note the install path.
   - **macOS:** `brew install tesseract`
   - **Linux (Debian/Ubuntu):** `sudo apt-get install tesseract-ocr`
2. Create and activate a virtual environment (recommended).
3. Install Python deps:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the app:
   ```bash
   streamlit run app.py
   ```
5. In the app, paste the full path to `tesseract.exe` on Windows if it's not in PATH (e.g., `C:\Program Files\Tesseract-OCR\tesseract.exe`).

## Features
- Upload multiple JPG/PNG/TIFF images
- One-click OCR with basic pre-processing
- Preview extracted text in the browser
- Download an Excel file with:
  - `Lines` sheet: line-by-line text per file
  - `FullText` sheet: entire text per image
  - `Meta` sheet: run info (timestamp, language)

## Notes
- Add more languages by installing Tesseract language packs and entering codes like `eng+hin` in the app.
- For PDFs, first convert pages to images (e.g., with `pdfimages` or `pdf2image` with Poppler).