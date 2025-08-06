```markdown
# Jobberwacky – Automated Job Application Assistant 🤖📄

Jobberwacky is an LLM-powered tool that automates the job application process by analyzing job listings, generating tailored resumes and cover letters, finding hiring contacts, prefilling forms, and orchestrating follow up emails by discovering contacts, composing, and drafting emails to your gmail..

## DISCOLSURE:

This is a rough partially vibe coded mess. I have no intention of cleaning it up, as it is serving it's purpose for me already. Some parts may already be broken ;P

---

## Features

- Analyze job listings and extract responsibilities, skills, and company data
- Generate ATS-friendly resumes and cover letters from your own profile and writing samples
- Identify and rank likely hiring contacts
- Automatically fill job application forms using Selenium
- Export PDFs for resumes and cover letters
- DuckDuckGo-powered web scraping for company intel and contact info
- Generate follow up emails to potential hiring managers and dump them into your gmail drafts

---

## 🛠 Requirements

- Python 3.8+
- Chrome browser
- ChromeDriver (automatically managed via `webdriver_manager`)
- Environment file (`.env`) with your API keys and secrets

Install dependencies:

```bash
pip install -r requirements.txt
```

---

## ⚙️ Configuration

Edit `jobberwacky-main/config.py` to set your basic info and API settings:

```python
NAME = "Your Full Name"
EMAIL = "you@example.com"
PHONE = "123-456-7890"

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")  # set this in your .env file
MODEL_NAME = os.getenv("MODEL_NAME", "gpt-4.1")
```

Also ensure your `.env` file (not committed to the repo) contains:
```
OPENAI_API_KEY=your-key-here
G_CLIENT_SECRET=your-google-oauth-secret-if-used
```

---

## ✍️ Writing Samples & CVs

Writing samples are used to personalize the tone and style of generated letters and emails. Here's how to add and process them:

### 📝 Writing Samples

1. Place raw writing samples in this folder structure:
```
cv_ingestion/writing_samples/<your_username>/newSamples/
```

Example:
```
cv_ingestion/writing_samples/Jane_Doe/newSamples/sample1.txt
```

2. When running the generator (`generate_cover_letter`, `generate_follow_up`, etc.), the tool will:
   - Detect and digest new samples
   - Store them in a processed format for reuse

### 📄 CV Profiles

CVs should go in:
```
cv_ingestion/newCVs/
```

These can be parsed to create a master profile of all potential CV info that wil lbe drawn upon dependent upon the job listing.
```

---

## 📁 Output Folders

- `cover_output/` — JSON files containing generated cover letters
- `cv_output/` — JSON files of generated resumes
- `response_data/` — Raw job listing analysis
- `form_metadata/` — Parsed job application form fields

You can use the exported data to generate PDFs using the built-in exporter.

---

## 🧪 Usage



---

## 🧠 Notes

- This tool scrapes and analyzes live websites. Use responsibly.
- Ensure you comply with the terms of service for OpenAI, DuckDuckGo, LinkedIn, and any target sites.
- API usage may incur costs depending on your provider and volume.

---

## 📄 License

This project is licensed under the [GNU General Public License v3.0](https://www.gnu.org/licenses/gpl-3.0.html).
