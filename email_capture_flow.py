"""
        def get_nav_links(website_url) -> list:
    ...

        def classify_links_for_contact(nav_links) -> list:
    ...

    def scrape_pages_for_contact_info(pages) -> dict:
        # returns { 'specific_email': ..., 'generic_email': ..., 'names': [...] }
        ...

    def google_linkedin_search(company_name) -> list:
    # returns [{ 'name': '...', 'title': '...', 'confidence': 0.92 }, ...]
    ...

def google_find_email_patterns(domain) -> dict:
    # returns { 'pattern': 'first.last', 'source': 'leadiq.com' }
    ...

def build_email_from_name(name, pattern, domain) -> str:
    ...

def compose_followup_email(name, email) -> str:
    ...

def send_email_via_gmail(email, body):
    ...
"""
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import re
from selenium_utils import get_stealth_html
from urllib.parse import quote_plus
import tldextract

def get_nav_links(company_url):
    """
    Given a company base URL, fetches the homepage and extracts navigation links
    along with their inner HTML/text. Returns a list of dicts like:
    [{"text": "...", "url": "..."}]
    """
    print(f"Fetching homepage: {company_url}")
    try:
        #resp = requests.get(company_url, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        #resp.raise_for_status()
        response_html = get_stealth_html(company_url, 5)
        if not response_html:
            raise ValueError("Empty HTML returned from get_stealth_html.")
    except Exception as e:
        print(f" Failed to fetch homepage: {e}")
        return []

    #soup = BeautifulSoup(resp.text, 'html.parser')
    soup = BeautifulSoup(response_html, 'html.parser')

    nav = (soup.find('nav') and soup.find('footer')) or soup
    links = []
    seen_urls = set()

    for a in nav.find_all('a', href=True):
        href = a['href'].strip()
        if href.startswith(("mailto:", "tel:", "javascript:", "#")):
            continue
        abs_url = urljoin(company_url, href)
        if abs_url in seen_urls:
            continue
        seen_urls.add(abs_url)

        link_text = a.get_text(separator=' ', strip=True)
        links.append({"text": link_text, "url": abs_url})

    #print(f" Found {len(links)} nav links")
    #print(links)
    #print(company_url)
    if not len(links):
            links.append({"text": "home", "url":company_url})
    return links

def scrape_pages_for_contact_info(pages: list, delay = 10) -> dict:
    """
    Given a list of dicts with "text" and "url",
    fetch each page and extract any email addresses,
    and also return the raw HTML for LLM processing.

    Returns a dict like:
    {
      "emails": [...],
      "pages": [
        {"url": "...", "html": "..."},
        ...
      ]
    }
    """
    emails_found = set()
    pages_data = []

    email_regex = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")

    for page in pages:
        url = page.get("url")

        print(f"URL: {url}")
        if not url:
            continue

        try:
            html_content = get_stealth_html(url, delay)
            if not html_content:
                continue

            pages_data.append({"url": url, "html": html_content})
            #print(pages_data)
            # Extract emails from visible text
            soup = BeautifulSoup(html_content, 'html.parser')
            for tag in soup(['script', 'style']):
                tag.decompose()
            text_content = soup.get_text(separator=' ', strip=True)

            found_emails = email_regex.findall(text_content)
            emails_found.update(found_emails)

        except Exception as e:
            print(f"Failed fetching {url}: {e}")
            continue

    return {
        "emails": list(emails_found),
        "pages": pages_data
    }



def google_linkedin_search(company_name: str, max_results=10) -> list:
    """
    Searches LinkedIn profiles via DuckDuckGo for a given company name,
    returns a list of dicts like:
    [{ 'name': '...', 'title': '...', 'link': '...', 'text': '...' }]
    """
    query = f'site:linkedin.com/in "{company_name}" (recruiter OR hiring OR talent OR HR OR people OR Operations)'
    query = f"https://duckduckgo.com/?q={quote_plus(query)}"
    print(f" Running DuckDuckGo query: {query}")

    html = get_stealth_html(query, 5)
   

    soup = BeautifulSoup(html, "html.parser")
    
    results = []
    for a in soup.select("li[data-layout='organic']")[:max_results]:
        link = a.get("href")
        snippet_text = a.get_text(" ", strip=True)

        # Try naive split
        parts = snippet_text.split(" - ", 1)
        if len(parts) == 2:
            name, title = parts
        else:
            name, title = parts[0], ""

        results.append({
            "name": name.strip(),
            "title": title.strip(),
            "link": link,
            "text": snippet_text
        })

    print(f" Found {len(results)} possible LinkedIn leads")
    return results



