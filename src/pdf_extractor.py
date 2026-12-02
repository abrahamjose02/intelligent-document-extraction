import pymupdf
def extract_pdf_text(file_path:str,min_character:int = 50):
    page_result = []
    with pymupdf.open(file_path) as doc:
        for page_number,page in enumerate(doc,start=1):
            text = page.get_text()
            character_count = len(text.strip())
            require_ocr = character_count < min_character
            page_result.append({
                "page_number": page_number,
                "text": text,
                "character_count": character_count,
                "requires_ocr": require_ocr
            })
    return page_result
