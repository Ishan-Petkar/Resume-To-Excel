from typing import Dict, Any, Tuple

def classify_experience(total_experience: Any) -> Tuple[str, str, str]:
    """
    Classifies experience based on total experience in years.
    Returns a tuple of (Fresher, Junior, Senior) as 'Yes' or 'No'.
    Rules:
    - Experience = 0: Fresher='Yes', Junior='No', Senior='No'
    - Experience = 1-3 Years (0 < exp < 4): Fresher='No', Junior='Yes', Senior='No'
    - Experience >= 4 Years: Fresher='No', Junior='No', Senior='Yes'
    """
    if total_experience is None:
        return "No", "No", "No"

    try:
        exp = float(total_experience)
    except (ValueError, TypeError):
        # If experience is a string like "4+ years", "Fresher", etc., try basic parsing
        exp_str = str(total_experience).lower()
        if "fresher" in exp_str or "no experience" in exp_str:
            exp = 0.0
        elif "year" in exp_str:
            # Try to extract the first number in the string
            import re
            match = re.search(r"(\d+(\.\d+)?)", exp_str)
            if match:
                exp = float(match.group(1))
            else:
                return "No", "No", "No"
        else:
            return "No", "No", "No"

    if exp == 0.0:
        return "Yes", "No", "No"
    elif 0.0 < exp < 4.0:
        return "No", "Yes", "No"
    elif exp >= 4.0:
        return "No", "No", "Yes"
    
    return "No", "No", "No"


def standardize_domain(domain: Any) -> str:
    """
    Standardizes domain names to match the expected values in the PRD.
    """
    if not domain or not isinstance(domain, str):
        return "Other"

    domain_clean = domain.strip().lower()

    # Predefined domains from PRD
    valid_domains = {
        "frontend development": "Frontend Development",
        "backend development": "Backend Development",
        "full stack development": "Full Stack Development",
        "data science": "Data Science",
        "machine learning": "Machine Learning",
        "devops": "DevOps",
        "qa": "QA",
        "quality assurance": "QA",
        "ui/ux": "UI/UX",
        "design": "UI/UX",
        "erp": "ERP",
        "salesforce": "Salesforce",
        "cyber security": "Cyber Security",
        "cloud computing": "Cloud Computing"
    }

    # Direct match or substring checks
    for key, val in valid_domains.items():
        if key in domain_clean or domain_clean in key:
            return val

    # Fallback to capitalizing words
    return domain.strip().title()
