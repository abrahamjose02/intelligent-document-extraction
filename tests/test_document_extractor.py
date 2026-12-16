import pytest
import pymupdf

import src.document_extractor as extractor
from src.document_extractor import extract_document
from src.schemas import TextQualityPolicy
from src.eligibility_validator import validate_eligibility


NATIVE_TEXT = (
    "This is a sample native PDF document "
    "created for automated extraction testing."
)

OCR_TEXT = (
    "This is sample text returned by "
    "our simulated OCR extraction function."
)


@pytest.fixture
def pdf_factory(tmp_path):

    def create_pdf(
        page_texts: list[str],
        filename: str = "sample.pdf"
    ) -> str:

        file_path = tmp_path / filename

        with pymupdf.open() as document:

            for text in page_texts:
                page = document.new_page()

                if text:
                    page.insert_text((72, 72), text)

            document.save(str(file_path))

        return str(file_path)

    return create_pdf



@pytest.mark.parametrize(
    "page_texts, expected_methods, expected_texts",
    [
        (
            [NATIVE_TEXT],
            ["native"],
            [NATIVE_TEXT]
        ),
        (
            [""],
            ["ocr"],
            [OCR_TEXT]
        ),
        (
            [NATIVE_TEXT, ""],
            ["native", "ocr"],
            [NATIVE_TEXT, OCR_TEXT]
        )
    ],
    ids=[
        "native_pdf",
        "ocr_fallback",
        "mixed_extraction"
    ]
)

def test_document_extraction(
    pdf_factory,
    monkeypatch,
    page_texts,
    expected_methods,
    expected_texts
):
    # Arrange
    file_path = pdf_factory(page_texts)

    ocr_calls = []

    def mock_ocr(page):
        ocr_calls.append(page.number)
        return OCR_TEXT

    monkeypatch.setattr(
        extractor,
        "extract_ocr_text",
        mock_ocr
    )

    # Act
    result = extract_document(file_path)

    # Assert
    assert result.status == "success"
    assert result.total_pages == len(page_texts)
    assert result.successful_pages == len(page_texts)
    assert result.failed_pages == 0
    assert result.error is None
    assert len(result.pages) == len(page_texts)

    for index, page in enumerate(result.pages):

        assert page.page_number == index + 1
        assert page.status == "success"
        assert page.extraction_method == expected_methods[index]
        assert page.text.strip() == expected_texts[index]
        assert page.character_count == len(expected_texts[index])
        assert page.error is None

    expected_ocr_calls = [
        index
        for index, method in enumerate(expected_methods)
        if method == "ocr"
    ]

    assert ocr_calls == expected_ocr_calls




@pytest.mark.parametrize(
    "file_type, expected_error",
    [
        ("nonexistent", "FileNotFoundError"),
        ("corrupted", "FileDataError")
    ],
    ids=[
        "nonexistent_pdf",
        "corrupted_pdf"
    ]
)
def test_invalid_document(
    tmp_path,
    file_type,
    expected_error
):
    # Arrange
    file_path = tmp_path / "invalid.pdf"

    if file_type == "corrupted":
        file_path.write_bytes(
            b"This is not a valid PDF document."
        )

    # Act
    result = extract_document(str(file_path))

    # Assert
    assert result.status == "failed"
    assert result.total_pages == 0
    assert result.successful_pages == 0
    assert result.failed_pages == 0
    assert result.pages == []
    assert result.error is not None
    assert expected_error in result.error


