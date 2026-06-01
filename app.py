import os
import tempfile
import shutil
import pandas as pd
import streamlit as st
from datetime import datetime
from dotenv import load_dotenv
from groq import Groq

# Import project modules
from src.parser.factory import extract_text
from src.extractor.resume_extractor import ResumeExtractor
from src.classifier.classifier import classify_experience, standardize_domain
from src.duplicate_detector.duplicate_detector import DuplicateDetector
from src.excel_generator.excel_generator import (
    load_existing_database,
    save_candidates_to_excel,
    save_duplicates_to_excel,
    save_errors_to_excel
)
from src.utils.file_handler import extract_zip, save_uploaded_file

# Set up environment variables
load_dotenv()

# App configuration
st.set_page_config(
    page_title="AI Resume-to-Database Automation",
    layout="wide"
)

# App Title & Subtitle
st.title("AI Resume-to-Database Automation System")
st.markdown(
    "Automate the manual process of reading candidate resumes, extracting key details, "
    "categorizing experience levels, normalizing skills, mapping domains, and populating your Excel database."
)
st.markdown("---")

# Setup Sidebar
st.sidebar.header("Settings & API Config")

# Groq API Key input
env_api_key = os.getenv("GROQ_API_KEY")
api_key_status = "Set (from .env)" if env_api_key else "Missing"

st.sidebar.markdown(f"**Default API Key:** {api_key_status}")
user_api_key = st.sidebar.text_input(
    "Custom Groq API Key:",
    type="password",
    placeholder="gsk_...",
    help="Provide an API key if not defined in the environment variables."
)

api_key = user_api_key if user_api_key else env_api_key

# Options
st.sidebar.subheader("Processing Configuration")
write_mode = st.sidebar.radio(
    "Database Write Mode:",
    options=["Append to existing", "Start Fresh / Overwrite"],
    index=0,
    help="Append will add new candidates to the existing database. Start Fresh will reset it."
)
append_mode = (write_mode == "Append to existing")

# File Upload Section
st.subheader("1. Upload Resumes")
uploaded_files = st.file_uploader(
    "Choose PDF, DOCX, ZIP, or Image files",
    type=["pdf", "docx", "zip", "jpg", "jpeg", "png"],
    accept_multiple_files=True
)

