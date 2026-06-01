import os
import sys
from pathlib import Path
from unittest.mock import MagicMock

# Ensure project root is on PATH
sys.path.append(str(Path(__file__).parent.parent))

from src.parser.factory import extract_text
from src.extractor.resume_extractor import ResumeExtractor
from src.classifier.classifier import classify_experience, standardize_domain
from src.duplicate_detector.duplicate_detector import DuplicateDetector
from src.excel_generator.excel_generator import (
    save_candidates_to_excel,
    save_duplicates_to_excel,
    save_errors_to_excel,
    load_existing_database
)

def test_pipeline():
    print("Starting mock integration pipeline test...")
    
    # 1. Ensure output directory exists and cleanup test outputs
    test_outputs_dir = os.path.join(os.getcwd(), "outputs", "test_run")
    os.makedirs(test_outputs_dir, exist_ok=True)
    
    db_file = os.path.join(test_outputs_dir, "test_Candidate_Database.xlsx")
    dup_file = os.path.join(test_outputs_dir, "test_duplicates_report.xlsx")
    err_file = os.path.join(test_outputs_dir, "test_error_report.xlsx")
    
    for f in [db_file, dup_file, err_file]:
        if os.path.exists(f):
            os.remove(f)

    # 2. Parse text from the sample resume
    sample_pdf = "Pratik  Jagadale Resume (4+years).pdf"
    if not os.path.exists(sample_pdf):
        print(f"ERROR: Sample resume PDF not found at {sample_pdf}")
        sys.exit(1)
        
    print(f"Extracting text from: {sample_pdf}")
    # Mocking groq_client to avoid vision API call if scanned (here it's native PDF anyway)
    text = extract_text(sample_pdf, groq_client=None)
    print(f"Extracted {len(text)} characters of text.")
    assert len(text) > 0, "Failed to extract text from PDF."
    
    # 3. Mock the AI extraction JSON output
    mocked_extracted_data = {
        "name": "Pratik Jagadale",
        "education": "Bachelor of Computer Science",
        "living_city": "Pune",
        "state": "Maharashtra",
        "total_experience": 4,
        "skills": ["Angular", "TypeScript", "React", "JavaScript", "HTML", "CSS"],
        "age": None,
        "domain": "Frontend Development",
        "number": "+91 9730770409",
        "email": "pratikjagadale@example.com",
        "designation": "Frontend Developer"
    }
    print("Mocking Groq AI extraction output...")
    
    # 4. Classify & Post-process
    fresher, junior, senior = classify_experience(mocked_extracted_data["total_experience"])
    domain = standardize_domain(mocked_extracted_data["domain"])
    
    mocked_extracted_data["fresher"] = fresher
    mocked_extracted_data["junior"] = junior
    mocked_extracted_data["senior"] = senior
    mocked_extracted_data["domain"] = domain
    
    print(f"Classifications calculated: Fresher={fresher}, Junior={junior}, Senior={senior}")
    print(f"Standardized Domain: {domain}")
    
    assert fresher == "No" and junior == "No" and senior == "Yes", "Experience classification rules failed."
    assert domain == "Frontend Development", "Domain standardization failed."

    # 5. Duplicate Detection
    detector = DuplicateDetector()
    
    # Check first submission
    is_dup, reason = detector.check_duplicate(text, mocked_extracted_data["email"], mocked_extracted_data["number"])
    print(f"Check 1: is_duplicate={is_dup}, reason={reason}")
    assert not is_dup, "First check wrongly flagged as duplicate."
    
    # Save first submission to main database
    save_candidates_to_excel([mocked_extracted_data], db_file, append=False)
    print(f"Saved primary candidate details to {db_file}")
    
    # Verify file was written and columns align
    df_db = load_existing_database(db_file)
    assert not df_db.empty, "Failed to load database back from excel."
    assert list(df_db.columns) == [
        "Name", "Education", "Living City", "State", "Total Experience", 
        "Skills", "Age", "Domain", "Number", "Designation", 
        "Fresher", "Junior", "Senior"
    ], "Columns do not match PRD schema."
    print("Excel schema columns verified successfully.")

    # Check second submission (with same contact details but different file hash or same hash)
    is_dup_2, reason_2 = detector.check_duplicate(text, mocked_extracted_data["email"], mocked_extracted_data["number"])
    print(f"Check 2: is_duplicate={is_dup_2}, reason={reason_2}")
    assert is_dup_2, "Second identical submission was not flagged as duplicate."
    
    # Log duplicate
    dup_record = {
        "name": mocked_extracted_data["name"],
        "number": mocked_extracted_data["number"],
        "email": mocked_extracted_data["email"],
        "reason": reason_2
    }
    save_duplicates_to_excel([dup_record], dup_file, append=False)
    print(f"Logged duplicate details to {dup_file}")
    
    # Check preloading functionality
    new_detector = DuplicateDetector()
    new_detector.preload_existing_records(df_db)
    # Check duplicate on preloaded detector (phone match)
    is_dup_preload, reason_preload = new_detector.check_duplicate("Different Text", "different_email@example.com", mocked_extracted_data["number"])
    print(f"Preload Check (different file/email, same phone): is_duplicate={is_dup_preload}, reason={reason_preload}")
    assert is_dup_preload, "Preloaded candidate record did not trigger duplicate warning."
    
    # 6. Save mock error log
    err_record = {
        "filename": "broken_doc.pdf",
        "error_message": "Invalid PDF format structure.",
    }
    save_errors_to_excel([err_record], err_file, append=False)
    print(f"Logged mock error details to {err_file}")
    
    print("All mock pipeline tests completed successfully! Clean pipeline.")

if __name__ == "__main__":
    test_pipeline()
