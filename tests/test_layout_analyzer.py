
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import pymupdf

from src.layout_analyzer import (
    assess_table_structure,
    aggregate_structure_status,
    analyze_page_layout,
    analyze_document_layout
)


HEALTHY_TABLE = [
    ["Product", "Quantity", "Price"],
    ["Laptop", "2", "50000"],
    ["Monitor", "3", "10000"]
]

DEGRADED_TABLE = [
    ["Product", "Quantity", "Price"],
    ["Laptop", None, "50000"],
    [None, "3", None]
]


# ==================================================
# Table Structure Assessment
# ==================================================

@pytest.mark.parametrize(
    "rows, expected_status, expected_reason",
    [
        (
            HEALTHY_TABLE,
            "preserved",
            None
        ),
        (
            DEGRADED_TABLE,
            "degraded",
            "Empty cell ratio exceeds threshold"
        ),
        (
            [],
            "degraded",
            "No table rows extracted"
        ),
        (
            [["Product", "Price"]],
            "degraded",
            "Insufficient table rows"
        ),
        (
            [["Product"], ["Laptop"]],
            "degraded",
            "Insufficient table columns"
        ),
        (
            [["Product", "Price"], ["Laptop", "50000", "2"]],
            "degraded",
            "Inconsistent column counts"
        ),
        (
            [[], []],
            "degraded",
            "No table cells extracted"
        ),
        (
            [
                ["A", "B", "C", "D", "E"],
                ["1", "2", "3", None, " "]
            ],
            "preserved",
            None
        ),
        (
            [
                ["A", "B", "C", "D", "E"],
                ["1", "2", None, None, " "]
            ],
            "degraded",
            "Empty cell ratio exceeds threshold"
        )
    ],
    ids=[
        "healthy_table",
        "degraded_table",
        "empty_table",
        "single_row",
        "single_column",
        "inconsistent_columns",
        "no_cells",
        "exact_empty_cell_threshold",
        "above_empty_cell_threshold"
    ]
)
def test_assess_table_structure(
    rows,
    expected_status,
    expected_reason
):
    status, reasons = assess_table_structure(rows)

    assert status == expected_status

    if expected_reason is None:
        assert reasons == []
    else:
        assert any(
            expected_reason in reason
            for reason in reasons
        )


# ==================================================
# Status Aggregation
# ==================================================

@pytest.mark.parametrize(
    "statuses, expected_status",
    [
        ([], "not_applicable"),

        (
            ["not_applicable", "not_applicable"],
            "not_applicable"
        ),

        (
            ["not_applicable", "preserved"],
            "preserved"
        ),

        (
            ["preserved", "uncertain"],
            "uncertain"
        ),

        (
            ["preserved", "degraded"],
            "degraded"
        ),

        (
            ["uncertain", "degraded", "preserved"],
            "degraded"
        )
    ],
    ids=[
        "empty_statuses",
        "no_tables",
        "preserved_priority",
        "uncertain_priority",
        "degraded_priority",
        "mixed_statuses"
    ]
)
def test_aggregate_structure_status(
    statuses,
    expected_status
):
    assert aggregate_structure_status(
        statuses
    ) == expected_status


# ==================================================
# Page-Level Layout Analysis
# ==================================================

@pytest.fixture
def page_factory():

    def create_page(
        text="Sample native text",
        tables=None,
        page_number=0
    ):
        page = Mock()

        page.number = page_number
        page.get_text.return_value = text

        mock_tables = []

        for rows in tables or []:
            table = Mock()
            table.extract.return_value = rows
            mock_tables.append(table)

        page.find_tables.return_value = SimpleNamespace(
            tables=mock_tables
        )

        return page

    return create_page


@pytest.mark.parametrize(
    "text, tables, expected_status, expected_count",
    [
        (
            "Native text",
            [],
            "not_applicable",
            0
        ),
        (
            "",
            [],
            "uncertain",
            0
        ),
        (
            "Native text",
            [HEALTHY_TABLE],
            "preserved",
            1
        ),
        (
            "Native text",
            [DEGRADED_TABLE],
            "degraded",
            1
        ),
        (
            "Native text",
            [HEALTHY_TABLE, DEGRADED_TABLE],
            "degraded",
            2
        )
    ],
    ids=[
        "native_no_tables",
        "no_native_text",
        "healthy_table",
        "degraded_table",
        "multiple_tables"
    ]
)
def test_analyze_page_layout(
    page_factory,
    text,
    tables,
    expected_status,
    expected_count
):
    page = page_factory(
        text=text,
        tables=tables
    )

    result = analyze_page_layout(page)

    assert result.page_number == 1
    assert result.table_count == expected_count
    assert result.table_structure_status == expected_status

    if expected_status in ("degraded", "uncertain"):
        assert result.reasons
    else:
        assert result.reasons == []


def test_page_layout_analysis_failure(page_factory):

    page = page_factory()

    page.find_tables.side_effect = RuntimeError(
        "Simulated table detection failure"
    )

    result = analyze_page_layout(page)

    assert result.table_structure_status == "uncertain"
    assert result.table_count == 0

    assert any(
        "Simulated table detection failure" in reason
        for reason in result.reasons
    )


# ==================================================
# Document-Level Layout Analysis
# ==================================================

@pytest.fixture
def pdf_factory(tmp_path):

    def create_pdf(page_texts):

        file_path = tmp_path / "layout_sample.pdf"

        with pymupdf.open() as document:

            for text in page_texts:
                page = document.new_page()

                if text:
                    page.insert_text((72, 72), text)

            document.save(str(file_path))

        return str(file_path)

    return create_pdf


@pytest.mark.parametrize(
    "page_texts, expected_status, expected_page_statuses",
    [
        (
            ["Native document text"],
            "not_applicable",
            ["not_applicable"]
        ),
        (
            [""],
            "uncertain",
            ["uncertain"]
        ),
        (
            ["Native document text", ""],
            "uncertain",
            ["not_applicable", "uncertain"]
        )
    ],
    ids=[
        "native_document",
        "no_native_text_document",
        "mixed_document"
    ]
)
def test_analyze_document_layout(
    pdf_factory,
    page_texts,
    expected_status,
    expected_page_statuses
):
    file_path = pdf_factory(page_texts)

    result = analyze_document_layout(file_path)

    assert result.total_tables == 0
    assert result.table_structure_status == expected_status

    assert len(result.pages) == len(page_texts)

    assert [
        page.table_structure_status
        for page in result.pages
    ] == expected_page_statuses

    assert [
        page.page_number
        for page in result.pages
    ] == list(range(1, len(page_texts) + 1))


@pytest.mark.parametrize(
    "file_type",
    ["nonexistent", "corrupted"]
)
def test_invalid_document_layout(tmp_path, file_type):

    file_path = tmp_path / "invalid.pdf"

    if file_type == "corrupted":
        file_path.write_bytes(b"Invalid PDF content")

    result = analyze_document_layout(str(file_path))

    assert result.total_tables == 0
    assert result.table_structure_status == "uncertain"
    assert result.pages == []

    assert any(
        "Document layout analysis failed" in reason
        for reason in result.reasons
    )
