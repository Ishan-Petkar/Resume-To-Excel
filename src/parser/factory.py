import os
from src.parser.pdf_parser import extract_text_from_pdf
from src.parser.docx_parser import extract_text_from_docx
from src.parser.image_parser import extract_text_from_image

def extract_text(file_path: str, groq_client=None) -> str:
    """
    Factory function to extract text based on file extension.
    """
    ext = os.path.splitext(file_path)[1].lower()
    
    if ext == ".pdf":
        return extract_text_from_pdf(file_path, groq_client)
    elif ext in [".docx", ".doc"]:
        return extract_text_from_docx(file_path)
    elif ext in [".jpg", ".jpeg", ".png"]:
        return extract_text_from_image(file_path, groq_client)
    else:
        print(f"Unsupported file format: {ext}")
        return ""
