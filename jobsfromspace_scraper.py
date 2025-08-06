import requests
from bs4 import BeautifulSoup
from urllib.parse import quote_plus
#from job_listing_analyzer import JobListingAnalyzerAgent
import json
import re


def get_direct_apply_job_urls(keywords: str) -> list[str]:
    """
    Fetches direct apply job URLs from JobsFromSpace.com based on the provided keywords.

    Args:
        keywords (str): Search keywords entered by the user.

    Returns:
        list[str]: A list of URLs for jobs that support direct application.
    """
    # Encode keywords for URL
    encoded_keywords = quote_plus(keywords)
    print(encoded_keywords)
    search_url = f"https://www.jobsfromspace.com/search?query={encoded_keywords}"

    try:
        response = requests.get(search_url)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"Error fetching search results: {e}")
        return []


    soup = BeautifulSoup(response.text, 'html.parser')

    #getLinksFromButton(soup)
    job_links = getLinksFromScript(soup)

    return job_links


def getNewTabLinks(page_source: str ) -> list[str]:
    
    soup = BeautifulSoup(page_source, 'html.parser')

    tab_links = []
    for link in soup.find_all('a', href=True):
        href = link['href']
        
        # Check if the link is a direct apply link
        if 'job-details' in href :
            tab_links.append("https://www.jobsfromspace.com" + href)
    #job_links = getLinksFromScript(soup)

    tab_links = list(set(tab_links))
    return tab_links


def getLinksFromScript(text):
 
    #soup = BeautifulSoup(html, 'html.parser')
    with open("output2.txt", 'w', encoding='utf-8') as f:
        f.write(text)

    # Extract values with escaped quotes
    title_match = re.search(r'\\"title\\":\s*\\"(.*?)\\"', text)
    company_match = re.search(r'\\"company\\":\s*\\"(.*?)\\"', text)
    apply_url_match = re.search(r'\\"applyUrl\\":\s*\\"(.*?)\\"', text)

    title = title_match.group(1) if title_match else None
    company = company_match.group(1) if company_match else None
    apply_url = apply_url_match.group(1) if apply_url_match else None

    print(f"Title: {title}")
    print(f"Company: {company}")
    print(f"Apply URL: {apply_url}")
    job = {'url': apply_url, "title":title, "company": company}
    
    return job


#get_direct_apply_job_urls("adobe")
def getLinksFromButton(soup):
    # Placeholder: Update the selector based on the actual HTML structure
    job_links = []
    for link in soup.find_all('a', href=True):
        href = link['href']
        # Check if the link is a direct apply link
        if 'direct-apply' in href:
            job_links.append(href)