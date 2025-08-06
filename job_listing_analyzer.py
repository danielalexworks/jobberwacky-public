import os
import json
import re
from datetime import datetime
from bs4 import BeautifulSoup
from selenium_utils import get_chrome_html, get_chrome_html_only
from utils import clean_llm_json_response  # use your existing cleaner
from app import db
from app.models import JobListing



class JobListingAnalyzerAgent:
    def __init__(self):
        pass

    def generate_job_id(self, company, title):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")

        def sanitize(text):
            text = text.lower().replace(' ', '_')
            text = re.sub(r'[^a-z0-9_]', '', text)  # Keep only lowercase letters, digits, and underscores
            return text[:10]

        company = sanitize(company or "unknown")
        title = sanitize(title or "unknown")

        return f"{company}-{title}-{ts}"

    def extract_text(self, url: str):
        print("extracting text...")
        #html = get_stealth_html(url, headless=True)
        html = get_chrome_html_only(url)
        soup = BeautifulSoup(html, 'html.parser')

        # Remove scripts/styles for clean job description
        for tag in soup(['script', 'style']):
            tag.decompose()
        job_text = soup.get_text(separator=' ', strip=True)

        print(f"job_text: {job_text}")
        return job_text

   
    def get_form_fields(self, url):
        print("getting form fields...")
        html = get_chrome_html_only(url)

        # Dump HTML for debugging if needed
        with open("debug_form_page.html", "w", encoding="utf-8") as f:
            f.write(html)

        soup = BeautifulSoup(html, 'html.parser')

        # Remove scripts/styles for clean job description
        for tag in soup(['script', 'style']):
            tag.decompose()
        job_text = soup.get_text(separator=' ', strip=True)

        # Extract fields directly from page
        form_fields = []
        for tag in soup.find_all(['input', 'textarea', 'select']):
            if not tag.get("name") and not tag.get("id"):
                continue

            input_type = tag.get("type", tag.name)
            placeholder = tag.get("placeholder", "")
            label = ""

            if "id" in tag.attrs:
                label_tag = soup.find("label", {"for": tag["id"]})
                field_id = tag.get("id")
                if label_tag:
                    label = label_tag.get_text(strip=True)

            if not label:
                label = tag.get("aria-label") or placeholder

            label_lower = label.lower() if label else ""
            if any(x in label_lower for x in ["search", "newsletter", "subscribe"]):
                continue

            form_fields.append({
                "label": label,
                "id" :field_id,
                "type": input_type,
                "name": tag.get("name"),
                "placeholder": placeholder
            })

        print(f"FORM FIELDS {form_fields}")
        return job_text, form_fields

    def extract_text_and_form(self, url: str):
        #html = get_rendered_html(url, wait_for_selector="input[name='first_name']", wait_time=20)
        #html = get_stealth_html(url, headless=False)
        html = get_chrome_html(url)

        # Dump HTML for debugging if needed
        with open("debug_form_page.html", "w", encoding="utf-8") as f:
            f.write(html)

        soup = BeautifulSoup(html, 'html.parser')

        # Remove scripts/styles for clean job description
        for tag in soup(['script', 'style']):
            tag.decompose()
        job_text = soup.get_text(separator=' ', strip=True)

        # Extract fields directly from page
        form_fields = []
        for tag in soup.find_all(['input', 'textarea', 'select']):
            if not tag.get("name") and not tag.get("id"):
                continue

            input_type = tag.get("type", tag.name)
            placeholder = tag.get("placeholder", "")
            label = ""

            if "id" in tag.attrs:
                label_tag = soup.find("label", {"for": tag["id"]})
                field_id = tag.get("id")
                if label_tag:
                    label = label_tag.get_text(strip=True)

            if not label:
                label = tag.get("aria-label") or placeholder

            label_lower = label.lower() if label else ""
            if any(x in label_lower for x in ["search", "newsletter", "subscribe"]):
                continue

            form_fields.append({
                "label": label,
                "id" :field_id,
                "type": input_type,
                "name": tag.get("name"),
                "placeholder": placeholder
            })

        print(f"FORM FIELDS {form_fields}")
        return job_text, form_fields

    def analyze_listing(self, url: str, llm_callback, autoform=True) -> dict:
        #raw_text, form_fields = self.extract_text_and_form(url)
        if autoform:
            form_fields = self.get_form_fields(url)
        else:
            form_fields = None
        raw_text = self.extract_text(url)

        prompt = f"""
You are a job finding assistant synthesizing job listing information to be used in generating job applications.
Given the following raw job listing, extract, summarize and return a JSON object with these fields:
- job_title
- responsibilities (as a list)
- required_skills (as a list)
- qualifications (as a list)
- company_name
- company_website (if available)

Text:
\"\"\"{raw_text}\"\"\"

Respond ONLY with valid JSON.
"""
        response = llm_callback(prompt)
        parsed = clean_llm_json_response(response)
        print(parsed)

        job_id = self.generate_job_id(parsed["company_name"], parsed["job_title"])
        parsed["job_id"] = job_id
        

        if parsed:
            os.makedirs("response_data", exist_ok=True)
            with open(f"response_data/{job_id}.json", "w", encoding="utf-8") as f:
                json.dump(parsed, f, indent=2)

        if form_fields:
            os.makedirs("form_metadata", exist_ok=True)
            with open(f"form_metadata/{job_id}.json", "w", encoding="utf-8") as f:
                json.dump(form_fields, f, indent=2)

        return parsed, form_fields



    def analyze_totally_manual_listing(self, listing: str, llm_callback, autoform=True) -> dict:
        #raw_text, form_fields = self.extract_text_and_form(url)
        if autoform:
            form_fields = self.get_form_fields(url)
        else:
            form_fields = None
        raw_text = listing

        prompt = f"""
You are a job finding assistant synthesizing job listing information to be used in generating job applications.
Given the following raw job listing, extract, summarize and return a JSON object with these fields:
- job_title
- responsibilities (as a list)
- required_skills (as a list)
- qualifications (as a list)
- company_name
- company_website (if available)

Text:
\"\"\"{raw_text}\"\"\"

Respond ONLY with valid JSON.
"""
        response = llm_callback(prompt)
        parsed = clean_llm_json_response(response)
        print(parsed)

        job_id = self.generate_job_id(parsed["company_name"], parsed["job_title"])
        parsed["job_id"] = job_id

        if parsed:
            os.makedirs("response_data", exist_ok=True)
            with open(f"response_data/{job_id}.json", "w", encoding="utf-8") as f:
                json.dump(parsed, f, indent=2)

        if form_fields:
            os.makedirs("form_metadata", exist_ok=True)
            with open(f"form_metadata/{job_id}.json", "w", encoding="utf-8") as f:
                json.dump(form_fields, f, indent=2)

        return parsed, form_fields


    def store_job(self, parsed):
        try:
            job = JobListing(
                job_id=parsed["job_id"],
                job_title=parsed.get("job_title"),
                responsibilities=json.dumps(parsed.get("responsibilities", [])),
                required_skills=json.dumps(parsed.get("required_skills", [])),
                qualifications=json.dumps(parsed.get("qualifications", [])),
                company_name=parsed.get("company_name"),
                company_website=parsed.get("company_website"),
            )
            db.session.add(job)
            db.session.commit()
            return True
        except Exception as e:
            print(f"EXCEPTION:{e}")
            return False

    def getJob(self, id):
        job = JobListing.query.filter_by(job_id=id).first()
        if job:
            print("Found:", job.job_title)
        else:
            print("No job found with that ID.")
