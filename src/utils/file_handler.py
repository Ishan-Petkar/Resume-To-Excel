import os
import shutil
import zipfile
import tempfile
from pathlib import Path
from typing import List

def extract_zip(zip_path: str, extract_to: str) -> List[str]:
    """Extracts a ZIP file and returns a list of file paths."""
    extracted_files = []
    try:
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(extract_to)
            for root, _, files in os.walk(extract_to):
                for file in files:
                    if not file.startswith('._') and not file.startswith('__MACOSX'):
                        extracted_files.append(os.path.join(root, file))
    except Exception as e:
        print(f"Error extracting ZIP {zip_path}: {e}")
    return extracted_files

def cleanup_dir(directory: str):
    """Removes a directory and all its contents."""
    if os.path.exists(directory):
        shutil.rmtree(directory)

def save_uploaded_file(uploaded_file, dest_dir: str) -> str:
    """Saves a Streamlit uploaded file to a temporary destination."""
    os.makedirs(dest_dir, exist_ok=True)
    dest_path = os.path.join(dest_dir, uploaded_file.name)
    with open(dest_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return dest_path
