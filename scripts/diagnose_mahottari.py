#!/usr/bin/env python3
"""Diagnose the reassignment pipeline for Mahottari_4."""
import json, os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')
MAPPING_FILE = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituency_local_level_mapping.json')
CENSUS_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'census')

# Load the authoritative mapping
with open(MAPPING_FILE, encoding='utf-8') as f:
    ll_mapping = json.load(f)

# Check if Mahottari is in the mapping
print("Districts in mapping:", list(ll_mapping.keys())[:10])
mahottari_map = ll_mapping.get('Mahottari', {})
print(f"\nMahottari constituencies in mapping: {list(mahottari_map.keys())}")

const4 = mahottari_map.get('4', None)
if not const4:
    print("ERROR: Mahottari constituency 4 not found in mapping!")
else:
    auth_ll_wards = const4.get('local_level_wards', {})
    print(f"\nMahottari-4 authoritative local_level_wards ({len(auth_ll_wards)} LLs):")
    for ne_name, wards in auth_ll_wards.items():
        print(f"  '{ne_name}' -> wards: {wards}")

# Now check the Nepali->English name mapping
# This is built in generate_briefings.py from census data
# Let's check what census_id_mapping has
mapping_file = os.path.join(SCRIPT_DIR, 'census_id_mapping.json')
if os.path.exists(mapping_file):
    with open(mapping_file, encoding='utf-8') as f:
        census_map = json.load(f)
    print(f"\nCensus ID mapping entries: {len(census_map)}")
    # Check Mahottari entries
    maho_entries = {k: v for k, v in census_map.items() if 'Mahottari' in str(v) or 'mahottari' in k.lower()}
    print(f"Mahottari-related entries: {len(maho_entries)}")
    for k, v in list(maho_entries.items())[:5]:
        print(f"  {k}: {v}")

# Check the constituency JSON itself for the ne->eng mapping
with open(os.path.join(CONST_DIR, 'Mahottari_4.json'), encoding='utf-8') as f:
    d = json.load(f)
stations = d.get('polling_stations', [])
muni_names = set(s.get('municipality', '') for s in stations)
print(f"\nMunicipality names in Mahottari_4 stations (English): {sorted(muni_names)}")

# Now compare: do the Nepali LL names in the mapping match anything?
if const4:
    for ne_name in auth_ll_wards.keys():
        print(f"\n  Looking up Nepali LL name: '{ne_name}'")
        # Check if any english name contains similar text
        for eng_name in sorted(muni_names):
            print(f"    vs English station municipality: '{eng_name}'")
