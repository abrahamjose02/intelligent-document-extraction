from src.document_extractor import extract_document

file_path = "samples/resumes/resume_mixed.pdf"

if __name__ == "__main__":
    result = extract_document(file_path)

    for value in result:
        print(f"Page : {value['page_number']}")
        print(f"Character_Count : {value['character_count']}")
        print(f"Extraction_Method : {value['extraction_method']}")
        print()