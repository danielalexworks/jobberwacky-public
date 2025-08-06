import json
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
import time
from selenium_utils import create_chrome_driver

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.desired_capabilities import DesiredCapabilities


def fillOutForm(url, formdata, waitForEnter = False):
    driver = webdriver.Chrome()  # Or use your `create_chrome_driver()` function
    driver.get(url)
    time.sleep(5)  # Wait for the page to load

    iframe = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.TAG_NAME, "iframe"))
    )
    driver.switch_to.frame(iframe)


    for field_id, answer in formdata.items():
        try:
            # Attempt to find the input field by its label
            input_element = driver.find_element(By.ID, field_id)


            if input_element.tag_name == "input":
                input_type = input_element.get_attribute("type")
                if input_type == "text" or input_type == "email" or input_type == "tel":
                    input_element.clear()
                    input_element.send_keys(answer)
                elif input_type == "file":
                    abs_path = os.path.abspath(answer)  # Convert to absolute path
                    input_element.send_keys(abs_path)
            elif input_element.tag_name == "textarea":
                input_element.clear()
                input_element.send_keys(answer)
            elif input_element.tag_name == "select":
                for option in input_element.find_elements(By.TAG_NAME, "option"):
                    if option.text == answer:
                        option.click()
                        break
        except Exception as e:
            print(f"Could not fill the field '{field_id}': {e}")

    if waitForEnter:
        input("press ENTER to close")

    driver.quit()