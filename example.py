# import pymupdf

# doc = pymupdf.open("samples/resumes/resume.pdf")

# # What: Opens a PDF and returns a Document object.

# # Why: It provides access to the individual pages, metadata and other internal document information.

# len(doc) # Returns the number of pages in the document.

# page = doc[0] # Returns the first page of the document.

# text = page.get_text() # Returns the text of the page.

# doc.close() # Closes the document.

# import pymupdf

# with pymupdf.open("samples/resumes/resume.pdf") as doc:
#     for page in doc:
#         print(page.get_text())
#         ocr_textpage = page.get_textpage_ocr(
#             language="eng",
#             dpi=300,
#             full=True,
#             tessdata="/opt/homebrew/share/tessdata"
#         )

#         page.get_text(textpage=ocr_textpage)


# type ExtractionMethod = "native" | "ocr";

# from typing import Literal

# ExtractionMethod = Literal["native","ocr"]

# from pydantic import BaseModel
# from typing import Literal

# class Product(BaseModel):
#     name: str
#     status: Literal["available", "unavailable"]


# error:string | null

# error : str | None = None


# import pytest

# @pytest.fixture

# def sample_number():
#     return 10

# def test_number(sample_number):
#     assert sample_number == 10

# @pytest.fixture
# def number_factory():

#     def create_number(value:int):
#         return value * 2

#     return create_number


# def test_number(number_factory):
#     first = number_factory(10)
#     second = number_factory(20)


#     assert first == 20
#     assert second == 40

import pytest

def add(a:int,b:int) -> int:
    return a+b

def test_add_positive():
    assert add(2,3) == 5

def test_add_negative():
    assert add(-2, -3) == -5

def test_add_zero():
    assert add(0, 0) == 0

@pytest.mark.parametrize(
    "a,b,expected"
    [
        (2,3,5),
        (-2,-3,-5),
        (0,0,0)
    ]
)

def test_add(a,b,expected):
    assert add(a,b) == expected



@pytest.mark.parametrize(
    "parameter_names",
    [
        # Parameter values
    ]
)

@pytest.mark.parametrize(
    "text, expected_count",
    [
        ("Hello", 5),
        ("", 0),
        ("   ", 0),
        ("  Hello  ", 5)
    ]
)
def test_character_count(text, expected_count):
    assert len(text.strip()) == expected_count


@pytest.mark.parametrize(
    "text, expected_eligible",
    [
        ("Sample resume content", True),
        ("", False),
        ("   ", False)
    ]
)
def test_document_text_eligibility(
    page_factory,
    document_factory,
    text,
    expected_eligible
):
    # Arrange
    page = page_factory(text=text)

    document = document_factory(
        status="success",
        pages=[page]
    )

    # Act
    result = validate_eligibility(document)

    # Assert
    assert result.eligible is expected_eligible


data = {
    "page_number":1,
    "text":"Hello"
}

page_factory(**data)


