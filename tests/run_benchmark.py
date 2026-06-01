import os
import sys
import random
import time
import argparse
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
from groq import Groq

# Ensure project root is on PATH
sys.path.append(str(Path(__file__).parent.parent))

from src.parser.factory import extract_text
from src.extractor.resume_extractor import ResumeExtractor
from src.classifier.classifier import classify_experience, standardize_domain

# Define fields to evaluate for completeness
EVAL_FIELDS = [
    "name", "education", "living_city", "state", "total_experience",
    "skills", "domain", "number", "email", "designation"
]

def parse_args():
    parser = argparse.ArgumentParser(description="AI Resume-to-Database Benchmarking Tool")
    parser.add_argument(
        "--dir",
        type=str,
        default="data/data/ENGINEERING",
        help="Directory containing resumes to benchmark (default: data/data/ENGINEERING)"
    )
    parser.add_argument(
        "--sample",
        type=int,
        default=10,
        help="Number of resumes to randomly sample for the benchmark (default: 10)"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="outputs/benchmark_report.md",
        help="Path to write the markdown report (default: outputs/benchmark_report.md)"
    )
    return parser.parse_args()

def is_valid_field(val) -> bool:
    """Checks if a field is considered successfully extracted (not null, not empty string, not empty list)."""
    if val is None:
        return False
    if isinstance(val, str) and (val.strip().lower() in ["", "null", "none", "not available", "n/a"]):
        return False
    if isinstance(val, list) and len(val) == 0:
        return False
    return True

