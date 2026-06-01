# AI Resume to Excel Automation Tool

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![CI Workflow](https://github.com/yourusername/your-repo/actions/workflows/ci.yml/badge.svg)](https://github.com/yourusername/your-repo/actions)
A lightweight Streamlit application that automates the manual resume screening and database entry process using the Groq API for lightning-fast AI extraction.

## Features
- **Upload Multiple Resumes**: Supports PDF and ZIP files.
- **AI Extraction**: Automatically extracts Name, Education, Experience, Skills, Domain, and more using Groq's high-speed LLMs.
- **Auto Classification**: Classifies experience (Fresher, Junior, Senior) and infers the primary professional domain.
- **Duplicate Detection**: Identifies exact duplicate resumes and different versions from the same candidate.
- **Excel Export**: Generates a strictly formatted `Candidate_Database.xlsx`, along with duplicate and error reports.

## Prerequisites
- Python 3.9+
- A free Groq API key (get one at [console.groq.com](https://console.groq.com/))

## Setup Instructions
1. Clone or download this repository.
2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Set your Groq API key (optional, can also be entered in the app UI):
   - Rename `.env.example` to `.env`.
   - Edit `.env` and add your `GROQ_API_KEY`.

## Running the Application
```bash
streamlit run app.py
```
The application will open in your default web browser at `http://localhost:8501`.
