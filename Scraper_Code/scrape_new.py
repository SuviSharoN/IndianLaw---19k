import os
import re
import time
import random
import requests
import json
import argparse
import sys
from pathlib import Path
from bs4 import BeautifulSoup
import pypandoc

STATE_FILE = Path("scraper_state.json")

USER_AGENTS = ['Mozilla/5.0 (Macintosh; Intel Mac OS X 13_6_3) AppleWebKit/537.36 (KHTML, like Gecko) Firefox/124.0 Safari/537.36',
 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_3_1 like Mac OS X) AppleWebKit/537.36 (KHTML, like Gecko) Firefox/124.0 Safari/537.36',
 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.6261.128 Safari/537.36',
 'Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.6367.207 Mobile Safari/537.36',
 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Safari/605.1.15 Safari/537.36',
 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Firefox/123.0 Safari/537.36',
 'Mozilla/5.0 (Macintosh; Intel Mac OS X 13_6_3) AppleWebKit/537.36 (KHTML, like Gecko) Safari/605.1.15 Safari/537.36',
 'Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Firefox/124.0 Safari/537.36',
 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.5993.117 Safari/537.36',
 'Mozilla/5.0 (Macintosh; Intel Mac OS X 13_6_3) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.6261.128 Safari/537.36',
 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.6367.207 Safari/537.36',
 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_3_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1',
 'Mozilla/5.0 (iPad; CPU OS 17_3 like Mac OS X) AppleWebKit/537.36 (KHTML, like Gecko) Firefox/123.0 Safari/537.36',
 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_3_1 like Mac OS X) AppleWebKit/537.36 (KHTML, like Gecko) Safari/605.1.15 Safari/537.36',
 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.5993.117 Safari/537.36',
 'Mozilla/5.0 (iPad; CPU OS 17_3 like Mac OS X) AppleWebKit/537.36 (KHTML, like Gecko) Edge/120.0.0.0 Safari/537.36',
 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_3_1 like Mac OS X) AppleWebKit/537.36 (KHTML, like Gecko) Edge/120.0.0.0 Safari/537.36',
 'Mozilla/5.0 (Macintosh; Intel Mac OS X 13_6_3) AppleWebKit/537.36 (KHTML, like Gecko) Edge/120.0.0.0 Safari/537.36',
 'Mozilla/5.0 (iPad; CPU OS 17_3 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1',
 'Mozilla/5.0 (Macintosh; Intel Mac OS X 12_6_8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.5993.117 Safari/537.36',
 'Mozilla/5.0 (Macintosh; Intel Mac OS X 13_6_3) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.6367.207 Safari/537.36',
 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_3_1 like Mac OS X) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.5993.117 Safari/537.36',
 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Firefox/124.0 Safari/537.36',
 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.6261.128 Safari/537.36',
 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_3_1 like Mac OS X) AppleWebKit/537.36 (KHTML, like Gecko) Firefox/123.0 Safari/537.36',
 'Mozilla/5.0 (Windows NT 10.0; WOW64; rv:124.0) Gecko/20100101 Firefox/124.0',
 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Firefox/123.0 Safari/537.36',
 'Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Safari/605.1.15 Safari/537.36',
 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.6367.207 Safari/537.36',
 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_3_1 like Mac OS X) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.6367.207 Safari/537.36',
 'Mozilla/5.0 (iPad; CPU OS 17_3 like Mac OS X) AppleWebKit/537.36 (KHTML, like Gecko) Firefox/124.0 Safari/537.36',
 'Mozilla/5.0 (iPad; CPU OS 17_3 like Mac OS X) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.6367.207 Safari/537.36',
 'Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Firefox/123.0 Safari/537.36',
 'Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Edge/120.0.0.0 Safari/537.36',
 'Mozilla/5.0 (iPad; CPU OS 17_3 like Mac OS X) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.6261.128 Safari/537.36',
 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Firefox/124.0 Safari/537.36',
 'Mozilla/5.0 (Macintosh; Intel Mac OS X 13_6_3) AppleWebKit/537.36 (KHTML, like Gecko) Firefox/123.0 Safari/537.36',
 'Mozilla/5.0 (Macintosh; Intel Mac OS X 13_6_3) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15',
 'Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:123.0) Gecko/20100101 Firefox/123.0',
 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/120.0.0.0 Safari/537.36',
 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Safari/605.1.15 Safari/537.36',
 'Mozilla/5.0 (iPad; CPU OS 17_3 like Mac OS X) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.5993.117 Safari/537.36',
 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_3_1 like Mac OS X) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.6261.128 Safari/537.36',
 'Mozilla/5.0 (iPad; CPU OS 17_3 like Mac OS X) AppleWebKit/537.36 (KHTML, like Gecko) Safari/605.1.15 Safari/537.36',
 'Mozilla/5.0 (Linux; Android 11; SM-A725F) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/117.0.5938.132 Mobile Safari/537.36']
