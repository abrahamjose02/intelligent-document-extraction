import pymupdf

def create_scanned_pdf(
        input_path:str,
        output_path:str
) -> None:
    with pymupdf.open(input_path) as doc:
        with pymupdf.open() as new_pdf:
            for page in doc:
                pixmap = page.get_pixmap(dpi=300)
                rect = page.rect
                new_page = new_pdf.new_page(
                    width=rect.width,
                    height=rect.height
                )
                new_page.insert_image(
                    rect=new_page.rect,
                    pixmap=pixmap
                )

            new_pdf.save(output_path)


if __name__ == "__main__":
    create_scanned_pdf(
        input_path="samples/resumes/resume.pdf",
        output_path="samples/resumes/resume_scanned.pdf"
    )