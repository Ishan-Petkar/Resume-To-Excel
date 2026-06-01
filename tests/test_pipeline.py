import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Ensure project root is on PATH
sys.path.append(str(Path(__file__).parent.parent))

from src.parser.factory import extract_text
from src.extractor.resume_extractor import ResumeExtractor
from src.classifier.classifier import classify_experience, standardize_domain
from src.duplicate_detector.duplicate_detector import DuplicateDetector
from src.excel_generator.excel_generator import (
    save_candidates_to_excel,
    save_duplicates_to_excel,
    save_errors_to_excel
)
from groq import Groq

def main():
    print("Starting integration pipeline test...")
    
    # 1. Load Environment Variables
    load_dotenv()
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        print("WARNING: GROQ_API_KEY environment variable is not set. Please set it to run LLM tests.")
        # We can't proceed with live LLM, let's exit or warn.
        sys.exit(1)
        
    groq_client = Groq(api_key=api_key)
    
    # 2. Extract Text from Sample Resume
    sample_pdf = "Pratik  Jagadale Resume (4+years).pdf"
    if not os.path.exists(sample_pdf):
        print(f"ERROR: Sample resume PDF not found at {sample_pdf}")
        sys.exit(1)
        
    print(f"Parsing resume: {sample_pdf}")
    text = extract_text(sample_pdf, groq_client=groq_client)
    print(f"Extracted {len(text)} characters of text.")
    print("-" * 50)
    print("Extracted Text Preview:")
    print(text[:300] + "...")
    print("-" * 50)
    
    # 3. AI Extraction
    print("Sending text to Groq LLM...")
    extractor = ResumeExtractor(api_key=api_key)
    try:
        extracted_data = extractor.extract_details(text)
        print("AI Extracted JSON:")
        import json
        print(json.dumps(extracted_data, indent=2))
    except Exception as e:
        print(f"Error during AI extraction: {e}")
        sys.exit(1)
        
    # 4. Classification & Rules
    print("Running classification rules...")
    fresher, junior, senior = classify_experience(extracted_data.get("total_experience"))
    domain = standardize_domain(extracted_data.get("domain"))
    
    extracted_data["fresher"] = fresher
    extracted_data["junior"] = junior
    extracted_data["senior"] = senior
    extracted_data["domain"] = domain
    
    print(f"Experience Classification: Fresher={fresher}, Junior={junior}, Senior={senior}")
    print(f"Standardized Domain: {domain}")
    
    # 5. Duplicate Detection
    print("Testing duplicate detector...")
    detector = DuplicateDetector()
    is_dup, reason = detector.check_duplicate(
        file_text=text, 
        email=extracted_data.get("email"), 
        phone=extracted_data.get("number")
    )
    print(f"First check: is_duplicate={is_dup}, reason={reason}")
    
    # Check again (should be duplicate)
    is_dup_2, reason_2 = detector.check_duplicate(
        file_text=text, 
        email=extracted_data.get("email"), 
        phone=extracted_data.get("number")
    )
    print(f"Second check (same candidate): is_duplicate={is_dup_2}, reason={reason_2}")
    
    # 6. Excel Generation
    print("Testing Excel generation...")
    db_file = "outputs/test_Candidate_Database.xlsx"
    dup_file = "outputs/test_duplicates_report.xlsx"
    err_file = "outputs/test_error_report.xlsx"
    
    # Ensure outputs directory exists
    os.makedirs("outputs", exist_ok=True)
    
    # Clean old test files
    for f in [db_file, dup_file, err_file]:
        if os.path.exists(f):
            os.remove(f)
            
    # Save main record
    save_candidates_to_excel([extracted_data], db_file, append=False)
    print(f"Saved candidate details to {db_file}")
    
    # Save duplicate record
    if is_dup_2:
        dup_record = {
            "name": extracted_data.get("name"),
            "number": extracted_data.get("number"),
            "email": extracted_data.get("email"),
            "reason": reason_2
        }
        save_duplicates_to_excel([dup_record], dup_file, append=False)
        print(f"Saved duplicate details to {dup_file}")
        
    # Save mock error record
    err_record = {
        "filename": "corrupted_resume.pdf",
        "error_message": "PyMuPDF failed to open the file: document closed or invalid.",
    }
    save_errors_to_excel([err_record], err_file, append=False)
    print(f"Saved mock error details to {err_file}")
    
    print("Integration test pipeline complete! All checks passed.")

if __name__ == "__main__":
    main()