law_data = {'State of Sikkim - Act': 'sikkim-act', 'State of Telangana - Act': 'telengana-act', 'State of Tripura - Act': 'tripura-act', 'State of Uttarakhand - Act': 'uttarakhand-act', 'State of Uttar Pradesh - Act': 'up-act', 'State of West Bengal - Act': 'wb-act', 'Lakshadweep - Act': 'lakshadweep-act', 'Andaman and Nicobar Islands - Act': 'andaman-act', 'Greater Bengaluru City Corporation - Act': 'bengaluru-act', 'UT Ladakh - Act': 'ladakh-act', 'Daman and Diu - Act': 'daman-act'}
jud_data = { 'Himachal Pradesh High Court': 'himachal_pradesh', 'Jammu &amp; Kashmir High Court': 'jammu', 'Jammu &amp; Kashmir High Court - Srinagar Bench': 'srinagar', 'Jharkhand High Court': 'jharkhand', 'Karnataka High Court': 'karnataka', 'Kerala High Court': 'kerala', 'Madhya Pradesh High Court': 'madhyapradesh', 'Manipur High Court': 'manipur', 'Meghalaya High Court': 'meghalaya', 'Orissa High Court': 'orissa', 'Patna High Court': 'patna', 'Patna High Court - Orders': 'patna_orders', 'Punjab-Haryana High Court': 'punjab', 'Rajasthan High Court - Jaipur': 'jaipur', 'Rajasthan High Court - Jodhpur': 'jodhpur', 'Sikkim High Court': 'sikkim', 'Uttarakhand High Court': 'uttaranchal', 'Tripura High Court': 'tripura', 'Telangana High Court': 'telangana', 'Delhi District Court': 'delhidc', 'Bangalore District Court': 'bangaloredc', 'Appellate Tribunal For Electricity': 'aptel', 'Authority Tribunal': 'authority', 'Central Administrative Tribunal': 'cat', 'Customs, Excise and Gold Tribunal': 'cegat', 'Central Electricity Regulatory Commission': 'cerc', 'Central Information Commission': 'cic', 'Company Law Board': 'clb', 'Consumer Disputes Redressal': 'consumer', 'Copyright Board': 'copyrightboard', 'Debt Recovery Appellate Tribunal': 'drat', 'National Green Tribunal': 'greentribunal', 'Competition Commission of India': 'cci', 'Intellectual Property Appellate Board': 'ipab', 'Income Tax Appellate Tribunal': 'itat', 'Monopolies and Restrictive Trade Practices Commission': 'mrtp', 'Securities Appellate Tribunal': 'sebisat', 'State Taxation Tribunal': 'stt', 'Telecom Disputes Settlement Tribunal': 'tdsat', 'Trademark Tribunal': 'trademark', 'Custom, Excise &amp; Service Tax Tribunal': 'cestat', 'National Company Law Appellate Tribunal': 'nclat', 'Law Commission Report': 'lawcommission'}
#'Bombay High Court': 'bombay', 'Andhra Pradesh High Court - Amravati': 'amravati','Supreme Court - Daily Orders': 'scorders', 'Allahabad High Court': 'allahabad', 'Andhra HC (Pre-Telangana)': 'andhra', 'Calcutta High Court': 'kolkata', 'Calcutta High Court (Appellete Side)': 'kolkata_app', 'Chattisgarh High Court': 'chattisgarh', 'Delhi High Court': 'delhi', 'Delhi High Court - Orders': 'delhiorders', 'Gauhati High Court': 'gauhati', 'Gujarat High Court': 'gujarat', 
month_days = {
    1: 31,   # January
    2: 28,   # February (29 in leap years)
    3: 31,   # March
    4: 30,   # April
    5: 31,   # May
    6: 30,   # June
    7: 31,   # July
    8: 31,   # August
    9: 30,   # September
    10: 31,  # October
    11: 30,  # November
    12: 31}
