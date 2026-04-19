#!/usr/bin/env python3
"""
FAST Master Rebuild - uses Excel mapping + statistics.json (no CSV parsing)
1. Parse authoritative Excel → rebuild constituency_local_level_mapping.json
2. Map Excel district names ↔ JSON district names ↔ raw data folder names
3. Use statistics.json by_ward for voter counts (FAST)
4. Update all constituency JSON files
"""
import json, os, glob, re, sys
import openpyxl
from collections import defaultdict

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')
RAW_DIR = r'c:\Users\Man In Black\Downloads\folder\data'
EXCEL_FILE = r'c:\Users\Man In Black\Downloads\folder\RSP_Constituency_Census_Data 22_Local Level Mapping.xlsx'
MAPPING_FILE = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituency_local_level_mapping.json')

PRESERVE_FIELDS = {
    'province', 'district', 'constituency', 'local_levels',
    'rsp_members', 'election_2079', 'path_to_victory',
    'candidates', 'candidate_profiles', 'census_data',
    'ses_migration', 'demographic_profile'
}

# Excel English names → JSON file English names (the mismatches)
EXCEL_TO_JSON = {
    'Chitwan': 'Chitawan',
    'Dhanusha': 'Dhanusa',
    'Kapilvastu': 'Kapilbastu',
    'Nawalparasi East': 'Nawalpur',
    'Nawalparasi West': 'Parasi',
    'Rukum East': 'Eastern Rukum',
    'Rukum West': 'Western Rukum',
    'Tehrathum': 'Terhathum',
}

def find_raw_district_folders():
    folders = {}
    for prov in range(1, 8):
        prov_dir = os.path.join(RAW_DIR, f'Province_{prov}')
        if not os.path.isdir(prov_dir):
            continue
        for dist_ne in os.listdir(prov_dir):
            dist_path = os.path.join(prov_dir, dist_ne)
            if os.path.isdir(dist_path):
                stats_file = os.path.join(dist_path, 'statistics.json')
                folders[dist_ne] = (prov, dist_path, stats_file)
    return folders

def extract_english(text):
    if not text:
        return ''
    m = re.search(r'\(([^)]+)\)', text)
    return m.group(1).strip() if m else text.strip()

# ══════════════════════════════════════════════════════════
# STEP 1: Parse Excel
# ══════════════════════════════════════════════════════════
print("=== STEP 1: Parse Excel ===")
wb = openpyxl.load_workbook(EXCEL_FILE)
ws = wb['Sheet1']

excel_mapping = {}
district_ne_to_eng = {}

for row in ws.iter_rows(min_row=2, values_only=True):
    prov_ne, dist_ne_full, const_num, ll_ne, wards_str, candidate = row
    if not dist_ne_full or not const_num or not ll_ne:
        continue
    
    eng_dist = extract_english(str(dist_ne_full))
    const_num = str(int(const_num)) if isinstance(const_num, (int, float)) else str(const_num)
    ne_name = re.sub(r'\s*\([^)]*\)\s*', '', str(dist_ne_full)).strip()
    district_ne_to_eng[ne_name] = eng_dist
    
    json_dist = EXCEL_TO_JSON.get(eng_dist, eng_dist)
    
    wards = []
    if wards_str:
        for w in str(wards_str).split(','):
            w = w.strip()
            if w.isdigit():
                wards.append(int(w))
    
    if json_dist not in excel_mapping:
        excel_mapping[json_dist] = {}
    if const_num not in excel_mapping[json_dist]:
        excel_mapping[json_dist][const_num] = {'ne_munis': {}, 'candidate': ''}
    
    ne_muni = ll_ne.strip()
    excel_mapping[json_dist][const_num]['ne_munis'][ne_muni] = wards
    excel_mapping[json_dist][const_num]['candidate'] = str(candidate).strip() if candidate else ''

total_const = sum(len(v) for v in excel_mapping.values())
print(f"  Districts: {len(excel_mapping)}, Constituencies: {total_const}")

# Save rebuilt mapping
new_mapping = {}
for json_dist, const_map in excel_mapping.items():
    new_mapping[json_dist] = {}
    for const_num, data in const_map.items():
        new_mapping[json_dist][const_num] = {
            'local_levels': list(data['ne_munis'].keys()),
            'local_level_wards': data['ne_munis'],
            'rsp_candidate': data['candidate']
        }

with open(MAPPING_FILE, 'w', encoding='utf-8') as f:
    json.dump(new_mapping, f, ensure_ascii=False, indent=2)
print(f"  Saved mapping")

# ══════════════════════════════════════════════════════════
# STEP 2: Map raw data folders to JSON district names
# ══════════════════════════════════════════════════════════
print("\n=== STEP 2: Map raw folders ===")
raw_folders = find_raw_district_folders()

