import pymupdf
from src.ocr_extractor import extract_ocr_text
from src.schemas import PageExtractionResult,DocumentExtractionResult,DocumentExtractionStatus,TextQualityPolicy
from src.quality_assessor import assess_text_quality

def extract_document(
        file_path:str,
        min_characters:int=50,
        *,
        quality_policy:TextQualityPolicy | None = None
)-> DocumentExtractionResult:
    
    result:list[PageExtractionResult] = []
    total_pages:int = 0
    document_error:str | None = None
    policy = (
         quality_policy 
         if quality_policy is not None
         else TextQualityPolicy(min_character_count=min_characters)
    )
    try:
        with pymupdf.open(file_path) as doc:

            total_pages = len(doc)

            for page_index in range(total_pages):

                page_number = page_index + 1

                try:
                    page = doc.load_page(page_index)
                    text = page.get_text()
                    extraction_method = "native"

                    quality_assessment = assess_text_quality(
                         text,
                         policy
                    )

                    if not quality_assessment.acceptable:
                        text = extract_ocr_text(page)
                        extraction_method = "ocr"
                        quality_assessment = assess_text_quality(
                             text,
                             policy
                        )

                    page_result = PageExtractionResult(
                        page_number=page_number,
                        text=text,
                        character_count=len(text.strip()),
                        status="success",
                        extraction_method=extraction_method,
                        quality_assessment=quality_assessment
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