PAGE_DATA = {'United Nations Conventions': [1945, 2025], 'International Treaty - Act': [1820, 2025], 'State of Andhra Pradesh - Act': [1820, 2025], 'State of Arunachal Pradesh - Act': [1973, 2025], 'State of Assam - Act': [1820, 2025], 'State of Bihar - Act': [1820, 2025], 'UT Chandigarh - Act': [1966, 2025], 'State of Chattisgarh - Act': [1820, 2025], 'NCT Delhi - Act': [1820, 2025], 'State of Goa - Act': [1820, 2025], 'State of Gujarat - Act': [1820, 2025], 'State of Haryana - Act': [1820, 2025], 'State of Himachal Pradesh - Act': [1820, 2025], 'State of Jammu-Kashmir - Act': [1820, 2025], 'State of Jharkhand - Act': [1820, 2025], 'State of Karnataka - Act': [1820, 2025], 'State of Kerala - Act': [1820, 2025], 'State of Madhya Bharat - Act': [1949, 2025], 'State of Madhya Pradesh - Act': [1820, 2025], 'State of Maharashtra - Act': [1820, 2025], 'State of Manipur - Act': [1820, 2025], 'State of Meghalaya - Act': [1820, 2025], 'State of Mizoram - Act': [1820, 2025], 'State of Nagaland - Act': [1820, 2025], 'State of Odisha - Act': [1820, 2025], 'State of Puducherry - Act': [1820, 2025], 'State of Punjab - Act': [1820, 2025], 'State of Rajasthan - Act': [1820, 2025], 'State of Sikkim - Act': [1917, 2025], 'State of Telangana - Act': [1820, 2025], 'State of Tripura - Act': [1820, 2025], 'State of Uttarakhand - Act': [1950, 2025], 'State of Uttar Pradesh - Act': [1820, 2025], 'State of West Bengal - Act': [1820, 2025], 'Lakshadweep - Act': [2015, 2025], 'Andaman and Nicobar Islands - Act': [1972, 2025], 'Greater Bengaluru City Corporation - Act': [1936, 2025], 'UT Ladakh - Act': [1920, 2025], 'Daman and Diu - Act': [1962, 2025], 'Dadra And Nagar Haveli - Act': [1961, 2025], 'British India - Act': [1836, 2025], 'Bhopal State - Act': [1953, 2025], 'Bombay Presidency - Act': [1827, 2025], 'Central Provinces And Berar - Act': [1914, 2025], 'Bengal Presidency - Act': [1820, 2025], 'Chota Nagpur Division - Act': [1869, 2025], 'Mysore State - Act': [1952, 2025], 'Nagpur Province - Act': [1950, 2025], 'Punjab Province - Act': [1820, 2025], 'United Province - Act': [1820, 2025], 'Vindhya Province - Act': [1952, 2025], 'Madras High Court': [2020, 2025], 'Supreme Court - Daily Orders': [2010, 2025], 'Allahabad High Court': [1820, 2025], 'Andhra HC (Pre-Telangana)': [1820, 2025], 'Andhra Pradesh High Court - Amravati': [2019, 2025], 'Bombay High Court': [1820, 2025], 'Calcutta High Court': [1820, 2025], 'Calcutta High Court (Appellete Side)': [1820, 2025], 'Chattisgarh High Court': [1820, 2025], 'Delhi High Court': [1820, 2025], 'Delhi High Court - Orders': [2018, 2025], 'Gauhati High Court': [1820, 2025], 'Gujarat High Court': [1820, 2025], 'Himachal Pradesh High Court': [1820, 2025], 'Jammu &amp; Kashmir High Court': [1820, 2025], 'Jammu &amp; Kashmir High Court - Srinagar Bench': [1820, 2025], 'Jharkhand High Court': [1820, 2025], 'Karnataka High Court': [1820, 2025], 'Kerala High Court': [1820, 2025], 'Madhya Pradesh High Court': [1820, 2025], 'Manipur High Court': [1820, 2025], 'Meghalaya High Court': [2013, 2025], 'Orissa High Court': [1820, 2025], 'Patna High Court': [1820, 2025], 'Patna High Court - Orders': [2008, 2025], 'Punjab-Haryana High Court': [1820, 2025], 'Rajasthan High Court - Jaipur': [1820, 2025], 'Rajasthan High Court - Jodhpur': [2008, 2025], 'Sikkim High Court': [1977, 2025], 'Uttarakhand High Court': [2001, 2025], 'Tripura High Court': [2017, 2025], 'Telangana High Court': [2018, 2025], 'Delhi District Court': [2007, 2025], 'Bangalore District Court': [2015, 2025], 'Appellate Tribunal For Electricity': [2005, 2025], 'Authority Tribunal': [1994, 2025], 'Central Administrative Tribunal': [1995, 2025], 'Customs, Excise and Gold Tribunal': [1820, 2025], 'Central Electricity Regulatory Commission': [2006, 2025], 'Central Information Commission': [2006, 2025], 'Company Law Board': [1991, 2025], 'Consumer Disputes Redressal': [1820, 2025], 'Copyright Board': [2001, 2025], 'Debt Recovery Appellate Tribunal': [1997, 2025], 'National Green Tribunal': [2011, 2025], 'Competition Commission of India': [2010, 2025], 'Intellectual Property Appellate Board': [2003, 2025], 'Income Tax Appellate Tribunal': [1820, 2025], 'Monopolies and Restrictive Trade Practices Commission': [1974, 2025], 'Securities Appellate Tribunal': [1820, 2025], 'State Taxation Tribunal': [1955, 2025], 'Telecom Disputes Settlement Tribunal': [2003, 2025], 'Trademark Tribunal': [1978, 2025], 'Custom, Excise &amp; Service Tax Tribunal': [2008, 2025], 'National Company Law Appellate Tribunal': [2016, 2025], 'Law Commission Report': [1820, 2025]}

