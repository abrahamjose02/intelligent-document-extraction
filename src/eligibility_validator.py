from src.schemas import (
    DocumentExtractionResult,
    DocumentEligibilityResult
)


def validate_eligibility(
    document: DocumentExtractionResult
) -> DocumentEligibilityResult:

    reasons: list[str] = []

    if document.status != "success":
        reasons.append(
            "Document Extraction Status is not successful"
        )

    if document.total_pages == 0:
        reasons.append(
            "Document's Total pages is 0"
        )

    for page in document.pages:

        if not page.text.strip():
            reasons.append(
                f"Page {page.page_number} contains whitespace or empty text"
            )

        assessment = page.quality_assessment

        if assessment is not None and not assessment.acceptable:

            for reason in assessment.reasons:

                reasons.append(
                    f"Page {page.page_number}: {reason}"
                )

    return DocumentEligibilityResult(
        eligible=not reasons,
        reasons=reasons
    )
