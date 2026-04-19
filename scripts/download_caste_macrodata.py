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
OUTPUT_FILE = OUTPUT_DIR / "nepal_caste_ethnicity_macrodata.json"

def fetch_caste_data(province_id, district_id, municipality_id):
    """Fetch caste/ethnicity macrodata for a specific municipality."""
    url = f"{API_BASE}/population/caste?province={province_id}&district={district_id}&municipality={municipality_id}"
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

def main():
    print("=" * 60)
    print("Nepal Census Caste & Ethnicity Macrodata Downloader")
    print("=" * 60)
    
    # Load the municipality IDs mapping downloaded from GitHub
    try:
        with open(MAPPING_FILE, 'r', encoding='utf-8') as f:
            mapping = json.load(f)
    except FileNotFoundError:
        print(f"Mapping file {MAPPING_FILE} not found. Please run the previous script to download it.")
        return

    all_data = {
        "metadata": {
            "source": "Nepal Census API (censusapi.cbs.gov.np)",
            "content": "Caste and Ethnicity Population Macrodata by Municipality",
            "extracted_via": "Undocumented REST API Endpoints"
        },
        "districts": {}
    }

    total_districts = len(mapping)
    print(f"Found {total_districts} districts in mapping.")
    
    # Iterate through all provinces, districts, and municipalities
    for dist_idx, (district_name, dist_info) in enumerate(mapping.items()):
        province_id = dist_info.get("province")
        district_id = dist_info.get("id")
        municipalities = dist_info.get("municipalities", {})
        
        print(f"\nProcessing District ({dist_idx+1}/{total_districts}): {district_name}")
        
        district_caste_data = {}
        
        for mun_name, mun_id in municipalities.items():
            print(f"  Fetching Municipality: {mun_name} (ID: {mun_id})...")
            
            caste_data = fetch_caste_data(province_id, district_id, mun_id)
            if caste_data:
                # Structure the data cleanly
                categories = caste_data.get('categories', [])
                count_series = caste_data.get('countSeries', [])
                
                # Extract the 'Both sexes' total counts for each caste
                both_sexes_counts = []
                for series in count_series:
                    if series.get('name') == 'Both sexes':
                        both_sexes_counts = series.get('data', [])
                        break
                
                if categories and both_sexes_counts:
                    # Create a clean dictionary mapping caste name -> population count
                    mun_caste_dict = dict(zip(categories, both_sexes_counts))
                    district_caste_data[mun_name] = mun_caste_dict
                else:
                    district_caste_data[mun_name] = "No detailed caste data returned"
            else:
                district_caste_data[mun_name] = "Failed to fetch data"
                
            time.sleep(0.5) # Be gentle on the API
            
        all_data["districts"][district_name] = district_caste_data
        
        # Save incrementally to avoid losing data if the script fails midway
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
            json.dump(all_data, f, ensure_ascii=False, indent=2)

    print(f"\nSuccessfully downloaded all caste and ethnicity macrodata to {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