if uploaded_files:
    num_files = len(uploaded_files)
    st.info(f"{num_files} file(s) selected for processing.")
    
    # Easter egg (Hidden in console)
    if any("ishan" in f.name.lower() or "170906" in f.name for f in uploaded_files):
        print("Call the creator - Code word: 17/09/06 Resume")
    
    # Process Button
    process_btn = st.button("Process Resumes", type="primary")
    
    if process_btn:
        if not api_key:
            st.error("Error: Groq API Key is required. Please set it in .env or enter it in the sidebar.")
        else:
            # Initialize temp directories
            temp_dir = tempfile.mkdtemp(prefix="resume_parse_")
            extract_dir = os.path.join(temp_dir, "extracted")
            os.makedirs(extract_dir, exist_ok=True)
            
            # Setup output paths
            outputs_dir = os.path.join(os.getcwd(), "outputs")
            os.makedirs(outputs_dir, exist_ok=True)
            
            db_path = os.path.join(outputs_dir, "Candidate_Database.xlsx")
            duplicates_path = os.path.join(outputs_dir, "duplicates_report.xlsx")
            errors_path = os.path.join(outputs_dir, "error_report.xlsx")
            
            # Status messaging
            status_text = st.empty()
            progress_bar = st.progress(0.0)
            
            # Save and parse uploaded files
            files_to_process = []
            
            status_text.text("Saving uploaded files to temporary directory...")
            for uf in uploaded_files:
                ext = os.path.splitext(uf.name)[1].lower()
                dest_path = save_uploaded_file(uf, temp_dir)
                
                if ext == ".zip":
                    extracted = extract_zip(dest_path, extract_dir)
                    files_to_process.extend(extracted)
                else:
                    files_to_process.append(dest_path)
            
            total_files = len(files_to_process)
            status_text.text(f"Found {total_files} resume files to process.")
            
            if total_files == 0:
                st.warning("No processable files found (PDF, DOCX, JPG, PNG).")
                shutil.rmtree(temp_dir)
            else:
                # Initialize engines
                groq_client = Groq(api_key=api_key)
                extractor = ResumeExtractor(api_key=api_key)
                detector = DuplicateDetector()
                
                # Preload duplicates from existing database if in append mode
                if append_mode and os.path.exists(db_path):
                    status_text.text("Preloading existing candidate records to prevent duplicates...")
                    try:
                        existing_df = load_existing_database(db_path)
                        detector.preload_existing_records(existing_df)
                    except Exception as e:
                        st.warning(f"Could not load existing database for duplication checking: {e}")
                
                processed_candidates = []
                duplicates_log = []
                errors_log = []
                
                # Execution loop
                for i, file_path in enumerate(files_to_process):
                    filename = os.path.basename(file_path)
                    status_text.text(f"[{i+1}/{total_files}] Processing: {filename}...")
                    
                    try:
                        # Extract text
                        text = extract_text(file_path, groq_client=groq_client)
                        if not text or not text.strip():
                            raise ValueError("Extracted text is empty or invalid.")
                        
                        # AI Details Extraction
                        extracted_data = extractor.extract_details(text)
                        
                        # Check duplicate
                        is_dup, reason = detector.check_duplicate(
                            file_text=text,
                            email=extracted_data.get("email"),
                            phone=extracted_data.get("number")
                        )
                        
                        if is_dup:
                            duplicates_log.append({
                                "name": extracted_data.get("name") or "Unknown",
                                "number": extracted_data.get("number") or "",
                                "email": extracted_data.get("email") or "",
                                "reason": reason
                            })
                            continue
                        
                        # Post-process: Classifications
                        fresher, junior, senior = classify_experience(extracted_data.get("total_experience"))
                        domain = standardize_domain(extracted_data.get("domain"))
                        
                        extracted_data["fresher"] = fresher
                        extracted_data["junior"] = junior
                        extracted_data["senior"] = senior
                        extracted_data["domain"] = domain
                        
                        processed_candidates.append(extracted_data)
                        
                    except Exception as e:
                        errors_log.append({
                            "filename": filename,
                            "error_message": str(e),
                            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        })
                    
                    # Update progress bar
                    progress_bar.progress((i + 1) / total_files)
                
                status_text.text("Finalizing Excel database and reports...")
                
                # Write results to Excel sheets
                df_db = None
                df_dup = None
                df_err = None
                
                if processed_candidates:
                    df_db = save_candidates_to_excel(processed_candidates, db_path, append=append_mode)
                if duplicates_log:
                    df_dup = save_duplicates_to_excel(duplicates_log, duplicates_path, append=append_mode)
                if errors_log:
                    df_err = save_errors_to_excel(errors_log, errors_path, append=append_mode)
                
                # Keep history backup
                timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
                history_dir = os.path.join(outputs_dir, "history", timestamp_str)
                os.makedirs(history_dir, exist_ok=True)
                if os.path.exists(db_path):
                    shutil.copy2(db_path, os.path.join(history_dir, "Candidate_Database.xlsx"))
                if os.path.exists(duplicates_path):
                    shutil.copy2(duplicates_path, os.path.join(history_dir, "duplicates_report.xlsx"))
                if os.path.exists(errors_path):
                    shutil.copy2(errors_path, os.path.join(history_dir, "error_report.xlsx"))
                
                # Clean up temp files
                shutil.rmtree(temp_dir)
                
                # Process complete summary
                status_text.text("Processing Complete!")
                st.success("Batch run finished successfully!")
                
                # Metrics Display
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Total Resumes Processed", total_files)
                with col2:
                    st.metric("New Records Generated", len(processed_candidates))
                with col3:
                    st.metric("Duplicates Found", len(duplicates_log))
                with col4:
                    st.metric("Errors Encountered", len(errors_log))
                
                # Download and View Section
                st.markdown("### 2. Output and Reports")
                dl_col1, dl_col2, dl_col3 = st.columns(3)
                
                # Main Database Download
                with dl_col1:
                    if os.path.exists(db_path):
                        with open(db_path, "rb") as f:
                            st.download_button(
                                label="Download Master Database",
                                data=f,
                                file_name="Candidate_Database.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                type="primary"
                            )
                    else:
                        st.info("No candidates added to database.")
                
                # Duplicates Download
                with dl_col2:
                    if os.path.exists(duplicates_path):
                        with open(duplicates_path, "rb") as f:
                            st.download_button(
                                label="Download Duplicate Report",
                                data=f,
                                file_name="duplicates_report.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                            )
                    else:
                        st.info("No duplicates report available.")
                        
                # Errors Download
                with dl_col3:
                    if os.path.exists(errors_path):
                        with open(errors_path, "rb") as f:
                            st.download_button(
                                label="Download Error Report",
                                data=f,
                                file_name="error_report.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                            )
                    else:
                        st.info("No errors report available.")
                
                # Data Preview
                if df_db is not None and not df_db.empty:
                    with st.expander("View Database Preview (Last 10 Records)", expanded=True):
                        st.dataframe(df_db.tail(10), use_container_width=True)
                elif os.path.exists(db_path):
                    with st.expander("View Database Preview", expanded=True):
                        df_preview = load_existing_database(db_path)
                        st.dataframe(df_preview.tail(10), use_container_width=True)
else:
    st.info("Please upload files above to begin.")

# --- History Section ---
st.markdown("---")

col_hist1, col_hist2 = st.columns([0.8, 0.2])
with col_hist1:
    st.subheader("Run History")
with col_hist2:
    if st.button("Clear History"):
        history_base_dir = os.path.join(os.getcwd(), "outputs", "history")
        if os.path.exists(history_base_dir):
            for run_dir in os.listdir(history_base_dir):
                run_path = os.path.join(history_base_dir, run_dir)
                if os.path.isdir(run_path):
                    shutil.rmtree(run_path)
            st.rerun()

history_base_dir = os.path.join(os.getcwd(), "outputs", "history")
if os.path.exists(history_base_dir):
    history_runs = [d for d in os.listdir(history_base_dir) if os.path.isdir(os.path.join(history_base_dir, d))]
    history_runs = sorted(history_runs, reverse=True)
    if history_runs:
        for run in history_runs:
            run_path = os.path.join(history_base_dir, run)
            if os.path.isdir(run_path):
                with st.expander(f"Run: {run}"):
                    dl_col1, dl_col2, dl_col3 = st.columns(3)
                    # Master DB
                    db_file = os.path.join(run_path, "Candidate_Database.xlsx")
                    if os.path.exists(db_file):
                        with open(db_file, "rb") as f:
                            dl_col1.download_button(
                                label="Download Master Database",
                                data=f,
                                file_name=f"Candidate_Database_{run}.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                key=f"db_{run}"
                            )
                    # Duplicates
                    dup_file = os.path.join(run_path, "duplicates_report.xlsx")
                    if os.path.exists(dup_file):
                        with open(dup_file, "rb") as f:
                            dl_col2.download_button(
                                label="Download Duplicate Report",
                                data=f,
                                file_name=f"duplicates_report_{run}.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                key=f"dup_{run}"
                            )
                    # Errors
                    err_file = os.path.join(run_path, "error_report.xlsx")
                    if os.path.exists(err_file):
                        with open(err_file, "rb") as f:
                            dl_col3.download_button(
                                label="Download Error Report",
                                data=f,
                                file_name=f"error_report_{run}.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                key=f"err_{run}"
                            )
    else:
        st.info("No run history available yet.")
else:
    st.info("No run history available yet.")
