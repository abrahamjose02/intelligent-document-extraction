import pymupdf
from src.ocr_extractor import extract_ocr_text
from src.schemas import PageExtractionResult

def extract_document(
        file_path:str,
        min_characters:int=50
)-> list[PageExtractionResult]:
    
    result:list[PageExtractionResult] = []

    with pymupdf.open(file_path) as doc:

        for page_number,page in enumerate(doc,start=1):

            try:
                text = page.get_text()
                extraction_method = "native"

                if len(text.strip()) < min_characters:
                    text = extract_ocr_text(page)
                    extraction_method = "ocr"
                character_count = len(text.strip())

                page_result = PageExtractionResult(
                    page_number=page_number,
                    text=text,
                    character_count=character_count,
                    status="success",
                    extraction_method=extraction_method
                )
                result.append(page_result)

            except Exception as error:
                failed_page_result = PageExtractionResult(
                    page_number=page_number,
                    status="failed",
                    error=f"{type(error).__name__}: {str(error)}"
                )
                result.append(failed_page_result)

    return result