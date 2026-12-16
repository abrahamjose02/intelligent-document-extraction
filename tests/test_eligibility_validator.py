import pytest
from src.schemas import PageExtractionResult,DocumentExtractionResult,ExtractionMethod,ExtractionStatus,DocumentExtractionStatus

from src.eligibility_validator import validate_eligibility

from src.quality_assessor import assess_text_quality
from src.schemas import TextQualityPolicy

@pytest.fixture
def page_factory():

    def create_page(
            page_number:int = 1,
            text:str = "Sample resume Content",
            extraction_method:ExtractionMethod | None = "native",
            status:ExtractionStatus = "success",
            error:str | None = None
    ) -> PageExtractionResult:

        return PageExtractionResult(
            page_number=page_number,
            text=text,
            character_count=len(text.strip()),
            extraction_method=extraction_method,
            status=status,
            error=error
        )
        
    return create_page

@pytest.fixture
def document_factory():

    def create_document(
            pages:list[PageExtractionResult],
            status:DocumentExtractionStatus = "success",
            file_path:str = "sample.pdf",
            error:str | None = None
    ) -> DocumentExtractionResult :
        successful_pages = 0
        failed_pages = 0
        for page in pages:
            if(page.status == "success"):
                successful_pages += 1
            if(page.status == "failed"):
                failed_pages += 1

        total_pages = len(pages)

        return DocumentExtractionResult(
            file_path=file_path,
            status=status,
            pages=pages,
            total_pages=total_pages,
            successful_pages=successful_pages,
            failed_pages=failed_pages,
            error=error

        )
    return create_document
    
@pytest.mark.parametrize(
        "text, expected_eligible, expected_reasons",
        [
            ("Sample resume content", True,[]),
            ("",False,["Page 1 contains whitespace or empty text"]),
            (" ",False,["Page 1 contains whitespace or empty text"])
        ],
        ids=[
            "valid_text",
            "empty_text",
            "whitespace_only"
        ]
)

def test_document_text_eligibility(
            page_factory,
            document_factory,
            text,
            expected_eligible,
            expected_reasons
    ):
    page = page_factory(text=text)

    document = document_factory(
        status="success",
        pages = [page],
    )

    result = validate_eligibility(document=document)

    assert result.eligible is expected_eligible
    assert result.reasons == expected_reasons

@pytest.mark.parametrize(
    "status, page_inputs, expected_reasons",
    [
        # Scenario 1: Completely failed extraction
        (
            "failed",
            [
                {
                    "page_number": 1,
                    "text": "",
                    "status": "failed",
                    "extraction_method": None,
                    "error": "OCR failed"
                }
            ],
            [
                "Document Extraction Status is not successful",
                "Page 1 contains whitespace or empty text"
            ]
        ),

        # Scenario 2: Partially successful extraction
        (
            "partial_success",
            [
                {
                    "page_number": 1,
                    "text": "Sample resume content",
                    "status": "success",
                    "extraction_method": "native"
                },
                {
                    "page_number": 2,
                    "text": "",
                    "status": "failed",
                    "extraction_method": None,
                    "error": "OCR failed"
                }
            ],
            [
                "Document Extraction Status is not successful",
                "Page 2 contains whitespace or empty text"
            ]
        ),

        # Scenario 3: Zero-page document
        (
            "success",
            [],
            [
                "Document's Total pages is 0"
            ]
        ),

        # Scenario 4: Multiple rejection reasons
        (
            "partial_success",
            [
                {
                    "page_number": 1,
                    "text": "Sample resume content",
                    "status": "success",
                    "extraction_method": "native"
                },
                {
                    "page_number": 2,
                    "text": "",
                    "status": "failed",
                    "extraction_method": None,
                    "error": "OCR failed"
                },
                {
                    "page_number": 3,
                    "text": "   ",
                    "status": "failed",
                    "extraction_method": None,
                    "error": "Extraction failed"
                }
            ],
            [
                "Document Extraction Status is not successful",
                "Page 2 contains whitespace or empty text",
                "Page 3 contains whitespace or empty text"
            ]
        )
    ],
    ids=[
        "failed_extraction",
        "partial_extraction",
        "zero_page_document",
        "multiple_rejection_reasons"
    ]
)
def test_document_rejections(
    page_factory,
    document_factory,
    status,
    page_inputs,
    expected_reasons
):
    pages  = [
        page_factory(**page_data)
        for page_data in page_inputs
    ]

    document = document_factory(
        status=status,
        pages=pages
    )

    result = validate_eligibility(document=document)

    assert result.eligible is False
    assert result.reasons == expected_reasons



@pytest.mark.parametrize(
    "text, expected_eligible",
    [
        (
            "This is a valid document with sufficient text for extraction.",
            True
        ),
        (
            "@#$%" * 20,
            False
        )
    ],
    ids=[
        "acceptable_page_quality",
        "unacceptable_page_quality"
    ]
)
def test_document_quality_eligibility(
    page_factory,
    document_factory,
    text,
    expected_eligible
):
    page = page_factory(text=text)

    page.quality_assessment = assess_text_quality(
        text,
        TextQualityPolicy()
    )

    document = document_factory(
        pages=[page],
        status="success"
    )

    result = validate_eligibility(document)

    assert result.eligible is expected_eligible

    if expected_eligible:

        assert result.reasons == []

    else:

        assert result.reasons == [
            "Page 1: Alphanumeric ratio is below the minimum threshold"
        ]
