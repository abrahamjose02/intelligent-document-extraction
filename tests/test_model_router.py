
import pytest

from src.model_router import (
    estimate_input_tokens,
    route_document
)

from src.schemas import (
    DocumentExtractionResult,
    PageExtractionResult,
    DocumentLayoutAssessment,
    PageLayoutAssessment,
    TextQualityMetrics,
    TextQualityAssessment,
    ModelRoutingPolicy
)


# ==========================================
# FIXTURES
# ==========================================

@pytest.fixture
def quality_factory():

    def create_quality(acceptable=True):

        return TextQualityAssessment(
            acceptable=acceptable,
            metrics=TextQualityMetrics(
                character_count=100,
                alphanumeric_ratio=0.90 if acceptable else 0.30,
                replacement_character_ratio=0.0,
                printable_character_ratio=1.0
            ),
            reasons=[] if acceptable else [
                "Alphanumeric ratio is below the minimum threshold"
            ]
        )

    return create_quality


@pytest.fixture
def page_factory(quality_factory):

    def create_page(
        page_number=1,
        text="A" * 100,
        status="success",
        acceptable=True,
        missing_quality=False
    ):

        return PageExtractionResult(
            page_number=page_number,
            text=text,
            character_count=len(text.strip()),
            extraction_method=(
                "native" if status == "success" else None
            ),
            status=status,
            error=(
                "Extraction failed"
                if status == "failed"
                else None
            ),
            quality_assessment=(
                None
                if missing_quality or status == "failed"
                else quality_factory(acceptable)
            )
        )

    return create_page


@pytest.fixture
def document_factory():

    def create_document(
        pages,
        status="success",
        error=None,
        total_pages=None
    ):

        successful_pages = sum(
            page.status == "success"
            for page in pages
        )

        failed_pages = sum(
            page.status == "failed"
            for page in pages
        )

        return DocumentExtractionResult(
            file_path="sample.pdf",
            status=status,
            total_pages=(
                len(pages)
                if total_pages is None
                else total_pages
            ),
            successful_pages=successful_pages,
            failed_pages=failed_pages,
            pages=pages,
            error=error
        )

    return create_document


@pytest.fixture
def layout_factory():

    def create_layout(
        structure_status="not_applicable",
        page_numbers=(1,),
        reasons=None
    ):

        reasons = reasons or []

        table_count = (
            1
            if structure_status in ("preserved", "degraded")
            else 0
        )

        return DocumentLayoutAssessment(
            total_tables=table_count * len(page_numbers),
            table_structure_status=structure_status,
            pages=[
                PageLayoutAssessment(
                    page_number=page_number,
                    table_count=table_count,
                    table_structure_status=structure_status,
                    reasons=reasons
                )
                for page_number in page_numbers
            ],
            reasons=reasons
        )

    return create_layout


# ==========================================
# TOKEN ESTIMATION TESTS
# ==========================================

@pytest.mark.parametrize(
    "texts, expected_tokens",
    [
        pytest.param([], 0, id="empty_document"),
        pytest.param([""], 0, id="empty_text"),
        pytest.param(["ABCD"], 1, id="exact_four_characters"),
        pytest.param(["ABCDE"], 2, id="round_up"),
        pytest.param(["A" * 100], 25, id="hundred_characters"),
        pytest.param(
            ["ABCD", "EFGH"],
            3,
            id="multiple_pages_with_separator"
        )
    ]
)
def test_estimate_input_tokens(
    texts,
    expected_tokens,
    page_factory,
    document_factory
):

    pages = [
        page_factory(
            page_number=index,
            text=text
        )
        for index, text in enumerate(texts, start=1)
    ]

    document = document_factory(pages)

    assert estimate_input_tokens(document) == expected_tokens


# ==========================================
# DOCUMENT ACCESSIBILITY TESTS
# ==========================================

@pytest.mark.parametrize(
    "error, expected_route",
    [
        pytest.param(
            "FileNotFoundError: File does not exist",
            "reject",
            id="file_not_found"
        ),
        pytest.param(
            "FileDataError: Corrupted PDF",
            "reject",
            id="corrupted_pdf"
        ),
        pytest.param(
            "RuntimeError: Unexpected processing failure",
            "uncertain",
            id="unknown_error"
        )
    ]
)
def test_document_errors(
    error,
    expected_route,
    document_factory,
    layout_factory
):

    document = document_factory(
        pages=[],
        status="failed",
        error=error
    )

    layout = layout_factory(
        page_numbers=(),
        structure_status="uncertain"
    )

    decision = route_document(document, layout)

    assert decision.selected_route == expected_route
    assert error in decision.reasons
    assert decision.estimated_input_tokens == 0


def test_zero_page_document(
    document_factory,
    layout_factory
):

    document = document_factory(pages=[])

    layout = layout_factory(page_numbers=())

    decision = route_document(document, layout)

    assert decision.selected_route == "reject"
    assert "Document contains zero pages" in decision.reasons