@pytest.mark.parametrize(
    "failed_page_indexes, expected_status, expected_successful_pages",
    [
        ([0], "partial_success", 1),
        ([0, 1], "failed", 0)
    ],
    ids=[
        "single_page_ocr_failure",
        "all_pages_ocr_failure"
    ]
)
def test_page_level_extraction_failure(
    pdf_factory,
    monkeypatch,
    failed_page_indexes,
    expected_status,
    expected_successful_pages
):
    # Arrange
    file_path = pdf_factory(["", ""])

    def mock_ocr(page):

        if page.number in failed_page_indexes:
            raise RuntimeError("Simulated OCR failure")

        return OCR_TEXT

    monkeypatch.setattr(
        extractor,
        "extract_ocr_text",
        mock_ocr
    )

    # Act
    result = extract_document(file_path)

    # Assert
    assert result.status == expected_status
    assert result.total_pages == 2
    assert result.successful_pages == expected_successful_pages
    assert result.failed_pages == len(failed_page_indexes)
    assert len(result.pages) == 2
    assert result.error is None

    for index, page in enumerate(result.pages):

        assert page.page_number == index + 1

        if index in failed_page_indexes:

            assert page.status == "failed"
            assert page.text == ""
            assert page.character_count == 0
            assert page.extraction_method is None
            assert page.error is not None
            assert "Simulated OCR failure" in page.error

        else:

            assert page.status == "success"
            assert page.extraction_method == "ocr"
            assert page.text == OCR_TEXT
            assert page.character_count == len(OCR_TEXT)
            assert page.error is None



def test_document_level_exception(monkeypatch):

    # Arrange
    def mock_open(*args, **kwargs):
        raise RuntimeError(
            "Simulated document-level failure"
        )

    monkeypatch.setattr(
        extractor.pymupdf,
        "open",
        mock_open
    )

    # Act
    result = extract_document("sample.pdf")

    # Assert
    assert result.status == "failed"
    assert result.total_pages == 0
    assert result.successful_pages == 0
    assert result.failed_pages == 0
    assert result.pages == []
    assert result.error is not None

    assert "Simulated document-level failure" in result.error


@pytest.mark.parametrize(
    "native_text, ocr_text, expected_method, expected_acceptable, expected_ocr_calls",
    [
        (
            NATIVE_TEXT,
            OCR_TEXT,
            "native",
            True,
            0
        ),
        (
            "Short text",
            OCR_TEXT,
            "ocr",
            True,
            1
        ),
        (
            "@#$%" * 20,
            OCR_TEXT,
            "ocr",
            True,
            1
        ),
        (
            "",
            "@#$%" * 20,
            "ocr",
            False,
            1
        ),
        (
            "",
            "",
            "ocr",
            False,
            1
        )
    ],
    ids=[
        "acceptable_native_quality",
        "insufficient_native_text",
        "corrupted_native_quality",
        "unacceptable_ocr_quality",
        "empty_ocr_result"
    ]
)
def test_quality_aware_fallback(
    pdf_factory,
    monkeypatch,
    native_text,
    ocr_text,
    expected_method,
    expected_acceptable,
    expected_ocr_calls
):
    file_path = pdf_factory([native_text])

    ocr_calls = []

    def mock_ocr(page):
        ocr_calls.append(page.number)
        return ocr_text

    monkeypatch.setattr(
        extractor,
        "extract_ocr_text",
        mock_ocr
    )

    result = extract_document(file_path)

    assert result.status == "success"
    assert result.successful_pages == 1
    assert len(ocr_calls) == expected_ocr_calls

    page = result.pages[0]

    assert page.extraction_method == expected_method

    assert page.quality_assessment is not None

    assert (
        page.quality_assessment.acceptable
        is expected_acceptable
    )

    eligibility = validate_eligibility(result)

    assert eligibility.eligible is expected_acceptable


def test_custom_extraction_quality_policy(
    pdf_factory,
    monkeypatch
):
    file_path = pdf_factory(
        ["Short invoice text"]
    )

    def mock_ocr(page):
        pytest.fail(
            "OCR should not be called for acceptable native text"
        )

    monkeypatch.setattr(
        extractor,
        "extract_ocr_text",
        mock_ocr
    )

    policy = TextQualityPolicy(
        min_character_count=10
    )

    result = extract_document(
        file_path,
        quality_policy=policy
    )

    assert result.status == "success"

    assert result.pages[0].extraction_method == "native"

    assert result.pages[0].quality_assessment.acceptable is True
