from src.pdf_extractor import extract_pdf_text

extracted_text = extract_pdf_text("samples/resumes/resume.pdf")

print(extracted_text)