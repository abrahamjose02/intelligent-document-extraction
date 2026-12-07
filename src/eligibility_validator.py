from src.schemas import DocumentExtractionResult,DocumentEligibilityResult


def validate_eligibility(
        document:DocumentExtractionResult
) -> DocumentEligibilityResult:
    reasons:list[str] = []
    if document.status != "success":
        reasons.append("Document Extraction Status is not successful")
    if document.total_pages == 0:
        reasons.append("Document's Total pages is 0")
    for page in document.pages:
        if not page.text.strip():
            reasons.append(f"Page {page.page_number} contains whitespace or empty text")


    return DocumentEligibilityResult(
        eligible= not reasons,
        reasons=reasons
    )