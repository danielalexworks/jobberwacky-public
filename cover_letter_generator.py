import os
import json
from utils import clean_llm_json_response, replace_em_dashes_in_obj
from cv_ingestion.digest_writing_samples import digest_new_samples, load_digested_samples
from datetime import datetime
from pdf_export import sanitize_filepath


class CoverLetterGeneratorAgent:
    def __init__(self):
        pass

    def generate_cover_letter(self, user_profile: dict, job_summary: dict, company_profile: dict, llm_callback, extracl="") -> str:

        username = user_profile["personal_information"]["name"].replace(" ", "_")
        samples_dir = os.path.join("cv_ingestion", "writing_samples", username, "newSamples")

        if os.path.isdir(samples_dir) and os.listdir(samples_dir):
            print("✍️ New writing samples found. Digesting...")
            digest_new_samples(username, llm_callback)

        samples = load_digested_samples(username)
        style_reference = json.dumps(samples, indent=2) if samples else ""

        prompt = f"""
You are a professional writing assistant that creates tailored, ATS-friendly cover letters.

Reference writing style, tone, opening lines, and closing lines from:
\"\"\"{style_reference}\"\"\"

Based on:
- User profile: {json.dumps(user_profile, indent=2)}
- Job listing: {json.dumps(job_summary, indent=2)}
- Company profile: {json.dumps(company_profile, indent=2)}

{extracl}
Write a final polished cover letter that:
- Has no header
- Opens with the phrase: To Hiring Team,
- Does not include any placeholder text
- Sounds professional and not generic
- Matches tone and language from the job description and company culture
- Only uses qualifications that are in the user profile
- Creatively spins existing qulifications to fit the job description
- Integrates key skills and responsibilities from the job post
- Uses a tone aligned with the company's mission
- Highlights relevant projects from user profile
- Starts with a strong hook and ends with a clear call to action
- Use no em dashes
- Do not include disclaimers or mention that this is a sample.
- Closes with Thank You, {username.replace("_", " ")} 


Return ONLY the full letter as plain text.
"""
#lets return as json object

        letter_text = llm_callback(prompt).strip()

        letter_text = letter_text.replace("—", ",")

        job_id = job_summary.get("job_id")
        if not job_id:
            job_id = datetime.now().strftime("%Y%m%d_%H%M%S")

        job_id= sanitize_filepath(job_id)
        os.makedirs("cover_output", exist_ok=True)
        with open(f"cover_output/{job_id}.json", "w", encoding="utf-8") as f:
            json.dump({"cover_letter": letter_text}, f, indent=2)

        return letter_text
