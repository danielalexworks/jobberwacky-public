# form_answer_generator.py
from utils import clean_llm_json_response

class FormAnswerGeneratorAgent:
    def __init__(self, chat_func):
        self.chat = chat_func

    def generate_answers(self, form_fields, user_profile, job_summary, company_profile, cv_path, cl_path):
        prompt = f"""
You are a job application assistant.

Given:
- A list of form fields to fill out for a job application
- A JSON resume profile
- A job listing summary
- A company profile

Each form field includes a unique "id", label, type, and placeholder. 
Generate a JSON object mapping each field to an appropriate response. 
Use the resume for name, email, phone. Use inference or placeholders for authorization, demographic info, etc. 
Generate thoughtful responses for long-text answers if any.
If the field is for a file upload, respond ONLY with the path to the corresponding file, without additional text or explanations.

Respond ONLY with a valid JSON object in the format:
{{ "field_id_1": "answer 1", "field_id_2": "answer 2", ... }}

Form Fields:
{form_fields}

User Profile:
{user_profile}

Job Summary:
{job_summary}

Company Profile:
{company_profile}

The resume has been saved as: {cv_path}
The cover letter has been saved as: {cl_path}
Use ONLY these exact paths for file upload fields.

Leave all captcha fields empty.

Respond ONLY with a valid JSON.
"""
        raw_response = self.chat(prompt)
        return clean_llm_json_response(raw_response)

