import pymupdf
from src.ocr_extractor import extract_ocr_text
from src.schemas import PageExtractionResult,DocumentExtractionResult,DocumentExtractionStatus

def extract_document(
        file_path:str,
        min_characters:int=50
)-> DocumentExtractionResult:
    
    result:list[PageExtractionResult] = []
    total_pages:int = 0
    document_error:str | None = None
    try:
        with pymupdf.open(file_path) as doc:

            total_pages = len(doc)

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

        

    except Exception as error:
        document_error = f"{type(error).__name__} : {str(error)}"

    successful_pages = sum(1 for page_result in result if page_result.status == "success")
    failed_pages = len(result) - successful_pages
    
    document_status:DocumentExtractionStatus
    if document_error is not None or successful_pages == 0:
            document_status = "failed"
    elif successful_pages == total_pages:
            document_status = "success"
    else:
            document_status = "partial_success"

    return DocumentExtractionResult(
        file_path=file_path,
        status=document_status,
        total_pages=total_pages,
        pages=result,
        successful_pages=successful_pages,
        failed_pages=failed_pages,
        error=document_error
        )