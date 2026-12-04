import pymupdf
from src.ocr_extractor import extract_ocr_text

def extract_document(
        file_path:str,
        min_characters:int=50
)-> list[dict]:
    result = []
    with pymupdf.open(file_path) as doc:
        for page_number,page in enumerate(doc,start=1):
            text = page.get_text()
            extraction_method = "native"
            if len(text.strip()) < min_characters:
                text = extract_ocr_text(page)
                extraction_method = "ocr"
            character_count = len(text.strip())
            result.append({
                            "page_number":page_number,
                            "text":text,
                            "character_count":character_count,
                            "extraction_method":extraction_method
                            })
    return result