BASE_URL = "https://indiankanoon.org"
RESULT_BASE_DIR = Path("IndiaKanoon2/")
SEARCH_REGEX = r'/{page_doc_type}/(\d+)/'
PAGE_TYPE_URL = "search/?formInput=doctypes:{DOC_TYPE}%20"
CONDITIONAL_SEARCH = -1

def save_state(state):
    """Saves the current scraping state to a file."""
    print(f"\n[!] Pausing. Saving state: {state}")
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=4)

def load_state():
    """Loads the scraping state from a file."""
    if not STATE_FILE.exists():
        return None
    with open(STATE_FILE) as f:
        state = json.load(f)
        print(f"[*] Resuming from saved state: {state}")
        return state

def get_headers():
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Referer": "https://indiankanoon.org/"
    }
def extract_doc_ids(html, law_or_jud_page):
    soup = BeautifulSoup(html, "html.parser")
    results = soup.find_all("div", class_="result")

    if law_or_jud_page == 'law page':
        law_or_jud_page_doc = 'doc'
    else:
        law_or_jud_page_doc = 'docfragment'

    doc_ids = []
    for res in results:
        a_tag = res.find("a", href=True)
        if a_tag:
            match = re.search(SEARCH_REGEX.replace('{page_doc_type}', law_or_jud_page_doc), a_tag['href'])
            if match:
                doc_ids.append(match.group(1))
    return doc_ids
