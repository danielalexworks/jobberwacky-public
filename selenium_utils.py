# selenium_utils.py

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.desired_capabilities import DesiredCapabilities
import time
import os

from jobsfromspace_scraper import getLinksFromScript, getNewTabLinks

import undetected_chromedriver as uc

from bs4 import BeautifulSoup

import warnings
warnings.filterwarnings("ignore", category=ResourceWarning)



def scrape_pages(links):
    raw_html = ''
    for l in links:
        raw_html += get_stealth_html(l)
    return raw_html
    

def create_chrome_driver():
    options = uc.ChromeOptions()

    options.headless = False  # Optional: headless can trigger detection
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    #options.add_argument("--disable-gpu")
    options.add_argument("--enable-webgl")
    options.add_argument("--ignore-gpu-blocklist")

    options.add_argument("--log-level=3")  # 0 = ALL, 1 = INFO, 2 = WARNING, 3 = ERROR, 4 = FATAL
    #options.add_experimental_option('excludeSwitches', ['enable-logging'])
    options.add_argument("--disable-logging")

    driver = uc.Chrome(options=options)
    driver.execute_cdp_cmd(
        "Page.addScriptToEvaluateOnNewDocument",
        {
            "source": """
            const getParameter = WebGLRenderingContext.prototype.getParameter;
            WebGLRenderingContext.prototype.getParameter = function(parameter) {
                if (parameter === 37445) return 'NVIDIA Corporation';  // UNMASKED_VENDOR_WEBGL
                if (parameter === 37446) return 'NVIDIA GeForce RTX 3080';  // UNMASKED_RENDERER_WEBGL
                return getParameter(parameter);
            };
            """
        }
    )

    return driver



def get_chrome_html(url, wait_time=10):
    print(f"URL IN GCH {url}")
    driver = create_chrome_driver()
    time.sleep(5)
    try:
        driver.get(url)
        time.sleep(wait_time)

        result = checkForJobForm(driver)
        if result:
            return result
        
        # Step 2: Check for iframe
        result = checkForiFrame(driver)
        if result:
            return result
        
        # Step 3: Click an apply link or button and repeat steps
        apply_elements = driver.find_elements(By.XPATH, "//a[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'apply')] | //button[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'apply')]")
        if apply_elements:
            apply_elements[0].click()
            time.sleep(wait_time)

            result = checkForJobForm(driver)
            if result:
                return result
            
            # Step 2: Check for iframe
            result = checkForiFrame(driver)
            if result:
                return result

        print("No email input, no iframe, and no usable apply link found.")
        return driver.page_source

    finally:
        driver.quit()


def get_chrome_html_only(url, wait_time=10):
    print(f"URL IN chrome {url}")
    driver = create_chrome_driver()
    time.sleep(5)
    try:
        driver.get(url)
        time.sleep(wait_time)
        return driver.page_source

    finally:
        driver.quit()


def checkForJobForm(driver):
        email_inputs = driver.find_elements(By.XPATH, "//input[@type='email']")
        phone = driver.find_elements(By.XPATH, "//input[@type='phone']")
        if email_inputs and phone:
            print("form  found. Returning page as-is.")
            return driver.page_source
        else:   
            return False

def checkForiFrame(driver):
    try:
        iframe = WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.TAG_NAME, "iframe"))
        )
        print("Iframe found. Returning iframe.")
        driver.switch_to.frame(iframe)
        return driver.page_source
    except:
        print("No iframe found. Checking for 'Apply' link.")
        return False


def create_stealth_driver(headless=True):
    chrome_options = Options()
    if headless:
        chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option("useAutomationExtension", False)
    chrome_options.add_argument("--log-level=3")  # 0 = ALL, 1 = INFO, 2 = WARNING, 3 = ERROR, 4 = FATAL
    chrome_options.add_experimental_option('excludeSwitches', ['enable-logging'])

    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)

    # Bypass detection
    driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
        "source": """
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined
        });
        """
    })

    return driver

