import json
import os
import glob

# File Paths
CONSTITUENCY_DIR = 'c:/Users/Man In Black/Downloads/folder/Swing-Voter-Analysis/website/data/constituencies'
MASTER_FILE = 'c:/Users/Man In Black/Downloads/folder/RSP_Constituency_Data.json'
MAP_FILE = 'nepali_to_english_muni_map.json'

CASTE_DATA_FILE = 'c:/Users/Man In Black/Downloads/folder/Swing-Voter-Analysis/website/data/nepal_caste_ethnicity_macrodata.json'
ADDITIONAL_DATA_FILE = 'c:/Users/Man In Black/Downloads/folder/Swing-Voter-Analysis/website/data/nepal_additional_macrodata.json'

district_aliases = {
    "Eastern Rukum": "Rukum (East)",
    "Western Rukum": "Rukum (West)",
    "Parasi": "Nawalparasi (West)",
    "Nawalpur": "Nawalparasi (East)",
    "Chitwan": "Chitawan"
}

def load_json(filepath):
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return {}

def merge_counts(dest, source):
    """Deeply sum numerical counts from source into dest dictionary."""
    for key, val in source.items():
        if isinstance(val, dict):
            if key not in dest:
                dest[key] = {}
            merge_counts(dest[key], val)
        elif isinstance(val, (int, float)):
            dest[key] = dest.get(key, 0) + val
            
def get_census_data_for_local_levels(district, local_levels, translation_map, caste_db, addl_db):
    """Aggregate all 4 census axes into one payload for the given local levels"""
    census_dist = district_aliases.get(district, district)
    aggregated = {
        "caste_and_ethnicity": {},
        "religion": {},
        "mother_tongue": {},
        "marital_status": {},
        "literacy": {}
    }
    
    # Safety Check
    if census_dist not in caste_db.get('districts', {}):
        return aggregated
        
    for ll in local_levels:
        english_name = translation_map.get(ll)
        if not english_name or english_name == 'NOT_FOUND':
            # Try direct match
            english_name = ll
            
        # Get from caste dataset
        caste_muni_data = caste_db['districts'][census_dist].get(english_name, {})
        merge_counts(aggregated['caste_and_ethnicity'], caste_muni_data)
        
        # Get from additional datasets
        addl_muni_data = addl_db['districts'].get(census_dist, {}).get(english_name, {})
        merge_counts(aggregated['religion'], addl_muni_data.get('religion', {}))
        merge_counts(aggregated['mother_tongue'], addl_muni_data.get('mother_tongue', {}))
        merge_counts(aggregated['marital_status'], addl_muni_data.get('marital_status', {}))
        merge_counts(aggregated['literacy'], addl_muni_data.get('literacy', {}))

    # Calculate some helper fields to power the UI easily
    aggregated['total_ethnic_groups'] = len(aggregated['caste_and_ethnicity'])
    return aggregated

def main():
    print("Loading data...")
    translation_map = load_json(MAP_FILE)
    caste_db = load_json(CASTE_DATA_FILE)
    addl_db = load_json(ADDITIONAL_DATA_FILE)

    if not translation_map:
        print("ERROR: nepali_to_english_muni_map.json not found! Translation script failed.")
        return

    print("Updating original RSP_Constituency_Data.json (Master)...")
    master_data = load_json(MASTER_FILE)
    if isinstance(master_data, list):
        for entry in master_data:
            # DELETE old MOCK data
            if 'census' in entry:
                del entry['census']
                
            district = entry.get('district', '').split(' ')[0] # E.g., "कालिकोट (Kalikot)" -> "कालिकोट". Wait!
            # The master file district name is "कालिकोट (Kalikot)"
            # we need exact english name. It's inside parentheses.
            import re
            m = re.search(r'\((.*?)\)', entry.get('district', ''))
            en_district = m.group(1) if m else district
            
            # Local levels in master file are dicts: {"name": "खाँडाचक्र नगरपालिका", "wards": [1,2,3]}
            local_levels = [ll['name'] for ll in entry.get('local_levels', []) if isinstance(ll, dict)]
            
            # Aggregate newly fetched real Census data
            census_macrodata = get_census_data_for_local_levels(en_district, local_levels, translation_map, caste_db, addl_db)
            entry['census_macrodata'] = census_macrodata

        with open(MASTER_FILE, 'w', encoding='utf-8') as f:
            json.dump(master_data, f, ensure_ascii=False, indent=2)
        print("Master file updated successfully.")

    print("\nUpdating individual 165 Constituency JSON files...")
    files = glob.glob(os.path.join(CONSTITUENCY_DIR, "*.json"))
    updated_count = 0
    for file in files:
        if 'index.json' in file: continue
        
        data = load_json(file)
        
        # 1. Strip ALL old/mock data keys per user request
        keys_to_delete = ['census_2082', 'census_2078', 'census']
        for k in keys_to_delete:
            if k in data:
                del data[k]
                
        # 2. Get English District Name and Local levels
        en_district = data.get('district')
        local_levels = data.get('local_levels', [])
        
        if not en_district or not local_levels:
            continue
            
        # 3. Aggregate Real data
        census_macrodata = get_census_data_for_local_levels(en_district, local_levels, translation_map, caste_db, addl_db)
        data['census_macrodata'] = census_macrodata
        
        # Write back
        with open(file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        updated_count += 1
        
    print(f"Update complete. Rewrote {updated_count} individual constituency files.")

if __name__ == "__main__":
    main()
