import io
import datetime as dt
from typing import List, Tuple

import streamlit as st
from PIL import Image, ImageFilter, ImageOps
import pytesseract
import pandas as pd

st.set_page_config(page_title="OCR to Excel (Tesseract + Streamlit)", page_icon="📝", layout="centered")

st.title("📝 OCR to Excel (Tesseract + Streamlit)")
st.caption("Upload image(s) → click **Extract text** → download Excel. Works with JPG/PNG/TIFF.")

with st.expander("⚙️ Optional: Tesseract path (Windows) & language"):
    tesseract_path = st.text_input(
        "If Tesseract isn't on PATH, paste the full path to `tesseract.exe` (e.g., `C:\\Program Files\\Tesseract-OCR\\tesseract.exe`).",
        value="",
        help="Leave blank if Tesseract is already in your system PATH."
    )
    lang = st.text_input("OCR language code(s)", value="eng", help="Examples: `eng`, `eng+hin`.")

if tesseract_path.strip():
    pytesseract.pytesseract.tesseract_cmd = tesseract_path.strip()

uploaded_files = st.file_uploader(
    "Upload one or more images (JPG, PNG, TIFF).",
    type=["jpg", "jpeg", "png", "tif", "tiff"],
    accept_multiple_files=True
)

def prepare_image(img: Image.Image) -> Image.Image:
    # Simple, fast pre-processing that generally helps OCR
    img = img.convert("L")  # grayscale
    img = ImageOps.autocontrast(img)
    img = img.filter(ImageFilter.MedianFilter(size=3))
    return img

def ocr_image(pil_img: Image.Image, lang: str) -> str:
    return pytesseract.image_to_string(pil_img, lang=lang or "eng")

def build_dataframe(results: List[Tuple[str, str]]) -> pd.DataFrame:
    # results: List of (filename, text)
    rows = []
    for fname, fulltext in results:
        if not fulltext.strip():
            rows.append({"file_name": fname, "line_no": None, "text": ""})
            continue
        for i, line in enumerate(fulltext.splitlines(), start=1):
            rows.append({"file_name": fname, "line_no": i, "text": line})
    df = pd.DataFrame(rows, columns=["file_name", "line_no", "text"])
    return df

extract_clicked = st.button("🔎 Extract text")

if extract_clicked:
    if not uploaded_files:
        st.warning("Please upload at least one image.")
        st.stop()

    results = []
    with st.spinner("Running OCR..."):
        for uf in uploaded_files:
            try:
                img = Image.open(uf)
                prepped = prepare_image(img)
                text = ocr_image(prepped, lang)
                results.append((uf.name, text))
            except Exception as e:
                results.append((uf.name, f"[Error reading file: {e}]"))

    # Show text previews
    st.subheader("📄 Extracted Text Preview")
    for fname, text in results:
        st.markdown(f"**{fname}**")
        st.text_area("Text", value=text, key=f"ta_{fname}", height=200)

    # Build Excel in-memory
    df = build_dataframe(results)
    now_str = dt.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    xls_name = f"ocr_output_{now_str}.xlsx"

    towrite = io.BytesIO()
    with pd.ExcelWriter(towrite, engine="openpyxl") as writer:
        # Sheet 1: line-by-line
        df.to_excel(writer, index=False, sheet_name="Lines")
        # Sheet 2: full text per file
        pd.DataFrame(
            [dict(file_name=f, text=t) for f, t in results]
        ).to_excel(writer, index=False, sheet_name="FullText")
        # Metadata
        meta = pd.DataFrame([
            {"generated_at": now_str, "num_files": len(results), "language": lang}
        ])
        meta.to_excel(writer, index=False, sheet_name="Meta")
    towrite.seek(0)

    st.download_button(
        label="⬇️ Download Excel",
        data=towrite,
        file_name=xls_name,
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

st.markdown("---")
st.markdown(
    "Tip: For best results, upload sharp, well-lit scans. On Windows, install **Tesseract OCR** and copy its path above if needed."
)