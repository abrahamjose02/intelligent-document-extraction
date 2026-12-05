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