def load_id_set(file_path):
    return set(Path(file_path).read_text().splitlines()) if Path(file_path).exists() else set()
def append_id(file_path, doc_id):
    with open(file_path, "a") as f:
        f.write(f"{doc_id}\n")
def fetch_and_save_text(doc_id, output_dir, downloaded_path, failed_path, law_or_jud_page):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # We no longer need to check if already downloaded here since we filter beforehand
    # Return codes: 0 = new download, 1 = error

    doc_url = f"{BASE_URL}/doc/{doc_id}/"

    try:
        response = requests.get(doc_url, headers=get_headers(), timeout=20)
        if response.status_code != 200:
            print(f"[x] Failed to fetch {doc_id}: HTTP {response.status_code}")
            append_id(failed_path, doc_id)
            return False

        soup = BeautifulSoup(response.text, "html.parser")

        if law_or_jud_page == 'law page':
            law_or_jud_page_doc = 'akoma-ntoso'
        else:
            law_or_jud_page_doc = 'judgments'
        judgment_div = soup.find("div", class_=law_or_jud_page_doc)
        if not judgment_div:
            print(f"[x] Judgment not found for doc_id={doc_id}")
            append_id(failed_path, doc_id)
            return False

        for bad in judgment_div.select(".ad_doc, .hidden_text"):
            bad.decompose()

        clean_html = str(judgment_div)
        plain_text = pypandoc.convert_text(clean_html, 'plain', format='html')
        plain_text = re.sub(r'\n{2,}', '\n', plain_text)

        out_path = output_dir / f"{doc_id}.txt"
        out_path.write_text(plain_text.strip(), encoding='utf-8')
        append_id(downloaded_path, doc_id)
        print(f"[✓] Saved: {out_path}")
        return True

    except Exception as e:
        print(f"[!] Exception for doc_id={doc_id}: {e}")
        append_id(failed_path, doc_id)
        return False
def scrape_year_page(url, output_dir, downloaded_path, failed_path, law_or_jud_page, month_doc_limit=None):
    """Scrape a single search results page.

    Returns a tuple: (has_results: bool, downloaded_count: int)
    """
    print(f"[*] Scraping page: {url}")
    try:
        response = requests.get(url, headers=get_headers(), timeout=15)
    except Exception as e:
        print(f"[!] Request failed: {e}")
        return False, 0

    if response.status_code != 200:
        print(f"[x] Failed to load search page (status={response.status_code})")
        time.sleep(2)
        return False, 0

    doc_ids = extract_doc_ids(response.text, law_or_jud_page)

    if not doc_ids:
        print("[!] No more results on this page.")
        return False, 0

    # Load all downloaded IDs once
    downloaded_ids = load_id_set(downloaded_path)

    # Filter out already downloaded documents
    new_doc_ids = [doc_id for doc_id in doc_ids if doc_id not in downloaded_ids]

    if not new_doc_ids:
        print(f"[*] All {len(doc_ids)} documents already downloaded on this page")
        return True, 0

    print(f"[+] Found {len(new_doc_ids)} new documents out of {len(doc_ids)} total")

    downloaded_count = 0
    # How many we are allowed to download from this page (may be limited by remaining monthly quota)
    allowed = month_doc_limit if month_doc_limit is not None else len(new_doc_ids)

    for i, doc_id in enumerate(new_doc_ids):
        if downloaded_count >= allowed:
            break
        success = fetch_and_save_text(doc_id, output_dir, downloaded_path, failed_path, law_or_jud_page)
        if success:
            downloaded_count += 1
            # cooling and per-download delay
            if downloaded_count % 10 == 0:
                print("[⏱] Cooling down...")
                time.sleep(10)
            time.sleep(2)
        else:
            # On failure, wait a bit before next
            time.sleep(2)

    return True, downloaded_count
