import pandas as pd
from datetime import datetime, timedelta
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support.wait import WebDriverWait
from selenium.webdriver.support.select import Select
import os



BASE_URL='https://gse.com.gh'
PAGE_URL=f'{BASE_URL}/trading-and-data/'

#

def get_previous_trading_date():
    #Calculate yesterday's date in appropriate format
    today = datetime.now().date()
    if today.weekday() == 0:  # Monday
        previous_trading_day = today - timedelta(days=3)
    elif today.weekday() >=5:  # Weekend
        previous_trading_day = today - timedelta(days=today.weekday() - 4)
    else:
        previous_trading_day = today - timedelta(days=1)
    return previous_trading_day



def wait_for_table_update(driver, target_date, timeout=25):
    #Wait until table contains the target date, returns fresh table element."""
    def table_contains_date(d):
        try:
            table = d.find_element(by=By.ID, value="table_1")
            return target_date in table.text
        except:
            return False
    
    WebDriverWait(driver, timeout).until(table_contains_date)
    # Return fresh table element after wait completes
    return driver.find_element(by=By.ID, value="table_1")


def start_driver():
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service)



def get_table(driver,yesterday):
    # get scrapped table after setting filter inputs
    get_from_date_input = driver.find_element(by=By.ID, value="table_1_range_from_1")
    get_to_date_input = driver.find_element(by=By.ID, value="table_1_range_to_1")
    get_show_length = driver.find_element(by=By.NAME, value="table_1_length")
    select = Select(get_show_length)
    get_to_date_input.send_keys(yesterday)
    get_from_date_input.send_keys(yesterday)
    select.select_by_visible_text('All')
    return  driver.find_element(by=By.ID, value="table_1")

def extract_table_data(table):
    """Extract table data with stale element handling."""
    # Get headers
    headers = table.find_elements(by=By.TAG_NAME, value="th")
    column_names = [header.text for header in headers if header.text]

    # Extract row data with retry logic for stale elements
    data = []
    max_retries = 3
    for attempt in range(max_retries):
        try:
            trs = table.find_elements(by=By.CSS_SELECTOR, value="tbody tr")
            for tr in trs:
                try:
                    # Extract text from each cell immediately to avoid stale references
                    cells_text = [td.text for td in tr.find_elements(by=By.TAG_NAME, value="td")]
                    if cells_text:
                        data.append(cells_text)
                except:
                    # Skip rows that become stale
                    continue
            break  # Success, exit retry loop
        except:
            if attempt < max_retries - 1:
                continue
    
    return [data, column_names]

def save_data_to_excel(data, column_names, yesterday):
    filename = r'C:\Users\TRANELL\GSE_DATA\gse_trading_data_latest.xlsx'
    new_df = pd.DataFrame(data, columns=column_names)
    
    if os.path.exists(filename):
        existing_df = pd.read_excel(filename)
        if yesterday not in existing_df['Daily Date'].values:
            df = pd.concat([existing_df, new_df], ignore_index=True)
            print(f'Appended {len(new_df)} new rows to existing data')
        else:
            df = existing_df
            print(f'Data for {yesterday} already exists. File unchanged.')
    else:
        df = new_df
        print(f'Created new file with {len(new_df)} rows')
    
    df.to_excel(filename, index=False)
    print(f'Data saved to {filename}')
    print(f'Total rows: {len(df)}')



def main():
    driver=start_driver()
    if driver:
        wait = WebDriverWait(driver, 30)
        try:
            driver.get(PAGE_URL)
            trading_date = get_previous_trading_date()  # Keep as datetime object
            
            while True:
                yesterday_str = trading_date.strftime('%d/%m/%Y')
                table = get_table(driver, yesterday_str)
                # Re-find table after wait (returns fresh element, not stale)
                table = wait_for_table_update(driver, yesterday_str)
                data, column_names = extract_table_data(table)

                # Check if data is available for the date
                if len(data) > 0:
                    save_data_to_excel(data, column_names, yesterday_str)
                    break
                else:
                    print(f'No data found for {yesterday_str}. Retrying...')
                    # Decrement the date by one day and retry
                    trading_date -= timedelta(days=1)
    
        finally:
            driver.quit()
        

if __name__ == "__main__":
    main()