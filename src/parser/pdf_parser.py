import fitz  # PyMuPDF
import base64
import os
from typing import Optional

def extract_text_from_pdf(file_path: str, groq_client=None) -> str:
    """
    Extracts text from a PDF. If the PDF is scanned (has very little or no native text),
    it renders pages to images and uses Groq Llama 3.2 Vision for OCR if client is provided.
    """
    doc = fitz.open(file_path)
    text = ""
    
    # Attempt native extraction first
    for page in doc:
        text += page.get_text()
        
    text_stripped = text.strip()
    
    # If native text extraction returned almost nothing, it's likely a scanned PDF
    if len(text_stripped) < 100 and groq_client is not None:
        print(f"Native text extraction yielded {len(text_stripped)} chars. Falling back to Groq OCR...")
        ocr_text_parts = []
        for page_num in range(len(doc)):
            page = doc[page_num]
            # Render page to image bytes (PNG) at 150 DPI
            pix = page.get_pixmap(dpi=150)
            img_bytes = pix.tobytes("png")
            
            # Encode image to base64
            base64_image = base64.b64encode(img_bytes).decode("utf-8")
            
            try:
                # Call Groq Vision API
                response = groq_client.chat.completions.create(
                    model="llama-3.2-11b-vision-preview",
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "text", 
                                    "text": "Extract all readable text from this document page. Output only the extracted text exactly as it appears. Do not summarize, explain, or add metadata."
                                },
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:image/png;base64,{base64_image}"
                                    }
                                }
                            ]
                        }
                    ],
                    temperature=0.0
                )
                ocr_page_text = response.choices[0].message.content
                if ocr_page_text:
                    ocr_text_parts.append(ocr_page_text)
            except Exception as e:
                print(f"Error during Groq OCR on page {page_num + 1}: {e}")
                
        if ocr_text_parts:
            text = "\n\n--- OCR PAGE BREAK ---\n\n".join(ocr_text_parts)
            
    doc.close()
    return text
