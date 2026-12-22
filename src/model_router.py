
import math

from src.schemas import (
    DocumentExtractionResult,
    DocumentLayoutAssessment,
    ModelRoutingPolicy,
    ModelRoutingDecision
)


def estimate_input_tokens(
    document: DocumentExtractionResult
) -> int:

    text = "\n\n".join(
        page.text for page in document.pages
    )

    return math.ceil(len(text) / 4)


def route_document(
    document: DocumentExtractionResult,
    layout: DocumentLayoutAssessment,
    policy: ModelRoutingPolicy | None = None
) -> ModelRoutingDecision:

    policy = (
        policy if policy is not None
        else ModelRoutingPolicy()
    )

    estimated_tokens = estimate_input_tokens(document)
    

    if document.error is not None :

        fatal_errors = (
            "FileNotFoundError",
            "FileDataError"
        )

        if any(
            error in document.error
            for error in fatal_errors
        ):
            return ModelRoutingDecision(
                selected_route="reject",
                reasons=[document.error],
                estimated_input_tokens=estimated_tokens
            )

        return ModelRoutingDecision(
            selected_route="uncertain",
            reasons=[document.error],
            estimated_input_tokens=estimated_tokens
        )


    if document.total_pages == 0 :
        return ModelRoutingDecision(
            selected_route="reject",
            reasons=["Document contains zero pages"],
            estimated_input_tokens=estimated_tokens
        )

    multimodal_reasons: list[str] = []
    uncertainty_reasons: list[str] = []

    if document.status != "success" :
        multimodal_reasons.append(
            "Document extraction was not fully successful"
        )

    if document.failed_pages > 0 : 
        multimodal_reasons.append(
            f"{document.failed_pages} pages failed extraction"
        )

    if document.successful_pages != document.total_pages:
        multimodal_reasons.append(
            "Not all document pages were successfully extracted"
        )

    for page in document.pages:

        if page.status == "failed":
            multimodal_reasons.append(
                f"Page {page.page_number} failed extraction"
            )
            continue

        if not page.text.strip():
            multimodal_reasons.append(
                f"Page {page.page_number} contains empty text"
            )
            continue

        assessment = page.quality_assessment

        if assessment is None:
            uncertainty_reasons.append(
                f"Page {page.page_number} has no quality assessment"
            )
            continue

        if not assessment.acceptable:
            multimodal_reasons.append(
                f"Page {page.page_number} has unacceptable text quality"
            )

            for reason in assessment.reasons:
                multimodal_reasons.append(
                    f"Page {page.page_number}: {reason}"
                )

    #Structural quality assessment
    structure_status = layout.table_structure_status

    if structure_status == "degraded":
        multimodal_reasons.append(
            "Document contains degraded table structure"
        )
        multimodal_reasons.extend(layout.reasons)

    elif structure_status == "uncertain":
        uncertainty_reasons.append(
            "Document structure could not be reliably assessed"
        )
        uncertainty_reasons.extend(layout.reasons)

    elif structure_status == "preserved":
        uncertainty_reasons.append(
            "Structured table payload is not yet integrated"
        )


    #Assessment completeness

    expected_pages = list(
        range(1,document.total_pages+1)
    )

    extracted_pages = sorted(
        page.page_number for page in document.pages
    )

    layout_pages = sorted(
        page.page_number for page in layout.pages
    )

    if extracted_pages != expected_pages:
        uncertainty_reasons.append(
            "Extraction assessment does not cover all expected pages"
        )

    if layout_pages != expected_pages:
        uncertainty_reasons.append(
            "Layout assessment does not cover all expected pages"
        )


    #Multimodal selection and policy enforcement


    if multimodal_reasons:

        if policy.allow_multimodal:
            return ModelRoutingDecision(
                selected_route="multimodal",
                reasons=multimodal_reasons + uncertainty_reasons,
                estimated_input_tokens=estimated_tokens
            )

        return ModelRoutingDecision(
            selected_route="uncertain",
            reasons=multimodal_reasons + uncertainty_reasons + [
                "Multimodal processing is disabled by policy"
            ],
            estimated_input_tokens=estimated_tokens
        )

    if estimated_tokens > policy.max_text_input_tokens:
        uncertainty_reasons.append(
            f"Estimated input tokens ({estimated_tokens}) "
            f"exceed the configured text token budget "
            f"({policy.max_text_input_tokens})"
        )

    if uncertainty_reasons:
        return ModelRoutingDecision(
            selected_route="uncertain",
            reasons=uncertainty_reasons,
            estimated_input_tokens=estimated_tokens
        )


    return ModelRoutingDecision(
        selected_route="text",
        reasons=[
            "Document extraction was successful",
            "All pages passed text quality assessment",
            "No structural issues were identified",
            "Estimated input tokens are within the configured budget"
        ],
        estimated_input_tokens=estimated_tokens
    )