
# Streamlit OCR App (Simple)

- Multiple image upload
- Fixed Otsu threshold (no orientation detection, no threshold slider)
- Optional grayscale/blur/denoise/CLAHE/morphology/sharpen
- OCR via `pytesseract`
- Download results as .txt / .xlsx

## Setup
```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
streamlit run streamlit_app.py
```
**Windows:** Install Tesseract OCR: https://github.com/UB-Mannheim/tesseract/wiki and make sure `tesseract.exe` is in PATH.
