import os
from datetime import datetime
import pandas as pd
from typing import List, Dict, Any

# Target columns for main candidate database
DATABASE_COLUMNS = [
    "Name", "Education", "Living City", "State", "Total Experience", 
    "Skills", "Age", "Domain", "Number", "Designation", 
    "Fresher", "Junior", "Senior"
]

# Columns for duplicates report
DUPLICATE_COLUMNS = [
    "Candidate Name", "Phone", "Email", "Duplicate Reason"
]

# Columns for error report
ERROR_COLUMNS = [
    "Filename", "Error Message", "Timestamp"
]

def load_existing_database(file_path: str) -> pd.DataFrame:
    """
    Loads existing records from Candidate_Database.xlsx if it exists.
    Returns an empty DataFrame with target columns if file does not exist.
    """
    if os.path.exists(file_path):
        try:
            df = pd.read_excel(file_path)
            # Reindex to ensure exact column alignment and order
            df = df.reindex(columns=DATABASE_COLUMNS)
            return df
        except Exception as e:
            print(f"Error reading existing Excel file {file_path}: {e}")
    
    return pd.DataFrame(columns=DATABASE_COLUMNS)

def save_candidates_to_excel(candidates: List[Dict[str, Any]], file_path: str, append: bool = True) -> pd.DataFrame:
    """
    Saves the list of parsed candidates to the database Excel file.
    """
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    
    # Standardize field names to match target columns
    records = []
    for cand in candidates:
        # standardizing list of skills to comma separated string
        skills_raw = cand.get("skills", [])
        if isinstance(skills_raw, list):
            skills_str = ", ".join(skills_raw)
        else:
            skills_str = str(skills_raw) if skills_raw else ""

        record = {
            "Name": cand.get("name"),
            "Education": cand.get("education"),
            "Living City": cand.get("living_city"),
            "State": cand.get("state"),
            "Total Experience": cand.get("total_experience"),
            "Skills": skills_str,
            "Age": cand.get("age"),
            "Domain": cand.get("domain"),
            "Number": cand.get("number"),
            "Designation": cand.get("designation"),
            "Fresher": cand.get("fresher", "No"),
            "Junior": cand.get("junior", "No"),
            "Senior": cand.get("senior", "No")
        }
        records.append(record)

    new_df = pd.DataFrame(records, columns=DATABASE_COLUMNS)

    if append and os.path.exists(file_path):
        existing_df = load_existing_database(file_path)
        final_df = pd.concat([existing_df, new_df], ignore_index=True)
    else:
        final_df = new_df

    # Drop fully empty rows if any
    final_df.dropna(how='all', inplace=True)
    
    # Save using openpyxl engine
    final_df.to_excel(file_path, index=False, engine='openpyxl')
    return final_df

def save_duplicates_to_excel(duplicates: List[Dict[str, Any]], file_path: str, append: bool = True) -> pd.DataFrame:
    """
    Saves duplicate logs to duplicates_report.xlsx.
    """
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    
    records = []
    for dup in duplicates:
        record = {
            "Candidate Name": dup.get("name") or dup.get("candidate_name") or "Unknown",
            "Phone": dup.get("number") or dup.get("phone") or "",
            "Email": dup.get("email") or "",
            "Duplicate Reason": dup.get("reason") or ""
        }
        records.append(record)

    new_df = pd.DataFrame(records, columns=DUPLICATE_COLUMNS)

    if append and os.path.exists(file_path):
        try:
            existing_df = pd.read_excel(file_path).reindex(columns=DUPLICATE_COLUMNS)
            final_df = pd.concat([existing_df, new_df], ignore_index=True)
        except Exception:
            final_df = new_df
    else:
        final_df = new_df

    final_df.to_excel(file_path, index=False, engine='openpyxl')
    return final_df

def save_errors_to_excel(errors: List[Dict[str, Any]], file_path: str, append: bool = True) -> pd.DataFrame:
    """
    Saves execution errors to error_report.xlsx.
    """
    os.makedirs(os.path.dirname(file_path), exist_ok=True)

    records = []
    for err in errors:
        timestamp = err.get("timestamp") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        record = {
            "Filename": err.get("filename") or "Unknown",
            "Error Message": err.get("error_message") or err.get("message") or "",
            "Timestamp": timestamp
        }
        records.append(record)

    new_df = pd.DataFrame(records, columns=ERROR_COLUMNS)

    if append and os.path.exists(file_path):
        try:
            existing_df = pd.read_excel(file_path).reindex(columns=ERROR_COLUMNS)
            final_df = pd.concat([existing_df, new_df], ignore_index=True)
        except Exception:
            final_df = new_df
    else:
        final_df = new_df

    final_df.to_excel(file_path, index=False, engine='openpyxl')
    return final_df
