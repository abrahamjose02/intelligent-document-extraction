from src.document_extractor import extract_document

file_path = "samples/resumes/resume_mixed.pdf"

if __name__ == "__main__":
    result = extract_document(file_path)

    for value in result:
        print(f"Page: {value.page_number}")
        print(f"Character count: {value.character_count}")
        print(f"Extraction method: {value.extraction_method}")
        print(f"Status: {value.status}")
        print(f"Error: {value.error}")
        print()