# ==========================================
# HEALTHY DOCUMENT TEST
# ==========================================

def test_healthy_document(
    page_factory,
    document_factory,
    layout_factory
):

    document = document_factory(
        pages=[page_factory()]
    )

    layout = layout_factory()

    decision = route_document(document, layout)

    assert decision.selected_route == "text"
    assert decision.estimated_input_tokens == 25
    assert "All pages passed text quality assessment" in decision.reasons


# ==========================================
# EXTRACTION FAILURE TESTS
# ==========================================

@pytest.mark.parametrize(
    "document_status, page_statuses",
    [
        pytest.param(
            "partial_success",
            ["success", "failed"],
            id="partial_extraction"
        ),
        pytest.param(
            "failed",
            ["failed", "failed"],
            id="complete_extraction_failure"
        )
    ]
)
def test_extraction_failures(
    document_status,
    page_statuses,
    page_factory,
    document_factory,
    layout_factory
):

    pages = [
        page_factory(
            page_number=index,
            status=status,
            text="" if status == "failed" else "A" * 100
        )
        for index, status in enumerate(
            page_statuses,
            start=1
        )
    ]

    document = document_factory(
        pages=pages,
        status=document_status
    )

    layout = layout_factory(
        page_numbers=(1, 2)
    )

    decision = route_document(document, layout)

    assert decision.selected_route == "multimodal"

    assert (
        "Document extraction was not fully successful"
        in decision.reasons
    )

    for page in pages:

        if page.status == "failed":

            assert (
                f"Page {page.page_number} failed extraction"
                in decision.reasons
            )

            assert (
                f"Page {page.page_number} has no quality assessment"
                not in decision.reasons
            )


# ==========================================
# TEXT QUALITY TESTS
# ==========================================

@pytest.mark.parametrize(
    "page_options, expected_route, expected_reason",
    [
        pytest.param(
            {"acceptable": False},
            "multimodal",
            "Page 1 has unacceptable text quality",
            id="unacceptable_quality"
        ),
        pytest.param(
            {"text": ""},
            "multimodal",
            "Page 1 contains empty text",
            id="empty_text"
        ),
        pytest.param(
            {"text": "   \n\t"},
            "multimodal",
            "Page 1 contains empty text",
            id="whitespace_only"
        ),
        pytest.param(
            {"missing_quality": True},
            "uncertain",
            "Page 1 has no quality assessment",
            id="missing_quality"
        )
    ]
)
def test_text_quality_routing(
    page_options,
    expected_route,
    expected_reason,
    page_factory,
    document_factory,
    layout_factory
):

    page = page_factory(**page_options)

    document = document_factory(pages=[page])

    layout = layout_factory()

    decision = route_document(document, layout)

    assert decision.selected_route == expected_route
    assert expected_reason in decision.reasons


# ==========================================
# STRUCTURAL QUALITY TESTS
# ==========================================

@pytest.mark.parametrize(
    "structure_status, expected_route",
    [
        pytest.param(
            "not_applicable",
            "text",
            id="no_tables_detected"
        ),
        pytest.param(
            "degraded",
            "multimodal",
            id="degraded_structure"
        ),
        pytest.param(
            "uncertain",
            "uncertain",
            id="uncertain_structure"
        ),
        pytest.param(
            "preserved",
            "uncertain",
            id="structured_payload_unavailable"
        )
    ]
)
def test_structural_quality_routing(
    structure_status,
    expected_route,
    page_factory,
    document_factory,
    layout_factory
):

    document = document_factory(
        pages=[page_factory()]
    )

    layout = layout_factory(
        structure_status=structure_status
    )

    decision = route_document(document, layout)

    assert decision.selected_route == expected_route


def test_degraded_structure_reasons_are_preserved(
    page_factory,
    document_factory,
    layout_factory
):

    reason = "Page 1: Table 1: Inconsistent column counts"

    document = document_factory(
        pages=[page_factory()]
    )

    layout = layout_factory(
        structure_status="degraded",
        reasons=[reason]
    )

    decision = route_document(document, layout)

    assert decision.selected_route == "multimodal"
    assert reason in decision.reasons


# ==========================================
# MULTIMODAL POLICY TESTS
# ==========================================

@pytest.mark.parametrize(
    "acceptable, allow_multimodal, expected_route",
    [
        pytest.param(
            False, True, "multimodal",
            id="multimodal_allowed"
        ),
        pytest.param(
            False, False, "uncertain",
            id="multimodal_disabled"
        ),
        pytest.param(
            True, False, "text",
            id="healthy_text_multimodal_disabled"
        )
    ]
)
def test_multimodal_policy(
    acceptable,
    allow_multimodal,
    expected_route,
    page_factory,
    document_factory,
    layout_factory
):

    document = document_factory(
        pages=[
            page_factory(acceptable=acceptable)
        ]
    )

    layout = layout_factory()

    policy = ModelRoutingPolicy(
        allow_multimodal=allow_multimodal
    )

    decision = route_document(
        document,
        layout,
        policy
    )

    assert decision.selected_route == expected_route

    if not acceptable and not allow_multimodal:

        assert (
            "Multimodal processing is disabled by policy"
            in decision.reasons
        )


