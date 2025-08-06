# cv_generator.py

from utils import clean_llm_json_response, replace_em_dashes_in_obj
import json
import os
from datetime import datetime
from pdf_export import sanitize_filepath
class CVGeneratorAgent:
    def __init__(self):
        pass

    def list_saved_profiles(self, directory="cv_ingestion/parsed_profiles") -> list:
        return [f for f in os.listdir(directory) if f.endswith(".json")]

    def load_profile(self, filename: str, directory="cv_ingestion/parsed_profiles", extracv="") -> dict:
        path = os.path.join(directory, filename)
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def generate_cv(self, user_profile: dict, job_summary: dict, company_profile: dict, llm_callback, extracv="") -> dict:
        prompt = f"""
You are a professional career assistant generating job-specific resumes.

Given the following:
- User profile: {json.dumps(user_profile, indent=2)}
- Job description: {json.dumps(job_summary, indent=2)}
- Company profile: {json.dumps(company_profile, indent=2)}

Generate a tailored resume in structured JSON format with the following sections:
- header (user name, email, phone number, date in format 5/21/2025)
- short paragraph summary of user's experience
- education (Degree, Field, Institution)
- work_experience (list of entries with position, dates, company, tailored responsibilities)
- projects (optional)
- exhibitions (optional)
- publications (optional)

Tone should match the job and company profile. Optimize for clarity, relevance, and ATS compatibility.
Include all relevant work experience from the user's profile. Do not omit entries unless explicitly irrelevant.
Include specific relevant keywords from the job description and user experience within the responsibilities text.
- Do not include disclaimers or mention that this is a sample.

{extracv}
Respond ONLY with valid JSON.
"""
        
        response = llm_callback(prompt)
        cv_json = clean_llm_json_response(response)
        cv_json = replace_em_dashes_in_obj(cv_json)
        # Save CV JSON to cv_output/{job_id}.json
        job_id = job_summary.get("job_id")
        
        if not job_id:
            job_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        job_id= sanitize_filepath(job_id)
        os.makedirs("cv_output", exist_ok=True)
        with open(f"cv_output/{job_id}.json", "w", encoding="utf-8") as f:
            json.dump(cv_json, f, indent=2)

        return cv_json