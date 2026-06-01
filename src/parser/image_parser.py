import base64

def extract_text_from_image(file_path: str, groq_client=None) -> str:
    """
    Extracts text from an image (JPG/PNG) using Groq Vision.
    """
    if groq_client is None:
        print("Groq client not provided for image OCR.")
        return ""
        
    try:
        with open(file_path, "rb") as f:
            img_bytes = f.read()
            
        base64_image = base64.b64encode(img_bytes).decode("utf-8")
        
        response = groq_client.chat.completions.create(
            model="llama-3.2-11b-vision-preview",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text", 
                            "text": "Extract all readable text from this resume image. Output only the extracted text exactly as it appears. Do not summarize, explain, or add metadata."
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
        return response.choices[0].message.content or ""
    except Exception as e:
        print(f"Error during Groq Image OCR: {e}")
        return ""