def get_stealth_html(url, wait_time=10, headless=False):
    driver = create_stealth_driver(headless=headless)
    try:
        driver.get(url)
        time.sleep(wait_time)
        html = driver.page_source
    finally:
        driver.quit()
    return html


def get_rendered_html(url, wait_for_selector=None, wait_time=10):
    
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")

    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    driver.set_window_size(1920, 1080)
    driver.get(url)



    if wait_for_selector:
        try:
            WebDriverWait(driver, wait_time).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, wait_for_selector))
            )
        except Exception as e:
            print(f"⚠️ Timeout waiting for: {wait_for_selector} — {e}")

    html = driver.page_source
    driver.quit()
    return html


def getScriptJobs(url: str, wait_time: float = 10) -> list[dict]:
    driver = create_stealth_driver()
    driver.get(url)
    
    time.sleep(5)
    
    # Scroll to bottom slowly to trigger lazy loading
    scroll_pause_time = 1
    last_height = driver.execute_script("return document.body.scrollHeight")

    for _ in range(3):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(scroll_pause_time)
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break
        last_height = new_height
    '''
    WebDriverWait(driver, 15).until(
        EC.presence_of_element_located((By.XPATH, "//script[contains(text(), 'applyUrl')]"))
    )
    isource = False#checkForiFrame(driver)
    time.sleep(5)
    if isource:
        jobs = getLinksFromScript(isource)
    else:
        jobs = getLinksFromScript(driver.page_source)
    '''

    tab_links = getNewTabLinks(driver.page_source)

    print(tab_links)
    jobs = []
    for t in tab_links:
        jobs.append(GetJobFromNewTab(t))

    driver.quit()
    return jobs

def GetJobFromNewTab(link):
    #ntdriver = create_stealth_driver()
    nthtml = get_stealth_html(link, 3 , True)
    
    #time.sleep(2)
    #nthtml = ntdriver.page_source
    job = getLinksFromScript(nthtml);
    #ntdriver.quit()
    return job

def get_direct_apply_jobs(url: str, wait_time: float = 10) -> list[dict]:
    
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")

    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
    driver.set_window_size(1920, 1080)
    driver.get(url)
    time.sleep(5)
    
    # Scroll to bottom slowly to trigger lazy loading
    scroll_pause_time = 1
    last_height = driver.execute_script("return document.body.scrollHeight")

    for _ in range(3):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(scroll_pause_time)
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break
        last_height = new_height

    time.sleep(5)
    try:
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.XPATH, "//a[.//button[normalize-space(text())='Direct apply']]"))
        )
    except Exception as e:
        print("⚠️ Timeout waiting for job results to load")
        driver.quit()
        return []


    jobs = []
    anchors = driver.find_elements(By.XPATH, "//a[.//button[normalize-space(text())='Direct apply']]")
    titles = [
        p for p in driver.find_elements(By.TAG_NAME, "p")
        if "@" in p.text
    ]

    for a, p in zip(anchors, titles):
        href = a.get_attribute("href")
        
        text = p.text
        
        if "@" in text:
            title, company = [x.strip() for x in text.split("@", 1)]
            jobs.append({"title": title, "company": company, "url": href})

    driver.quit()
    return jobs


def extract_text_from_html(html):
    """
    Removes all scripts, styles, head content, and returns clean text content from raw HTML.
    """
    soup = BeautifulSoup(html, "html.parser")

    # Remove unwanted elements
    for tag in soup(["script", "style", "head", "noscript", "iframe", "meta", "link"]):
        tag.decompose()

    # Get text
    text = soup.get_text(separator=' ', strip=True)

    # Optionally collapse multiple spaces into one
    import re
    text = re.sub(r'\s+', ' ', text)

    return text



def dump_bot_test_html(output_file="sannysoft_bot_test.html"):
    url = "https://bot.sannysoft.com"
    #driver = create_stealth_driver(headless=False)
    driver = create_chrome_driver()
    try:
        driver.get(url)
        time.sleep(5)
        # Wait for page to load (optionally wait for something specific)
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )

        html = driver.page_source
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(html)
        print("SUCCESS")
    finally:
        driver.quit()