def retry_failed_downloads(base_output_dir):
    print("\n[♻] Retrying failed downloads...")
    for path in Path(base_output_dir).rglob("failed_ids.txt"):
        output_dir = path.parent
        downloaded_path = output_dir / "downloaded_ids.txt"
        failed_ids = load_id_set(path)
        success_ids = set()
        for doc_id in failed_ids:
            fetch_and_save_text(doc_id, output_dir, downloaded_path, path)
            success_ids.add(doc_id)
            time.sleep(5)
        remaining_ids = failed_ids - load_id_set(downloaded_path)
        path.write_text("\n".join(remaining_ids))

def main(key, law_or_jud_page, start_year=None, start_month=None, start_page=None):
    if law_or_jud_page == 'law page':
        value = law_data[key]
    else:
        value = jud_data[key]
    
    full_start_year, end_year = PAGE_DATA[key]
    # If resuming, use the provided start year, otherwise use the one from PAGE_DATA
    start_year = start_year if start_year is not None else full_start_year

    # Convert key for directory name only, keep original key for state saving
    dir_key = key.lower().replace(" ", "_")
    base_dir = RESULT_BASE_DIR / dir_key
    os.makedirs(base_dir, exist_ok=True)
    for year in range(start_year, end_year + 1):
        # If resuming, start from the saved month, otherwise start from 1
        month_range = range(start_month if year == start_year and start_month is not None else 1, 13)
        total_docs = 0
        for month in month_range:
            if CONDITIONAL_SEARCH != -1 and year == start_year and month < CONDITIONAL_SEARCH:
                continue
            month_dir = base_dir / f"{year}/{month}"
            month_dir.mkdir(parents=True, exist_ok=True)
            downloaded_path = month_dir / "downloaded_ids.txt"
            failed_path = month_dir / "failed_ids.txt"

            # If resuming, start from the saved page, otherwise start from 0
            page_range = range(start_page if year == start_year and month == start_month and start_page is not None else 0, 50)

            # Compute remaining allowed downloads for this month (cap = 200)
            try:
                downloaded_ids_now = load_id_set(downloaded_path)
                remaining_allowed = max(0, 200 - len(downloaded_ids_now))
            except Exception:
                remaining_allowed = 200

            if remaining_allowed <= 0:
                print(f"[*] Monthly cap already reached for {month_dir}")
            else:
                for page_num in page_range:
                    if (month == 2 and (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0))):
                        total_days = 29
                    else:
                        total_days = month_days[month]
                    page_url = PAGE_TYPE_URL.replace("{DOC_TYPE}", value)
                    search_url = (
                        f"{BASE_URL}/{page_url}"
                        f"fromdate:1-{month}-{year}%20todate:%20{total_days}-{month}-{year}&pagenum={page_num}"
                    )
                    try:
                        has_results, downloaded_here = scrape_year_page(search_url, month_dir, downloaded_path, failed_path, law_or_jud_page, month_doc_limit=remaining_allowed)
                    except KeyboardInterrupt:
                        # Save state with original key name, not the directory name
                        save_state({'key': key if not key.endswith('_act') else key.replace('_', ' ').title(), 'law_or_jud_page': law_or_jud_page, 'year': year, 'month': month, 'page_num': page_num})
                        raise
                    if not has_results:
                        break
                    remaining_allowed -= downloaded_here
                    if remaining_allowed <= 0:
                        print(f"[!] Reached monthly cap of 200 documents for {month_dir}")
                        break
                    time.sleep(5)
            
            # Reset start_page for the next month
            start_page = 0

            if len(os.listdir(month_dir))==0:
                os.rmdir(month_dir)
            else:
                total_docs += 1
        
        # Reset start_month for the next year
        start_month = 1

        year_dir = base_dir / f"{year}"
        if len(os.listdir(year_dir))==0:
            os.rmdir(year_dir)