def google_find_email_patterns(domain, wait_time=5, headless=True, max_results=10):
    """
    Searches for publicly indexed emails at the given company domain using DuckDuckGo via Selenium,
    parses results, looks for known email pattern sources (like leadiq.com),
    and extracts sample emails to infer patterns.

    Returns a dict like:
    {
      "pattern": "first.last",
      "source": "leadiq.com",
      "examples": ["john.smith@company.com", ...]
    }
    or empty dict if nothing found.
    """
    query = f'"@{domain}" email'
    formatted_query = quote_plus(query)
    url = f"https://duckduckgo.com/?q={formatted_query}"
    print(f" Searching for email patterns: {url}")

    html_content = get_stealth_html(url, wait_time=wait_time, headless=headless)
    if not html_content:
        print(" Failed to load search page.")
        return {}

    # DEBUG: optionally write to a file for manual inspection
    # with open('temptest.txt', 'w') as f:
    #     f.write(html_content)

    soup = BeautifulSoup(html_content, 'html.parser')
    email_regex = re.compile(r"[a-zA-Z0-9_.+-]+@" + re.escape(domain))
    #print(email_regex)
    emails_found = set()
    found_source = None

    for container in soup.select("li[data-layout='organic']")[:max_results]:
        # Flatten text to merge across tags
        flat_text = container.get_text(separator=' ', strip=True)
        # Normalize any spaces around @
        normalized_text = re.sub(r"\s*@\s*", "@", flat_text)

        with open('temptest.txt', 'w+', encoding="utf-8") as f:
            f.write(normalized_text.encode("utf-8", errors="replace").decode("utf-8"))

        found_emails = email_regex.findall(normalized_text)
        #if found_emails:
        #print(f" Found in snippet: {normalized_text}")
        #print(f"   ➜ Emails: {found_emails}")
        emails_found.update(found_emails)

        # Look for known pattern provider links
        link_tag = container.select_one(".result__title .result__a")
        if link_tag:
            href = link_tag.get("href", "")
            if "leadiq.com" in href:
                found_source = "leadiq.com"
            elif "rocketreach.co" in href:
                found_source = "rocketreach.co"

    # Guess the email pattern
    inferred_pattern = None
    patterns = []
    for email in emails_found:
        local_part = email.split("@")[0]
        if "." in local_part:
            inferred_pattern = "first.last"
            if inferred_pattern not in patterns:
                patterns.append(inferred_pattern)
            break
        elif "_" in local_part:
            inferred_pattern = "first_last"
            if inferred_pattern not in patterns:
                patterns.append(inferred_pattern)
            break
        else:
            inferred_pattern = "first"
            if inferred_pattern not in patterns:
                patterns.append(inferred_pattern)

    if emails_found:
        return {
            "pattern": inferred_pattern,
            "source": found_source or "inferred",
            "examples": sorted(emails_found),
            "allpatterns": patterns
        }
    else:
        return {}


def build_email_from_name(name: str, pattern: str, domain: str) -> str:
    """
    Builds an email address given a full name, a pattern, and the company domain.
    Examples of patterns: "first.last", "first_last", "first", "firstl", "flast"
    """
    name = name.strip().lower()
    parts = name.split()

    first = parts[0] if parts else ""
    last = parts[-1] if len(parts) > 1 else ""
    last_initial = last[0] if last else ""
    first_initial = first[0] if first else ""

    if pattern == "first.last":
        local = f"{first}.{last}"
    elif pattern == "first_last":
        local = f"{first}_{last}"
    elif pattern == "first":
        local = f"{first}"
    elif pattern == "firstl":
        local = f"{first}{last_initial}"
    elif pattern == "flast":
        local = f"{first_initial}{last}"
    else:
        # fallback to first.last
        local = f"{first}.{last}"

    return f"{local}@{domain}"

def build_emails_from_names(names, patterns, domain):
    emails = []
    people = []
    
    for n in names:
        people.append({'title':n['title'], 'name':n['name'], 'link':n['link']})
        for p in patterns:
            emails.append(build_email_from_name(n['name'], p, domain))

    return people, emails

def getDomain(website, withSuffix=True):
    ext = tldextract.extract(website)
    if withSuffix:
        if ext.domain and ext.suffix:
            return f"{ext.domain}.{ext.suffix}"
        else:
            return url  # fallback if extraction fails
    else:
        if ext.domain:
            return f"{ext.domain}"
        else:
            return url  # fallback if extraction fails