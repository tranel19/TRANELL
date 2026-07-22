import os
import time
import pandas as pd
from datetime import datetime, timedelta

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


# =====================================================
# CONFIGURATION
# =====================================================

SAVE_FOLDER = r"C:\Users\TRANELL\GSE_DATA"

os.makedirs(SAVE_FOLDER, exist_ok=True)


# =====================================================
# GET LAST TRADING DAY
# =====================================================

def get_last_trading_day():
    
    #Returns yesterday unless it is a weekend.
    #If yesterday is Saturday or Sunday,
    #move backwards to the latest weekday.
    
    target_date = datetime.today() - timedelta(days=1)

    while target_date.weekday() >= 5:
        target_date -= timedelta(days=1)

    return target_date


trading_day = get_last_trading_day()

# Format according to GSE date filter
date_string = trading_day.strftime("%d/%m/%Y")

print(f"Downloading data for: {date_string}")


# =====================================================
# SELENIUM SETUP
# =====================================================

chrome_options = Options()

# Uncomment for headless mode
# chrome_options.add_argument("--headless=new")

driver = webdriver.Chrome(options=chrome_options)

try:

    # =================================================
    # OPEN GSE PAGE
    # =================================================

    driver.get("https://gse.com.gh/trading-and-data/")

    wait = WebDriverWait(driver, 30)

    # Allow DataTable to load
    time.sleep(5)

    # =================================================
    # FIND DATE FILTER INPUT
    # =================================================

    date_input = None

    inputs = driver.find_elements(By.TAG_NAME, "input")

    for inp in inputs:

        placeholder = inp.get_attribute("placeholder")

        if placeholder:
            if "date" in placeholder.lower():
                date_input = inp
                break

    if date_input is None:
        raise Exception("Date filter not found.")

    # Clear and enter date
    date_input.clear()
    date_input.send_keys(date_string)

    # Give table time to refresh
    time.sleep(5)

    # =================================================
    # LOCATE TABLE
    # =================================================

    table = wait.until(
        EC.presence_of_element_located((By.TAG_NAME, "table"))
    )

    # =================================================
    # GET HEADERS
    # =================================================

    headers = []

    header_cells = table.find_elements(By.TAG_NAME, "th")

    for cell in header_cells:
        headers.append(cell.text.strip())

    # =================================================
    # GET ROW DATA
    # =================================================

    data_rows = []

    rows = table.find_elements(By.TAG_NAME, "tr")

    for row in rows[1:]:

        cells = row.find_elements(By.TAG_NAME, "td")

        values = [cell.text.strip() for cell in cells]

        if len(values) > 0:
            data_rows.append(values)

    # =================================================
    # CHECK IF DATA EXISTS
    # =================================================

    if len(data_rows) == 0:
        print("No records found.")
        print("Likely a weekend or public holiday.")

    else:

        # Match header count with data columns
        headers = headers[:len(data_rows[0])]

        df = pd.DataFrame(data_rows, columns=headers)

        # =============================================
        # SAVE AS EXCEL
        # =============================================

        filename = f"GSE_{trading_day.strftime('%Y-%m-%d')}.xlsx"

        filepath = os.path.join(SAVE_FOLDER, filename)

        df.to_excel(filepath, index=False)

        print(f"\nSaved successfully:")
        print(filepath)

        print(f"\nRows downloaded: {len(df)}")

finally:
    driver.quit()