def run_scraper(process_all=False, ignore_state=False):
    """Run the scraper across keys.

    Args:
        process_all (bool): If True, iterate all keys; otherwise stop after the first key (original behavior).
        ignore_state (bool): If True, ignore any saved state file and start fresh.
    """
    state = None if ignore_state else load_state()

    # Determine which dictionary to iterate over
    target_data = law_data  # Default to laws
    if state and state.get('law_or_jud_page') == 'judgment page':
        target_data = jud_data

    keys_to_scrape = list(target_data.keys())
    start_key = state['key'] if state else keys_to_scrape[0]

    try:
        # Find the starting point in the keys list
        start_index = keys_to_scrape.index(start_key)
    except ValueError:
        print(f"[x] Saved key '{start_key}' not found. Starting from the beginning.")
        start_index = 0

    for i in range(start_index, len(keys_to_scrape)):
        key = keys_to_scrape[i]
        law_or_jud_page = 'law page' if target_data is law_data else 'judgment page'

        print(f"[*] Scraping {key}...")

        if state and key == state.get('key'):
            # If we are resuming, pass the specific start points
            main(key, law_or_jud_page, state.get('year'), state.get('month'), state.get('page_num'))
            # After resuming, clear the state for the next item
            state = None
        else:
            # Otherwise, start from the beginning for this key
            main(key, law_or_jud_page)

        # Honor process_all flag. Default behavior remains to process only one key.
        if not process_all:
            break

    # If we finished successfully, remove the state file
    if STATE_FILE.exists():
        print("[*] Scraping finished. Removing state file.")
        os.remove(STATE_FILE)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="IndianKanoon scraper (judgments & laws).")
    parser.add_argument("--mode", choices=["judgment", "law", "both"], default="law",
                        help="Which dataset to operate on (default: law)")
    parser.add_argument("--key", help="Exact key name from the data dict to scrape (e.g. 'Bombay High Court')")
    parser.add_argument("--start-year", type=int, help="Start year to resume from for a specific key")
    parser.add_argument("--start-month", type=int, choices=range(1,13), help="Start month (1-12)")
    parser.add_argument("--start-page", type=int, help="Start page number for the search results")
    parser.add_argument("--no-state", action="store_true", help="Ignore saved state file and start fresh")
    parser.add_argument("--process-all", action="store_true", help="Process all keys instead of stopping after the first")
    parser.add_argument("--retry-failed", action="store_true", help="Retry failed downloads in result directories and exit")
    parser.add_argument("--list-keys", action="store_true", help="List available keys for the chosen mode and exit")

    args = parser.parse_args()

    # If user only wants to retry failed downloads
    if args.retry_failed:
        retry_failed_downloads(RESULT_BASE_DIR)
        sys.exit(0)

    # Determine selected data set
    selected_data = law_data  # Default to law data
    if args.mode == 'judgment':
        selected_data = jud_data
    elif args.mode == 'both':
        selected_data = law_data  # Start with law data

    if args.list_keys:
        print("Available keys:")
        for k in selected_data.keys():
            print(" -", k)
        sys.exit(0)

    # If a specific key is requested, validate and run only that
    if args.key:
        if args.key not in selected_data:
            print(f"[x] Key '{args.key}' not found for mode '{args.mode}'. Use --list-keys to see available keys.")
            sys.exit(1)

        law_or_jud_page = 'law page' if args.mode == 'law' else 'judgment page'
        try:
            main(args.key, law_or_jud_page, args.start_year, args.start_month, args.start_page)
        except KeyboardInterrupt:
            save_state({'key': args.key, 'law_or_jud_page': law_or_jud_page, 'year': args.start_year, 'month': args.start_month, 'page_num': args.start_page})
            print("\n[!] Interrupted by user. State saved.")
        sys.exit(0)

    # No specific key: run the multi-key runner
    try:
        run_scraper(process_all=args.process_all, ignore_state=args.no_state)
    except KeyboardInterrupt:
        print("\n[!] Scraping interrupted by user. Exiting.")
    # for key in law_data.keys():
    #     print(f"[*] Scraping {key}...")
    #     main(key, 'law page')

    # for key in jud_data.keys():
    #     print(f"[*] Scraping {key}...")
    #     main(key, 'judgment page')
    #     break