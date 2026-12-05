from src.document_extractor import extract_document

file_path = "samples/resumes/resume_mixed.pdf"

if __name__ == "__main__":
    result = extract_document(file_path)

    print(f"File: {result.file_path}")
    print(f"Document Status: {result.status}")
    print(f"Total Pages: {result.total_pages}")
    print(f"Successful Pages: {result.successful_pages}")
    print(f"Failed Pages: {result.failed_pages}")
    print(f"Error: {result.error}")
    print()

    for page_result in result.pages:
        print(f"Page: {page_result.page_number}")
        print(f"Character count: {page_result.character_count}")
        print(f"Extraction method: {page_result.extraction_method}")
        print(f"Status: {page_result.status}")
        print(f"Error: {page_result.error}")
        print()
        