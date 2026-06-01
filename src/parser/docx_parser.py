import docx

def extract_text_from_docx(file_path: str) -> str:
    """
    Extracts text from a DOCX file, including paragraphs and tables.
    """
    doc = docx.Document(file_path)
    full_text = []
    
    # Extract paragraph text
    for para in doc.paragraphs:
        if para.text.strip():
            full_text.append(para.text)
            
    # Extract table text
    for table in doc.tables:
        for row in table.rows:
            # Avoid duplicate cells if there are merged cells
            row_text = []
            seen_cells = set()
            for cell in row.cells:
                if cell not in seen_cells:
                    seen_cells.add(cell)
                    if cell.text.strip():
                        row_text.append(cell.text.strip())
            if row_text:
                full_text.append(" | ".join(row_text))
                
    return "\n".join(full_text)
