import os
import json
from utils import clean_llm_json_response
from cv_ingestion.digest_writing_samples import digest_new_samples, load_digested_samples
from datetime import datetime
from pdf_export import sanitize_filepath
from email_capture_flow import get_nav_links, scrape_pages_for_contact_info, google_linkedin_search,google_find_email_patterns, build_email_from_name,getDomain, build_emails_from_names


class FollowUpGeneratorAgent:
    def __init__(self):
        pass

    def generate_follow_up(self, user_profile: dict, job_summary: dict, llm_callback, extracl="") -> str:

        #username = user_profile["personal_information"]["name"].replace(" ", "_")
        username = user_profile.replace(" ", "_")
        samples_dir = os.path.join("cv_ingestion", "writing_samples", username, "newSamples")

        if os.path.isdir(samples_dir) and os.listdir(samples_dir):
            print(" New writing samples found. Digesting...")
            digest_new_samples(username, llm_callback)

        samples = load_digested_samples(username)
        style_reference = json.dumps(samples, indent=2) if samples else ""

        prompt = f"""
You are a professional writing assistant that creates tailored, humanized follow up emails. 

Reference writing style, tone from:
\"\"\"{style_reference}\"\"\"

Based on:
- User profile: {json.dumps(user_profile, indent=2)}
- Job listing: {json.dumps(job_summary, indent=2)}

IMPORTANT NOTES (These override and/or guide all other instructions): {extracl}

Write a final, polished follow-up email that:
- Contains no placeholder text of any kind
- Sounds professional, specific, and avoids being generic
- Rephrases and integrates information from the supplied listing without directly quoting it
- Reflects the tone and style found in the job description and the company’s culture
- Uses a voice that aligns with the company's mission and values
- Avoids em dashes entirely
- Omits disclaimers or any mention that this is a sample email
- Open with: To The Hiring Team,
- Close with: Thank you,


Return ONLY the full email as plain text.
"""
#lets return as json object

        letter_text = llm_callback(prompt).strip()

        job_id = job_summary.get("job_id")
        if not job_id:
            job_id = datetime.now().strftime("%Y%m%d_%H%M%S")

        letter_text = letter_text.replace("—", ",")
        print(f"LETTER: {letter_text}")

        return letter_text


    def FindEmailTarget(self, agent, company_agent, company_name, company_website, job_summary, llm_callback):
        links = get_nav_links(company_website)
        pages = company_agent.classify_links_for_contact(links, agent.chat)
        html = scrape_pages_for_contact_info(pages,5)
        contact = company_agent.find_hiring_contact_from_pages(html["pages"], agent.chat)
        print(f"CONTACT: {contact}")

        domain = getDomain(company_website, True)
        linkedins = google_linkedin_search(company_name, 10)
        peoples = company_agent.rank_linkedin_candidates(linkedins, agent.chat)
        print(f"PEOPLE: {peoples}")
        emailpatterns = google_find_email_patterns(domain,5,False)
        print(f"PATTERNS {emailpatterns}")
        #target = build_email_from_name(peoples[0]['name'],emailpattern,domain)
        people, emails = build_emails_from_names(peoples, emailpatterns['allpatterns'] ,domain)
        print(f"TARGETS: {emails}")
        return people, emails
