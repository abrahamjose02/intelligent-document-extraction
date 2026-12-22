
import pymupdf

from src.schemas import (
    PageLayoutAssessment,
    DocumentLayoutAssessment,
    TableStructureStatus
)


MAX_EMPTY_CELL_RATIO = 0.20


def assess_table_structure(
    rows: list[list[str | None]]
) -> tuple[TableStructureStatus, list[str]]:

    reasons: list[str] = []

    if not rows:
        return "degraded", ["No table rows extracted"]

    if len(rows) < 2:
        reasons.append("Insufficient table rows")

    column_counts = [len(row) for row in rows]

    if min(column_counts) < 2:
        reasons.append("Insufficient table columns")

    if len(set(column_counts)) > 1:
        reasons.append("Inconsistent column counts")

    total_cells = sum(column_counts)

    if total_cells == 0:
        return "degraded", ["No table cells extracted"]

    empty_cells = sum(
        1
        for row in rows
        for cell in row
        if cell is None or not cell.strip()
    )

    empty_cell_ratio = empty_cells / total_cells

    if empty_cell_ratio > MAX_EMPTY_CELL_RATIO:
        reasons.append(
            f"Empty cell ratio exceeds threshold: "
            f"{empty_cell_ratio:.2%}"
        )

    if reasons:
        return "degraded", reasons

    return "preserved", []


def aggregate_structure_status(
    statuses: list[TableStructureStatus]
) -> TableStructureStatus:

    if "degraded" in statuses:
        return "degraded"

    if "uncertain" in statuses:
        return "uncertain"

    if "preserved" in statuses:
        return "preserved"

    return "not_applicable"


def analyze_page_layout(
    page: pymupdf.Page
) -> PageLayoutAssessment:

    page_number = page.number + 1
    reasons: list[str] = []
    statuses: list[TableStructureStatus] = []
    table_count = 0

    try:
        detected_tables = page.find_tables()
        tables = detected_tables.tables

        table_count = len(tables)

        if table_count == 0:

            if not page.get_text().strip():
                return PageLayoutAssessment(
                    page_number=page_number,
                    table_count=0,
                    table_structure_status="uncertain",
                    reasons=[
                        "No native text available; "
                        "table detection may be unreliable"
                    ]
                )

            return PageLayoutAssessment(
                page_number=page_number,
                table_count=0,
                table_structure_status="not_applicable"
            )

        for index, table in enumerate(tables, start=1):

            rows = table.extract()

            status, table_reasons = assess_table_structure(
                rows
            )

            statuses.append(status)

            for reason in table_reasons:
                reasons.append(
                    f"Table {index}: {reason}"
                )

        return PageLayoutAssessment(
            page_number=page_number,
            table_count=table_count,
            table_structure_status=aggregate_structure_status(
                statuses
            ),
            reasons=reasons
        )

    except Exception as error:

        return PageLayoutAssessment(
            page_number=page_number,
            table_count=table_count,
            table_structure_status="uncertain",
            reasons=[
                f"Layout analysis failed: "
                f"{type(error).__name__}: {error}"
            ]
        )


def analyze_document_layout(
    file_path: str
) -> DocumentLayoutAssessment:

    pages: list[PageLayoutAssessment] = []
    reasons: list[str] = []

    try:
        with pymupdf.open(file_path) as document:

            for page_index in range(len(document)):

                page = document.load_page(page_index)

                assessment = analyze_page_layout(page)

                pages.append(assessment)

                for reason in assessment.reasons:
                    reasons.append(
                        f"Page {assessment.page_number}: "
                        f"{reason}"
                    )

    except Exception as error:

        reasons.append(
            f"Document layout analysis failed: "
            f"{type(error).__name__}: {error}"
        )

        return DocumentLayoutAssessment(
            total_tables=sum(
                page.table_count for page in pages
            ),
            table_structure_status="uncertain",
            pages=pages,
            reasons=reasons
        )

    if not pages:
        return DocumentLayoutAssessment(
            table_structure_status="uncertain",
            reasons=["No pages available for layout analysis"]
        )

    return DocumentLayoutAssessment(
        total_tables=sum(
            page.table_count for page in pages
        ),
        table_structure_status=aggregate_structure_status(
            [
                page.table_structure_status
                for page in pages
            ]
        ),
        pages=pages,
        reasons=reasons
    )
