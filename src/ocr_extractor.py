import pymupdf

def extract_ocr_text(page:pymupdf.Page)->str:
    ocr_textpage = page.get_textpage_ocr(
        language="eng",
        dpi=300,
        full=True,
        tessdata="/opt/homebrew/share/tessdata"
    )

    return page.get_text(textpage=ocr_textpage)