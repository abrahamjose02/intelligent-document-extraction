import pymupdf

native_path = "samples/resumes/resume.pdf"
scanned_path = "samples/resumes/resume_scanned.pdf"
output_path = "samples/resumes/resume_mixed.pdf"

def create_mixed_pdf(
        native_path:str,
        scanned_path:str,
        output_path:str
) -> None:
    with(
        pymupdf.open(native_path) as native_doc,
        pymupdf.open(scanned_path) as scanned_doc,
        pymupdf.open() as mixed_doc
    ):
        mixed_doc.insert_pdf(
            native_doc,
            from_page=0,
            to_page=0
        )

        mixed_doc.insert_pdf(
            scanned_doc,
            from_page=1,
            to_page=1
        )

        mixed_doc.save(output_path)


if __name__ == "__main__":
    create_mixed_pdf(native_path,scanned_path,output_path)
    