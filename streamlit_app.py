import io
import time
from datetime import datetime
from typing import List, Tuple

import pandas as pd
from PIL import Image, ImageOps
import pytesseract
import streamlit as st

# ---------- Page & UI ----------
st.set_page_config(page_title="OCR to Excel", page_icon="📝", layout="centered")

st.title("📝 OCR on Images → Excel (Tesseract + Streamlit)")
st.caption("Upload images, click **Extract Text**, and download an Excel file with the results.")

with st.expander("ℹ️ Quick tips", expanded=False):
    st.markdown(
        """
- **Tesseract required** (install it separately). On **Windows**, set the executable path below (e.g., `C:\\Program Files\\Tesseract-OCR\\tesseract.exe`).
- This app creates **one Excel file** containing:
  - A sheet with the **plain text** for each image.
  - A sheet with **word-level boxes** (`image_to_data`) for each image (good for structured parsing).
- For cleaner output, try enabling **Grayscale** and **Binary Threshold** in *Preprocessing*.
        """
    )

# ---------- Tesseract path (optional, useful on Windows) ----------
tess_path = st.text_input(
    "Tesseract executable path (optional, needed on Windows if not in PATH):",
    value="",
    placeholder=r"C:\Program Files\Tesseract-OCR\tesseract.exe",
)
if tess_path.strip():
    pytesseract.pytesseract.tesseract_cmd = tess_path.strip()

# ---------- Language selection ----------
lang = st.selectbox(
    "OCR language (installed in your Tesseract):",
    options=["eng", "eng+hin", "eng+ben", "eng+tam", "eng+tel"],
    index=0,
    help="Make sure the languages are installed for your Tesseract.",
)

# ---------- File uploader ----------
images = st.file_uploader(
    "Upload image files",
    type=["png", "jpg", "jpeg", "tif", "tiff", "bmp", "webp"],
    accept_multiple_files=True,
    help="You can upload one or multiple images.",
)

# ---------- Preprocessing options ----------
st.subheader("Preprocessing (optional)")
use_grayscale = st.checkbox("Convert to grayscale", value=True)
use_threshold = st.checkbox("Apply binary threshold (useful for scans)", value=False)
thresh_value = st.slider(
    "Threshold value", min_value=50, max_value=220, value=160, step=5, disabled=not use_threshold
)

# ---------- Helper functions ----------
def load_image(file) -> Image.Image:
    img = Image.open(file)
    # Convert paletted or mode "1" images to RGB first to keep it consistent
    if img.mode not in ("RGB", "RGBA", "L"):
        img = img.convert("RGB")
    return img

def preprocess(img: Image.Image) -> Image.Image:
    out = img
    if use_grayscale:
        out = ImageOps.grayscale(out)
    if use_threshold:
        # Simple global threshold on 8-bit image
        if out.mode != "L":
            out = ImageOps.grayscale(out)
        out = out.point(lambda p: 255 if p > thresh_value else 0)
    return out

def ocr_image(img: Image.Image, lang: str) -> Tuple[str, pd.DataFrame]:
    """
    Returns:
      - plain text
      - word-level dataframe from image_to_data
    """
    # Plain text
    text = pytesseract.image_to_string(img, lang=lang)

    # Word-level data with bounding boxes
    data = pytesseract.image_to_data(img, lang=lang, output_type=pytesseract.Output.DATAFRAME)
    # Clean up: drop rows with NaN in 'text' (Tesseract adds blank rows)
    if isinstance(data, pd.DataFrame) and "text" in data.columns:
        data["text"] = data["text"].fillna("").astype(str)
        data = data[data["text"].str.strip() != ""].reset_index(drop=True)

    return text, data

def make_excel_bytes(pages: List[Tuple[str, pd.DataFrame, str]]) -> bytes:
    """
    Build an Excel workbook in memory.
    pages: list of tuples [(plain_text, df_data, label), ...]
    Each image creates up to two sheets:
      - f"{label}_TEXT"
      - f"{label}_DATA"
    """
    bio = io.BytesIO()
    with pd.ExcelWriter(bio, engine="openpyxl") as writer:
        for plain, df, label in pages:
            # TEXT sheet
            text_lines = [line for line in plain.splitlines()]
            text_df = pd.DataFrame({"line_no": range(1, len(text_lines) + 1), "text": text_lines})
            safe_label_text = (label[:20] if len(label) > 20 else label).replace(" ", "_")
            text_sheet = f"{safe_label_text}_TEXT"
            data_sheet = f"{safe_label_text}_DATA"
            # Ensure Excel sheet name length <= 31
            text_sheet = text_sheet[:31] if len(text_sheet) > 31 else text_sheet
            data_sheet = data_sheet[:31] if len(data_sheet) > 31 else data_sheet

            text_df.to_excel(writer, index=False, sheet_name=text_sheet)

            # DATA sheet (word-level boxes)
            if isinstance(df, pd.DataFrame) and not df.empty:
                # Reorder useful columns to the front if present
                preferred_cols = [
                    "level", "page_num", "block_num", "par_num", "line_num", "word_num",
                    "left", "top", "width", "height", "conf", "text"
                ]
                cols = [c for c in preferred_cols if c in df.columns] + [c for c in df.columns if c not in preferred_cols]
                df[cols].to_excel(writer, index=False, sheet_name=data_sheet)
            else:
                pd.DataFrame({"info": ["No word-level data"]}).to_excel(writer, index=False, sheet_name=data_sheet)

    bio.seek(0)
    return bio.getvalue()

# ---------- Extract button ----------
extract = st.button("🔍 Extract Text", type="primary", use_container_width=True)

# ---------- Main action ----------
if extract:
    if not images:
        st.warning("Please upload at least one image.")
    else:
        pages = []
        progress = st.progress(0)
        status = st.empty()

        for idx, file in enumerate(images, start=1):
            status.info(f"Processing {file.name} ({idx}/{len(images)}) ...")
            try:
                img = load_image(file)
                img_pre = preprocess(img)

                # Show preview
                with st.expander(f"Preview: {file.name}", expanded=False):
                    st.image(img_pre, caption="Preprocessed image", use_container_width=True)

                text, df = ocr_image(img_pre, lang=lang)

                # Keep both plain text and data for Excel
                label = f"img{idx}"
                pages.append((text, df, label))
            except Exception as e:
                st.error(f"Failed on {file.name}: {e}")

            progress.progress(int(100 * idx / len(images)))

        status.success("OCR complete.")
        time.sleep(0.2)

        if pages:
            excel_bytes = make_excel_bytes(pages)
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            fname = f"ocr_output_{ts}.xlsx"

            st.download_button(
                label="⬇️ Download Excel",
                data=excel_bytes,
                file_name=fname,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )

            st.success("Excel is ready. Click **Download Excel** above.")

# ---------- Footer ----------
st.markdown("---")
st.caption("Built with ❤️ using Streamlit + Tesseract. For PDFs, consider converting pages to images first.")