# ==========================================
# TOKEN BUDGET TESTS
# ==========================================

@pytest.mark.parametrize(
    "token_budget, expected_route",
    [
        pytest.param(26, "text", id="within_budget"),
        pytest.param(25, "text", id="exact_budget"),
        pytest.param(24, "uncertain", id="exceeds_budget")
    ]
)
def test_token_budget(
    token_budget,
    expected_route,
    page_factory,
    document_factory,
    layout_factory
):

    document = document_factory(
        pages=[page_factory(text="A" * 100)]
    )

    layout = layout_factory()

    policy = ModelRoutingPolicy(
        max_text_input_tokens=token_budget
    )

    decision = route_document(
        document,
        layout,
        policy
    )

    assert decision.selected_route == expected_route
    assert decision.estimated_input_tokens == 25

    if expected_route == "uncertain":

        assert any(
            "exceed the configured text token budget" in reason
            for reason in decision.reasons
        )


# ==========================================
# ASSESSMENT COVERAGE TESTS
# ==========================================

def test_incomplete_extraction_coverage(
    page_factory,
    document_factory,
    layout_factory
):

    # Deliberately inconsistent result to test
    # the defensive page coverage check.

    document = document_factory(
        pages=[page_factory()],
        total_pages=2
    )

    document.successful_pages = 2

    layout = layout_factory(
        page_numbers=(1, 2)
    )

    decision = route_document(document, layout)

    assert decision.selected_route == "uncertain"

    assert (
        "Extraction assessment does not cover all expected pages"
        in decision.reasons
    )


@pytest.mark.parametrize(
    "layout_page_numbers",
    [
        pytest.param((), id="missing_layout"),
        pytest.param((1, 1), id="duplicate_layout_page"),
        pytest.param((2,), id="incorrect_page_number")
    ]
)
def test_invalid_layout_coverage(
    layout_page_numbers,
    page_factory,
    document_factory,
    layout_factory
):

    document = document_factory(
        pages=[page_factory()]
    )

    layout = layout_factory(
        page_numbers=layout_page_numbers
    )

    decision = route_document(document, layout)

    assert decision.selected_route == "uncertain"

    assert (
        "Layout assessment does not cover all expected pages"
        in decision.reasons
    )


def test_duplicate_extraction_pages(
    page_factory,
    document_factory,
    layout_factory
):

    document = document_factory(
        pages=[
            page_factory(page_number=1),
            page_factory(page_number=1)
        ]
    )

    layout = layout_factory(
        page_numbers=(1, 2)
    )

    decision = route_document(document, layout)

    assert decision.selected_route == "uncertain"

    assert (
        "Extraction assessment does not cover all expected pages"
        in decision.reasons
    )


# ==========================================
# ROUTING PRECEDENCE TESTS
# ==========================================

def test_multimodal_takes_precedence_over_text_budget(
    page_factory,
    document_factory,
    layout_factory
):

    document = document_factory(
        pages=[
            page_factory(
                text="A" * 100,
                acceptable=False
            )
        ]
    )

    layout = layout_factory()

    policy = ModelRoutingPolicy(
        max_text_input_tokens=10,
        allow_multimodal=True
    )

    decision = route_document(
        document,
        layout,
        policy
    )

    assert decision.selected_route == "multimodal"


def test_multimodal_takes_precedence_over_layout_uncertainty(
    page_factory,
    document_factory,
    layout_factory
):

    document = document_factory(
        pages=[
            page_factory(acceptable=False)
        ]
    )

    layout = layout_factory(
        structure_status="uncertain"
    )

    decision = route_document(document, layout)

    assert decision.selected_route == "multimodal"

    assert (
        "Page 1 has unacceptable text quality"
        in decision.reasons
    )

    assert (
        "Document structure could not be reliably assessed"
        in decision.reasons
    )


def test_multiple_routing_reasons(
    page_factory,
    document_factory,
    layout_factory
):

    document = document_factory(
        pages=[
            page_factory(acceptable=False)
        ]
    )

    layout = layout_factory(
        structure_status="degraded"
    )

    policy = ModelRoutingPolicy(
        allow_multimodal=False
    )

    decision = route_document(
        document,
        layout,
        policy
    )

    assert decision.selected_route == "uncertain"

    assert (
        "Page 1 has unacceptable text quality"
        in decision.reasons
    )

    assert any(
        "degraded table structure" in reason
        for reason in decision.reasons
    )

    assert (
        "Multimodal processing is disabled by policy"
        in decision.reasons
    )