ne_dist_to_json = {}
for ne_name, eng_name in district_ne_to_eng.items():
    json_name = EXCEL_TO_JSON.get(eng_name, eng_name)
    for folder_name in raw_folders:
        if ne_name == folder_name or ne_name in folder_name or folder_name in ne_name:
            ne_dist_to_json[folder_name] = json_name
            break

# Fallback: use old ne_to_eng_mapping for any unmatched
try:
    with open(os.path.join(SCRIPT_DIR, 'ne_to_eng_mapping.json'), encoding='utf-8') as f:
        old_ne_eng = json.load(f)
    for eng_dist in old_ne_eng:
        for folder_name in raw_folders:
            if folder_name not in ne_dist_to_json:
                dist_path = raw_folders[folder_name][1]
                for m_name in os.listdir(dist_path):
                    if m_name in old_ne_eng.get(eng_dist, {}):
                        ne_dist_to_json[folder_name] = eng_dist
                        break
except:
    pass

print(f"  Mapped {len(ne_dist_to_json)}/{len(raw_folders)} folders")
unmapped = [f for f in raw_folders if f not in ne_dist_to_json]
if unmapped:
    print(f"  Unmapped: {unmapped}")

# ══════════════════════════════════════════════════════════
# STEP 3: Load stats and calculate totals (FAST - just JSON reads)
# ══════════════════════════════════════════════════════════
print("\n=== STEP 3: Calculate totals from statistics.json ===")

constituency_totals = {}

for folder_name, (prov, dist_path, stats_file) in raw_folders.items():
    json_dist = ne_dist_to_json.get(folder_name)
    if not json_dist or not os.path.exists(stats_file):
        continue
    
    with open(stats_file, encoding='utf-8') as f:
        stats = json.load(f)
    
    by_ward = stats.get('by_ward', {})
    station_breakdown = stats.get('station_breakdown', [])
    
    # Process each constituency in this district
    if json_dist not in excel_mapping:
        continue
    
    for const_num, data in excel_mapping[json_dist].items():
        total = 0
        valid_pairs = set()
        
        for ne_muni, wards in data['ne_munis'].items():
            for w in wards:
                key = f"{ne_muni}_{w}"
                total += by_ward.get(key, 0)
                valid_pairs.add((ne_muni, str(w)))
        
        # Get matching stations
        stations = [s for s in station_breakdown 
                   if (s.get('region', ''), str(s.get('ward', ''))) in valid_pairs]
        
        male = sum(s.get('male', 0) for s in stations)
        female = sum(s.get('female', 0) for s in stations)
        
        constituency_totals[(json_dist, const_num)] = {
            'total': total, 'male': male, 'female': female,
            'stations': stations, 'local_levels': list(data['ne_munis'].keys())
        }

print(f"  Calculated for {len(constituency_totals)} constituencies")

# ══════════════════════════════════════════════════════════
# STEP 4: Write updated JSONs
# ══════════════════════════════════════════════════════════
print("\n=== STEP 4: Writing constituency files ===")

updated = exact = 0
errors = []
national = 0

for filepath in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(filepath))[0]
    if bn == 'index':
        continue
    
    with open(filepath, encoding='utf-8') as f:
        existing = json.load(f)
    
    if not isinstance(existing, dict):
        continue
    
    dist = existing.get('district', '')
    const = str(existing.get('constituency', ''))
    old_total = existing.get('total_voters', 0)
    
    ct = constituency_totals.get((dist, const))
    if not ct or ct['total'] == 0:
        errors.append(bn)
        national += old_total
        continue
    
    new_data = {}
    for key in existing:
        if key in PRESERVE_FIELDS:
            new_data[key] = existing[key]
    
    new_data['local_levels'] = ct['local_levels']
    new_data['total_voters'] = ct['total']
    new_data['total_male'] = ct['male']
    new_data['total_female'] = ct['female']
    
    station_entries = []
    for s in ct['stations']:
        station_entries.append({
            'name': s.get('name', ''),
            'municipality': s.get('region', ''),
            'ward': str(s.get('ward', '')),
            'total': s.get('total', 0),
            'male': s.get('male', 0),
            'female': s.get('female', 0),
        })
    new_data['polling_stations'] = station_entries
    
    for key in PRESERVE_FIELDS:
        if key in existing and key not in new_data:
            new_data[key] = existing[key]
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(new_data, f, ensure_ascii=False, indent=2)
    
    diff = ct['total'] - old_total
    national += ct['total']
    pct = f"{diff/old_total*100:+.1f}%" if old_total else "N/A"
    if abs(diff) < 5:
        exact += 1
        status = "✅"
    else:
        status = "🔄"
    print(f"  {status} {bn}: {old_total:,} → {ct['total']:,} ({pct}) [{len(ct['stations'])} stations]")
    updated += 1

print(f"\n=== RESULTS ===")
print(f"Updated: {updated}, Exact: {exact}")
print(f"Errors: {len(errors)} - {errors}")
print(f"National total: {national:,}")
