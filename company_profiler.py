# company_profiler.py

import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import re
import json
from utils import clean_llm_json_response
from selenium_utils import get_stealth_html, get_chrome_html_only, scrape_pages, extract_text_from_html

from email_capture_flow import get_nav_links




class CompanyProfilerAgent:
    def __init__(self):
        self.common_pages = ["about", "mission", "culture", "team", "company"]

    def get_base_url(self, company_name: str, llm_callback) -> str:
        prompt = f"""
What is the official website for the company named: "{company_name}"? 
Return only the root URL (e.g., https://company.com).
"""
        response = llm_callback(prompt)
        return response.strip().split()[0]

    def extract_insights(self, base_url: str) -> str:
        summaries = []
        for keyword in self.common_pages:
            try:
                page_url = urljoin(base_url, keyword)
                res = requests.get(page_url, timeout=5)
                if res.status_code == 200:
                    soup = BeautifulSoup(res.text, 'html.parser')
                    for tag in soup(['script', 'style']):
                        tag.decompose()
                    text = soup.get_text(separator=' ', strip=True)
                    summaries.append((keyword, text[:3000]))  # Trim length
            except Exception:
                continue
        return "\n\n".join([f"== {k.upper()} ==\n{v}" for k, v in summaries])

    def profile_company(self, company_name: str, company_url: str, llm_callback) -> dict:
       
        raw_info = {"company name": company_name, "company_url":company_url}

        #get links then scrape pages for info
        links = get_nav_links(company_url)
        pages = self.classify_links_for_mission(links, llm_callback)
        urls = [item["url"] for item in pages]
        raw_html = scrape_pages(urls)

        # Remove content inside <script>...</script>
        #html = re.sub(r'<script.*?>.*?</script>', '', raw_html, flags=re.DOTALL|re.IGNORECASE)
        # Remove content inside <head>...</head>
        #html = re.sub(r'<head.*?>.*?</head>', '', html, flags=re.DOTALL|re.IGNORECASE)
        raw_html = extract_text_from_html(raw_html)
        
        prompt = f"""
        You are profiling a company for someone applying for a job there.

        Analyze the following scraped web pages

        Based on this content, return a JSON object with the following fields:
        - "company_mission": A concise summary of the company's mission.
        - "work_culture": Details about the workplace culture or environment.
        - "company_overview": A high-level overview of the company, its industry, and focus.
        - "hiring_contact": A likely name and email of the hiring manager or recruiter, if mentioned.

        Only use information from the input text. If data is unavailable, use null for the value.

        Input content:
        \"\"\"{raw_info}\"\"\"

        Page HTML:
        \"\"\"{raw_html}\"\"\"


        Respond ONLY with a valid JSON object, no explanations.
        """

        response = llm_callback(prompt)
        print("\n📨 Raw LLM Response:\n", repr(response))  # shows even whitespace issues

        try:
            return clean_llm_json_response(response)
        except json.JSONDecodeError as e:
            print("❌ JSON Decode Error")
            print("Cleaned response:\n", cleaned)
            print("Error details:", e)
            raise
    

    def getCompanyURL(self, companyName, jobListing, llm_callback):
        """
        Given a company name and job listing text, uses an LLM to craft a search query,
        runs it on DuckDuckGo, then asks the LLM to pick the most likely official website.
        """
        # 1. Generate a smart search query
        query_prompt = f"""
    You are a helpful assistant that creates precise Google search queries.

    Given the following company name and a detailed job listing, 
    extract any additional keywords from the job listing that would help 
    distinguish this company from others with the same name. 
    Examples of helpful keywords are: industry, city, state, country, 
    unique services, or product names. keep the search query minimal.

    DO NOT include the site: google dork keyword
    DO NOT include the words official, website

    Then compose a concise Google search query that includes:
    - the company name,
    - 2 of the top distinguishing keywords,
    - and a focus on finding the official company website


    Return ONLY the search query string. Do not include explanations.

    Company Name: "{companyName}"

    Job Listing: \"\"\"{jobListing}\"\"\"
    """
        search_query = llm_callback(query_prompt).strip()
        print(f"🔎 Search query: {search_query}")

        # 2. Run DuckDuckGo search
        try:

            #html = get_stealth_html(f"https://html.duckduckgo.com/html?q={search_query}", 10, False)
            html = get_chrome_html_only(f"https://html.duckduckgo.com/html?q={search_query}", 10)

            soup = BeautifulSoup(html, "html.parser")
            
            links = []
            for a in soup.select("li[data-layout='organic']")[:10]:
                href = a.get('href')
                if href:
                    links.append(href)
                print(1)
            print(f"🗂 Top search results: {links}")

            for a in soup.select(".result__a")[:10]:
                href = a.get('href')
                if href:
                    links.append(href)
                print(1)
            print(f"🗂 Top search results: {links}")

        except Exception as e:
            print(f"❌ DuckDuckGo fetch failed: {e}")
            return None

        if not links:
            print("⚠️ No search results found.")
            return None

        # 3. Ask LLM to pick the most likely official site
        select_url_prompt = f"""
    Given these top search result URLs, identify which is most likely 
    to be the official website of "{companyName}". 
    Avoid third party job boards
    Return only the URL as text, no explanations.

    URLs:
    {chr(10).join(links)}
    """
        best_url = llm_callback(select_url_prompt).strip()
        print(f"✅ Selected company URL: {best_url}")

        return best_url


    def classify_links_for_contact(self, nav_links: list, llm_callback) -> list:
        if not nav_links:
            print("⚠️ No nav links provided for classification.")
            return []

        if len(nav_links) > 1:

            links_text_block = "\n".join([f"- Text: \"{link['text']}\", URL: {link['url']}" for link in nav_links])

            prompt = f"""
            You are a helpful assistant. Given this list of navigation links from a company's website, 
            identify which links are most likely to lead to pages about contact information, team members, 
            careers, hiring, or company culture.

            Return ONLY a JSON array of objects, each with "text" and "url" fields, no explanations.

            DO NOT include any social media links.

            Only provide the top 3 most probable pages, or less.

            Example format:
            [
              {{"text": "Team", "url": "https://example.com/team"}},
              {{"text": "Careers", "url": "https://example.com/careers"}}
            ]

            Navigation links to analyze:
            {links_text_block}
            """
            response = llm_callback(prompt)
            print("\n🧭 Raw LLM classification response:\n", repr(response))

            # === local parse override ===
            try:
                if response.strip().startswith("["):
                    return json.loads(response)
                else:
                    return clean_llm_json_response(response)
            except json.JSONDecodeError as e:
                print("❌ JSON Decode Error while parsing LLM response")
                print("Raw response was:\n", response)
                print("Error details:", e)
                return []
        else:
            return nav_links




    def find_hiring_contact_from_pages(self, pages: list, llm_callback) -> str or bool:
        """
        Given a list of dicts like [{"url": "...", "html": "..."}, ...],
        uses the LLM to identify a likely contact person responsible for hiring.
        Returns:
          - a string email address if found (specific or generic),
          - or False if nothing obvious is found.
        """

        if not pages:
            print("⚠️ No pages provided to analyze for hiring contact.")
            return False

        # Build a combined text block
        pages_text_block = "\n\n".join(
            f"== PAGE: {page['url']} ==\n{page['html'][:5000]}"  # limit for token safety
            for page in pages if page.get("html")
        )

        prompt = f"""
    You are a helpful assistant reviewing multiple web pages from a company's website.

    Your goal is to find:
    1. The name and/or email address of a person responsible for hiring (like a recruiter, talent manager, head of people, or HR).
    2. If you cannot find that, provide a generic email for contacting the company (like info@company.com or contact@company.com).
    3. If you cannot find anything at all, return the word False.

    Return ONLY a single email address string. If it's for a specific person, that's preferred. 
    If only a generic email exists, return that. If no emails are found, return False.

    Content to analyze:
    \"\"\"{pages_text_block}\"\"\"
    """

        response = llm_callback(prompt)
        clean_resp = response.strip()
        #print(f"\n🔍 LLM hiring contact result: {clean_resp}")

        # Simple interpretation
        if clean_resp.lower() == "false":
            return False
        return clean_resp  # assume it's an email string


    def rank_linkedin_candidates(self, linkedin_profiles: list, llm_callback) -> dict:
        """
        Given a list of LinkedIn profile dicts from google_linkedin_search,
        sends them to the LLM to identify the most likely hiring contact.

        Returns a dict like:
        {
            "name": "...",
            "title": "...",
            "link": "...",
            "confidence": 0.92
        }
        """
        if not linkedin_profiles:
            print("⚠️ No LinkedIn profiles provided for ranking.")
            return {}

        profiles_text_block = json.dumps(linkedin_profiles, indent=2)
        #print(profiles_text_block)
        prompt = f"""
        You are an expert assistant helping someone identify the most likely hiring contact at a company.

        Given the following list of LinkedIn profiles, pick up to 4 people that are most likely responsible for hiring 
        (for example a recruiter, head of people, HR manager, or talent acquisition lead).

        Return your response as a JSON object with these exact fields:
        - "name": The person's full name
        - "title": Their title
        - "link": Their LinkedIn profile URL
        - "confidence": A float between 0 and 1 indicating how confident you are in this choice.

        If you cannot make a clear choice, return the CEO or Founder, if available, or your your next best guess

        Profiles to analyze:
        {profiles_text_block}
        """

        response = llm_callback(prompt)
        clean_resp = response.strip()
        #print(f"\n🧭 LLM ranking response:\n{clean_resp}")

        try:
            result = json.loads(clean_resp)
            return result
        except json.JSONDecodeError as e:
            print("❌ JSON decode error while parsing LLM response.")
            print("Raw response was:\n", clean_resp)
            print("Error details:", e)
            return {
                "name": None,
                "title": None,
                "link": None,
                "confidence": 0.0
            }



    def classify_links_for_mission(self, nav_links: list, llm_callback) -> list:
        if not nav_links:
            print("⚠️ No nav links provided for classification.")
            return []

        if len(nav_links) > 1:

            links_text_block = "\n".join([f"- Text: \"{link['text']}\", URL: {link['url']}" for link in nav_links])

            prompt = f"""
            You are a helpful assistant. Given this list of navigation links from a company's website, 
            identify which links are most likely to lead to pages about company culture, mission, about pages, 
            or other pages that contain informatio nabout the company that would be useful when applyign for jobs there.

            Return ONLY a JSON array of objects, each with "text" and "url" fields, no explanations.

            DO NOT include any social media links.

            Only provide the top 3 most probable pages, or less.

            Example format:
            [
              {{"text": "Team", "url": "https://example.com/team"}},
              {{"text": "Careers", "url": "https://example.com/careers"}}
            ]

            Navigation links to analyze:
            {links_text_block}
            """
            response = llm_callback(prompt)
            #print("\n🧭 Raw LLM classification response:\n", repr(response))

            # === local parse override ===
            try:
                if response.strip().startswith("["):
                    return json.loads(response)
                else:
                    return clean_llm_json_response(response)
            except json.JSONDecodeError as e:
                print("❌ JSON Decode Error while parsing LLM response")
                print("Raw response was:\n", response)
                print("Error details:", e)
                return []
        else:
            return nav_links



   