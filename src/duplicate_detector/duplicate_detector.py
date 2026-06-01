import hashlib
import re
from typing import Set, Tuple, Optional, Dict

class DuplicateDetector:
    def __init__(self):
        """
        Initializes registry for processed files and candidates.
        """
        self.seen_file_hashes: Set[str] = set()
        self.seen_emails: Set[str] = set()
        self.seen_phones: Set[str] = set()

    def _normalize_phone(self, phone: Optional[str]) -> str:
        """
        Standardizes phone numbers by removing non-digits, country code symbols, etc.
        """
        if not phone:
            return ""
        # Remove all non-digits except +
        cleaned = re.sub(r"[^\d+]", "", str(phone))
        # Remove country code prefix if it starts with +91 (e.g. +91 9730770409 -> 9730770409)
        if cleaned.startswith("+91"):
            cleaned = cleaned[3:]
        elif cleaned.startswith("91") and len(cleaned) > 10:
            cleaned = cleaned[2:]
        return cleaned

    def _normalize_email(self, email: Optional[str]) -> str:
        """
        Normalizes email to lowercase and strips whitespaces.
        """
        if not email:
            return ""
        return str(email).strip().lower()

    def calculate_text_hash(self, text: str) -> str:
        """
        Calculates MD5 hash of the normalized resume text.
        """
        normalized_text = "".join(text.split()).lower()
        return hashlib.md5(normalized_text.encode("utf-8")).hexdigest()

    def preload_existing_records(self, df_records) -> None:
        """
        Preloads emails and phone numbers from existing database records to prevent duplicate entries
        across separate processing batches.
        """
        if df_records is None or df_records.empty:
            return

        # Preload emails
        # Note: the column name in excel might vary or matches 'Number' / 'email'.
        # Let's see: the PRD columns are: Name, Education, Living City, State, Total Experience, Skills, Age, Domain, Number, Designation, Fresher, Junior, Senior.
        # Wait, the main database columns don't have Email! 
        # Wait, is 'Email' in the database columns?
        # Let's check the database columns in PRD.txt and Master Prompt.txt.
        # "Name", "Education", "Living City", "State", "Total Experience", "Skills", "Age", "Domain", "Number", "Designation", "Fresher", "Junior", "Senior".
        # Ah, 'Email' is NOT in the final database columns!
        # But wait! 'Number' is the contact number (Phone).
        # We can extract and load phone numbers.
        # What about email? If the main database doesn't store email, we can't preload emails from it. But we can preload phone numbers ('Number' column).
        # And within the current batch processing, we can track both email and phone number.
        if "Number" in df_records.columns:
            for phone in df_records["Number"].dropna():
                normalized = self._normalize_phone(str(phone))
                if normalized:
                    self.seen_phones.add(normalized)

    def check_duplicate(self, file_text: str, email: Optional[str], phone: Optional[str]) -> Tuple[bool, Optional[str]]:
        """
        Checks if the resume is a duplicate.
        Returns:
            (is_duplicate: bool, reason: str)
        """
        file_hash = self.calculate_text_hash(file_text)
        norm_email = self._normalize_email(email)
        norm_phone = self._normalize_phone(phone)

        # Check 1: Exact duplicate file content
        if file_hash in self.seen_file_hashes:
            return True, "Exact duplicate resume file content detected."

        # Check 2: Existing candidate details (email matches)
        if norm_email and norm_email in self.seen_emails:
            return True, f"Duplicate candidate details: email '{email}' already exists."

        # Check 3: Existing candidate details (phone number matches)
        if norm_phone and norm_phone in self.seen_phones:
            return True, f"Duplicate candidate details: phone number '{phone}' already exists."

        # If not duplicate, add to registry
        self.seen_file_hashes.add(file_hash)
        if norm_email:
            self.seen_emails.add(norm_email)
        if norm_phone:
            self.seen_phones.add(norm_phone)

        return False, None
