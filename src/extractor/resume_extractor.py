import json
from typing import Dict, Any, Optional
from groq import Groq

class ResumeExtractor:
    def __init__(self, api_key: str):
        """
        Initializes the ResumeExtractor with the provided Groq API key.
        """
        self.client = Groq(api_key=api_key)
        self.model = "llama-3.3-70b-versatile"

    def extract_details(self, resume_text: str) -> Dict[str, Any]:
        """
        Calls Groq Chat Completion with JSON mode to extract structured details from the resume text.
        """
        if not resume_text or not resume_text.strip():
            raise ValueError("Resume text is empty.")

        system_prompt = (
            "You are an expert recruitment AI assistant. Your task is to extract candidate details "
            "from the provided resume text and return a valid JSON object matching the schema below.\n\n"
            "SCHEMA:\n"
            "{\n"
            "  \"name\": \"Full Name of the candidate (string, or null if not found)\",\n"
            "  \"education\": \"Highest qualification/degree/education (string, or null if not found)\",\n"
            "  \"living_city\": \"Current city where candidate lives (string, or null if not found)\",\n"
            "  \"state\": \"Current state where candidate lives (string, or null if not found)\",\n"
            "  \"total_experience\": \"Total years of professional experience as a number/float. If listed as '4+ years', output 4.0. If fresher, output 0.0. (number, or null if not found)\",\n"
            "  \"skills\": \"A list of standardized and normalized technical skills, tools, and frameworks. Normalize spelling: e.g., 'ReactJS'/'React.js' -> 'React', 'JS'/'Javascript' -> 'JavaScript', 'Angular2+' -> 'Angular', 'TS' -> 'TypeScript'. (array of strings)\",\n"
            "  \"age\": \"Candidate's age (integer, or null if not found)\",\n"
            "  \"domain\": \"The primary professional domain. Classify into one of these: 'Frontend Development', 'Backend Development', 'Full Stack Development', 'Data Science', 'Machine Learning', 'DevOps', 'QA', 'UI/UX', 'ERP', 'Salesforce', 'Cyber Security', 'Cloud Computing', or a highly relevant IT domain. If multiple domains apply, select the most dominant one. (string, or null if not found)\",\n"
            "  \"number\": \"Candidate contact phone number (string, or null if not found)\",\n"
            "  \"email\": \"Candidate email address (string, or null if not found)\",\n"
            "  \"designation\": \"Current or most recent job designation/title (string, or null if not found)\"\n"
            "}\n\n"
            "Rules:\n"
            "1. Output ONLY a valid JSON object. Do not include any other markdown wrapper, comments, or explanations outside the JSON.\n"
            "2. Keep the extraction as accurate to the text as possible.\n"
            "3. Standardize skill names and select the domain carefully based on the extracted skills."
        )

        user_content = f"Extract details from the following resume text:\n\n{resume_text}"

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content}
            ],
            response_format={"type": "json_object"},
            temperature=0.0
        )

        response_text = response.choices[0].message.content
        if not response_text:
            raise RuntimeError("Received empty response from Groq API.")

        # Parse and return JSON
        data = json.loads(response_text)
        return data
