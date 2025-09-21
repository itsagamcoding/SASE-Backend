import os
import time
import re
import imapclient
import email
import sys
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
from dotenv import load_dotenv

load_dotenv()

UPI_ID = os.getenv("UPI_ID")
FLIPKART_EMAIL = os.getenv("FLIPKART_EMAIL")
GMAIL_EMAIL = os.getenv("GMAIL_EMAIL")
GMAIL_PASSWORD = os.getenv("GMAIL_PASSWORD")
PRODUCT_URL = os.getenv("PRODUCT_URL")

options = webdriver.ChromeOptions()
options.add_argument("--start-maximized")
options.add_argument("--disable-blink-features=AutomationControlled")
options.add_experimental_option("excludeSwitches", ["enable-automation"])
options.add_experimental_option('useAutomationExtension', False)

driver = webdriver.Chrome(
    service=Service(ChromeDriverManager().install()),
    options=options
)

def get_flipkart_otp():
    """Fetches the latest OTP from Gmail."""
    try:
        mail = imapclient.IMAPClient("imap.gmail.com", ssl=True)
        mail.login(GMAIL_EMAIL, GMAIL_PASSWORD)
        mail.select_folder("INBOX", readonly=True)

        messages = mail.search(["FROM", "flipkart.com"])
        if not messages:
            # print("No Flipkart OTP email found!")
            return None

        for msgid in reversed(messages[-5:]):  
            raw_message = mail.fetch(msgid, ["RFC822"])
            msg = email.message_from_bytes(raw_message[msgid][b"RFC822"])

            subject = msg["Subject"] or ""
            otp_match = re.search(r"\b(\d{6})\b", subject)
            if otp_match:
                otp = otp_match.group(1)
                # print(f"OTP Found in Subject: {otp}")
                return otp

            email_content = ""
            if msg.is_multipart():
                for part in msg.walk():
                    content_type = part.get_content_type()
                    if content_type == "text/plain":
                        email_content = part.get_payload(decode=True).decode("utf-8", errors="ignore")
                        break
                    elif content_type == "text/html":
                        email_content = part.get_payload(decode=True).decode("utf-8", errors="ignore")
            else:
                email_content = msg.get_payload(decode=True).decode("utf-8", errors="ignore")

            otp_match = re.search(r"\b(\d{6})\b", email_content)
            if otp_match:
                otp = otp_match.group(1)
                # print(f"OTP Found in Email: {otp}")
                return otp

        # print("No OTP found in emails.")
        return None
    except Exception as e:
        # print(f"Error fetching OTP: {e}")
        return None

def main():
    try:
        # print("Starting Flipkart automation...")
        
        driver.get("https://www.flipkart.com/account/login")
        # print("Navigated to Flipkart login page")

        email_input = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, "//input[contains(@class, 'r4vIwl')]"))
        )
        email_input.send_keys(FLIPKART_EMAIL)
        # print("Email entered successfully")
        time.sleep(1)

        request_otp_button = driver.find_element(By.XPATH, "//button[contains(text(),'Request OTP')]")
        request_otp_button.click()
        # print("OTP requested")
        time.sleep(5)

        # print("Fetching OTP from email...")
        otp = get_flipkart_otp()
        if not otp:
            # print("❌ OTP retrieval failed. Exiting.")
            sys.exit(1)

        otp_input = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, "//input[contains(@class, 'r4vIwl')]"))
        )
        otp_input.send_keys(otp)
        # print("OTP entered successfully")

        verify_button = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, "//button[contains(text(),'Verify')]"))
        )
        verify_button.click()
        # print("✅ Successfully logged into Flipkart!")
        time.sleep(5)

        # print("Navigating to product page...")
        driver.get(PRODUCT_URL)
        time.sleep(7)

        try:
            buy_now_button = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(text(),'Buy Now') or contains(@class,'_7Pd1Fp')]"))
            )
            buy_now_button.click()
            # print("✅ Clicked Buy Now button")
            time.sleep(7)
        except Exception as e:
            # print(f"❌ Could not find Buy Now button: {e}")
            try:
                place_order = driver.find_element(By.XPATH, "//button[contains(@class,'QqFHMw vslbG+ _3Yl67G _7Pd1Fp')]")
                place_order.click()
                # print("✅ Clicked Place Order button")
                time.sleep(7)
            except Exception as e2:
                time.sleep(1)

        try:
            delivery_address = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(@class,'QqFHMw FA45gW _7Pd1Fp')]"))
            )
            delivery_address.click()
            # print("✅ Successfully selected delivery address!")
            time.sleep(7)
        except Exception as e:
            time.sleep(1)

        try:
            continue_button = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(@class,'QqFHMw VuSC8m _7Pd1Fp')]"))
            )
            continue_button.click()
            # print("✅ Successfully proceeded to payment gateway!")
            time.sleep(7)
        except Exception as e:
            time.sleep(1)

        try:
            cash_on_delivery = driver.find_element(By.XPATH, "//img[@src='https://static-assets-web.flixcart.com/fk-p-linchpin-web/fk-gringotts/images/cash-icon.svg']")
            cash_on_delivery.click()
            # print("✅Cash on delivery selected successfully")
            time.sleep(7)
        except Exception as e:
            time.sleep(1)
      
        try:
            place_order = driver.find_element(By.XPATH, "//button[contains(@class,'Button-module_button__P7hTI font-m-semibold Button-module_neutral__OtiH- nR89yk font-s-semibold')]")
            place_order.click()
            # print("✅ Ordered successfully!")
            time.sleep(7)
        except Exception as e:
            time.sleep(1)

    finally:
        driver.quit()
        # print("Browser closed")

if __name__ == "__main__":
    success = main()
    if success:
        sys.exit(0)
    else:
        sys.exit(1)