def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass
    args = parse_args()
    
    # 1. Load configuration and initialize Groq client
    load_dotenv()
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        print("ERROR: GROQ_API_KEY is not set in environment or .env file.")
        sys.exit(1)
        
    groq_client = Groq(api_key=api_key)
    extractor = ResumeExtractor(api_key=api_key)
    
    # 2. Scan for candidate resume files
    target_dir = Path(args.dir)
    if not target_dir.exists() or not target_dir.is_dir():
        print(f"ERROR: Target directory '{args.dir}' does not exist or is not a directory.")
        sys.exit(1)
        
    supported_extensions = {".pdf", ".docx", ".jpg", ".jpeg", ".png"}
    all_files = [
        f for f in target_dir.iterdir()
        if f.is_file() and f.suffix.lower() in supported_extensions
    ]
    
    total_found = len(all_files)
    print(f"Found {total_found} supported resume files in '{args.dir}'.")
    
    if total_found == 0:
        print("ERROR: No supported files found to process.")
        sys.exit(1)
        
    # Determine sample
    sample_size = min(args.sample, total_found)
    selected_files = random.sample(all_files, sample_size)
    print(f"Randomly selected {sample_size} resumes for benchmarking...")
    
    # 3. Process the sample and record metrics
    results = []
    field_success_counts = {field: 0 for field in EVAL_FIELDS}
    domain_counts = {}
    
    for idx, file_path in enumerate(selected_files):
        filename = file_path.name
        print(f"\n[{idx+1}/{sample_size}] Processing: {filename}...")
        
        metric = {
            "filename": filename,
            "status": "Success",
            "parse_time": 0.0,
            "extract_time": 0.0,
            "total_time": 0.0,
            "text_length": 0,
            "completeness_score": 0.0,
            "error_msg": "",
            "extracted_domain": "",
            "extracted_designation": "",
            "fields": {}
        }
        
        start_time = time.time()
        try:
            # Step A: Text Extraction
            parse_start = time.time()
            text = extract_text(str(file_path), groq_client=groq_client)
            parse_end = time.time()
            
            metric["parse_time"] = parse_end - parse_start
            metric["text_length"] = len(text) if text else 0
            
            if not text or not text.strip():
                raise ValueError("Parsed text is empty.")
                
            # Step B: LLM details extraction
            extract_start = time.time()
            extracted_data = extractor.extract_details(text)
            extract_end = time.time()
            metric["extract_time"] = extract_end - extract_start
            
            # Step C: Classification rules & Standardizations
            fresher, junior, senior = classify_experience(extracted_data.get("total_experience"))
            domain = standardize_domain(extracted_data.get("domain"))
            
            extracted_data["fresher"] = fresher
            extracted_data["junior"] = junior
            extracted_data["senior"] = senior
            extracted_data["domain"] = domain
            
            metric["extracted_domain"] = domain
            metric["extracted_designation"] = extracted_data.get("designation") or "Unknown"
            
            # Step D: Completeness check
            valid_fields = 0
            for field in EVAL_FIELDS:
                val = extracted_data.get(field)
                is_valid = is_valid_field(val)
                metric["fields"][field] = "Success" if is_valid else "Empty/Null"
                if is_valid:
                    valid_fields += 1
                    field_success_counts[field] += 1
            
            metric["completeness_score"] = valid_fields / len(EVAL_FIELDS)
            
            # Keep track of domains
            domain_counts[domain] = domain_counts.get(domain, 0) + 1
            
        except Exception as e:
            metric["status"] = "Fail"
            metric["error_msg"] = str(e)
            print(f"  [ERROR] Error processing {filename}: {e}")
            
        metric["total_time"] = time.time() - start_time
        results.append(metric)
        
        if metric["status"] == "Success":
            print(f"  [OK] Completed in {metric['total_time']:.2f}s | Completeness: {metric['completeness_score']*100:.1f}% | Domain: {metric['extracted_domain']}")
            
    # 4. Compute Aggregate Statistics
    successful_runs = [r for r in results if r["status"] == "Success"]
    num_success = len(successful_runs)
    success_rate = (num_success / sample_size) * 100 if sample_size > 0 else 0.0
    
    avg_parse_time = sum(r["parse_time"] for r in results) / sample_size if sample_size > 0 else 0.0
    avg_extract_time = sum(r["extract_time"] for r in results) / sample_size if sample_size > 0 else 0.0
    avg_total_time = sum(r["total_time"] for r in results) / sample_size if sample_size > 0 else 0.0
    avg_completeness = sum(r["completeness_score"] for r in successful_runs) / num_success if num_success > 0 else 0.0
    
    # 5. Generate Markdown Report
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    report_md = []
    report_md.append(f"# AI Resume Ingestion Pipeline Benchmark Report\n")
    report_md.append(f"**Target Directory:** `{args.dir}`  ")
    report_md.append(f"**Execution Timestamp:** `{timestamp}`  ")
    report_md.append(f"**Model Used:** `llama-3.3-70b-versatile` & `llama-3.2-11b-vision-preview` (OCR)\n")
    
    report_md.append("## 1. Summary Metrics\n")
    report_md.append("| Metric | Value |")
    report_md.append("| --- | --- |")
    report_md.append(f"| **Total Resumes Sampled** | {sample_size} |")
    report_md.append(f"| **Successful Parses** | {num_success} / {sample_size} ({success_rate:.1f}%) |")
    report_md.append(f"| **Avg. Parsing Duration** | {avg_parse_time:.2f} seconds |")
    report_md.append(f"| **Avg. LLM Extraction Duration** | {avg_extract_time:.2f} seconds |")
    report_md.append(f"| **Avg. Total processing Latency** | {avg_total_time:.2f} seconds |")
    report_md.append(f"| **Avg. Schema Completeness Rate** | {avg_completeness * 100:.1f}% |\n")
    
    report_md.append("## 2. Field-Level Extraction Completeness\n")
    report_md.append("Measure of how frequently each field in our schema is successfully extracted from candidates (not empty or null).\n")
    report_md.append("| Field Name | Success Count | Completeness Rate |")
    report_md.append("| --- | --- | --- |")
    for field in EVAL_FIELDS:
        count = field_success_counts[field]
        rate = (count / num_success) * 100 if num_success > 0 else 0.0
        report_md.append(f"| `{field}` | {count} / {num_success} | {rate:.1f}% |")
    report_md.append("")
    
    report_md.append("## 3. Inferred Domain Distribution\n")
    report_md.append("Distribution of classified professional domains across the sampled batch.\n")
    report_md.append("| Classified Domain | Count | Percentage |")
    report_md.append("| --- | --- | --- |")
    for dom, count in sorted(domain_counts.items(), key=lambda x: x[1], reverse=True):
        pct = (count / num_success) * 100 if num_success > 0 else 0.0
        report_md.append(f"| {dom} | {count} | {pct:.1f}% |")
    report_md.append("")
    
    report_md.append("## 4. Detailed Telemetry Log\n")
    report_md.append("| Resume File | Status | Total Time (s) | Completeness | Inferred Domain | Job Designation |")
    report_md.append("| --- | --- | --- | --- | --- | --- |")
    for r in results:
        comp_str = f"{r['completeness_score']*100:.1f}%" if r["status"] == "Success" else "N/A"
        report_md.append(
            f"| {r['filename']} | {r['status']} | {r['total_time']:.2f}s | {comp_str} | {r['extracted_domain']} | {r['extracted_designation']} |"
        )
        
    report_md.append("\n---\n*Report generated automatically by the AI Resume Benchmarking Utility.*")
    
    # Save file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write("\n".join(report_md))
        
    print(f"\nSuccess! Benchmark report written to: {args.output}")
    print("\n--- Summary ---")
    print(f"Total processed: {sample_size}")
    print(f"Success rate: {success_rate:.1f}%")
    print(f"Average latency: {avg_total_time:.2f}s per resume")
    print(f"Average completeness: {avg_completeness*100:.1f}%")

if __name__ == "__main__":
    main()
