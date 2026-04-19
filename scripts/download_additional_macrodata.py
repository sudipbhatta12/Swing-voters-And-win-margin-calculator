import urllib.request
import json
import ssl
import time
import os
from pathlib import Path

# Setup SSL to bypass invalid certs on censusapi.cbs.gov.np
ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

API_BASE = "https://censusapi.cbs.gov.np/api/v1"
MAPPING_FILE = "census_id_mapping.json"
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "website" / "data"
OUTPUT_FILE = OUTPUT_DIR / "nepal_additional_macrodata.json"

# Endpoints we discovered that we want to download
TARGET_ENDPOINTS = {
    "religion": "population/religion",
    "mother_tongue": "population/mother-tongue",
    "marital_status": "population/marital-status",
    "literacy": "literacy/highlight"
}

def fetch_data(endpoint, province_id, district_id, municipality_id):
    """Fetch macrodata from a specific endpoint for a municipality."""
    url = f"{API_BASE}/{endpoint}?province={province_id}&district={district_id}&municipality={municipality_id}"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=10) as r:
            if r.getcode() == 200:
                data = json.loads(r.read())
                if data.get('success'):
                    return data.get('data')
    except Exception as e:
        print(f"Error fetching {url}: {e}")
    return None

def process_caste_like_data(api_data):
    """Helper to process data structures similar to the caste endpoint."""
    if not api_data: return None
    categories = api_data.get('categories', [])
    count_series = api_data.get('countSeries', [])
    
    # Extract the 'Both sexes' / 'Total' counts
    target_counts = []
    for series in count_series:
        name = series.get('name', '').lower()
        if 'both sexes' in name or 'total' in name:
            target_counts = series.get('data', [])
            break
            
    if categories and target_counts:
        return dict(zip(categories, target_counts))
    return None

def process_literacy_data(api_data):
    """Helper to process the literacy/highlight endpoint."""
    if not api_data: return None
    # Literacy API often returns a list of objects or different structure
    # Based on our fuzzer, keys might be: read_write, read_only, no_read_write, total
    try:
        if isinstance(api_data, list) and len(api_data) > 0:
            for item in api_data:
                if str(item.get('sex_name', '')).lower() == 'total' or 'total' in str(item.get('sex', '')).lower() or item.get('sex_name') == 'Total':
                    return {
                        "read_write": item.get("read_write", 0),
                        "read_only": item.get("read_only", 0),
                        "cannot_read_write": item.get("no_read_write", 0),
                        "total": item.get("total", 0)
                    }
            # Fallback to first item
            item = api_data[0]
            return {
                "read_write": item.get("read_write", 0),
                "read_only": item.get("read_only", 0),
                "cannot_read_write": item.get("no_read_write", 0),
                "total": item.get("total", 0)
            }
        elif isinstance(api_data, dict):
            return {
                "read_write": api_data.get("read_write", 0),
                "read_only": api_data.get("read_only", 0),
                "cannot_read_write": api_data.get("no_read_write", 0),
                "total": api_data.get("total", 0)
            }
    except Exception as e:
        print(f"Error parsing literacy: {e}")
    return None

def main():
    print("=" * 60)
    print("Nepal Census Additional Macrodata Downloader")
    print("=" * 60)
    
    try:
        with open(MAPPING_FILE, 'r', encoding='utf-8') as f:
            mapping = json.load(f)
    except FileNotFoundError:
        print(f"Mapping file {MAPPING_FILE} not found.")
        return

    all_data = {
        "metadata": {
            "source": "Nepal Census API (censusapi.cbs.gov.np)",
            "content": "Religion, Language, Marital Status, Literacy by Municipality",
        },
        "districts": {}
    }

    total_districts = len(mapping)
    for dist_idx, (district_name, dist_info) in enumerate(mapping.items()):
        province_id = dist_info.get("province")
        district_id = dist_info.get("id")
        municipalities = dist_info.get("municipalities", {})
        
        print(f"\nProcessing District ({dist_idx+1}/{total_districts}): {district_name}")
        
        district_data = {}
        
        for mun_name, mun_id in municipalities.items():
            mun_data = {}
            
            # Fetch Religion
            rel_data = fetch_data(TARGET_ENDPOINTS["religion"], province_id, district_id, mun_id)
            mun_data["religion"] = process_caste_like_data(rel_data)
            time.sleep(0.2)
            
            # Fetch Mother Tongue
            lang_data = fetch_data(TARGET_ENDPOINTS["mother_tongue"], province_id, district_id, mun_id)
            mun_data["mother_tongue"] = process_caste_like_data(lang_data)
            time.sleep(0.2)
            
            # Fetch Marital Status
            mar_data = fetch_data(TARGET_ENDPOINTS["marital_status"], province_id, district_id, mun_id)
            mun_data["marital_status"] = process_caste_like_data(mar_data)
            time.sleep(0.2)
            
            # Fetch Literacy
            lit_data = fetch_data(TARGET_ENDPOINTS["literacy"], province_id, district_id, mun_id)
            mun_data["literacy"] = process_literacy_data(lit_data)
            time.sleep(0.2)
            
            district_data[mun_name] = mun_data
            
        all_data["districts"][district_name] = district_data
        
        # Save incrementally
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
            json.dump(all_data, f, ensure_ascii=False, indent=2)

    print(f"\nSuccessfully downloaded additional macrodata to {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
