#!/usr/bin/env python3
"""
Compare EC municipality data against our constituency data.
The EC data has Nepali district names → Nepali municipality names → ward counts.
We need to match these against our English-named constituency data.
"""
import json, os, glob
from collections import defaultdict

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')
EC_FILE = os.path.join(SCRIPT_DIR, 'ec_municipality_data.json')
NE_ENG_FILE = os.path.join(SCRIPT_DIR, 'ne_to_eng_mapping.json')
MAPPING_FILE = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituency_local_level_mapping.json')

with open(EC_FILE, encoding='utf-8') as f:
    ec_data = json.load(f)
with open(NE_ENG_FILE, encoding='utf-8') as f:
    ne_eng_map = json.load(f)
with open(MAPPING_FILE, encoding='utf-8') as f:
    ll_mapping = json.load(f)

# Build Nepali district name → English district name mapping
# The EC data uses Nepali district names, our data uses English
# We can match by comparing municipality counts and ward counts

# First, let's see what district names we have in EC vs our data
print("=== EC VS OUR DATA: WARD COUNT COMPARISON ===\n")

# Our data: district → {muni → ward_set from station data}
our_data = {}
for filepath in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(filepath))[0]
    if bn == 'index': continue
    d = json.load(open(filepath, encoding='utf-8'))
    if not isinstance(d, dict): continue
    dist = d.get('district', '')
    if dist not in our_data:
        our_data[dist] = {'munis': defaultdict(set), 'total_voters': 0, 'constituencies': {}}
    for s in d.get('polling_stations', []):
        muni = s.get('municipality', '')
        ward = str(s.get('ward', ''))
        our_data[dist]['munis'][muni].add(ward)
    our_data[dist]['total_voters'] += d.get('total_voters', 0)
    our_data[dist]['constituencies'][str(d.get('constituency', ''))] = {
        'voters': d.get('total_voters', 0),
        'stations': len(d.get('polling_stations', []))
    }

# Match EC Nepali dist names to our English dist names by using ne_eng_map
# The ne_eng_map has {eng_district: {nepali_muni: english_muni}}
# We need the reverse: map from nepali district name to english district name

# Try to match EC districts to our districts by municipality overlap
ec_to_eng_dist = {}
for ec_dist_ne, ec_munis in ec_data.items():
    ec_muni_names = set(ec_munis.keys())
    best_match = None
    best_overlap = 0
    
    for eng_dist, ne_eng in ne_eng_map.items():
        # ne_eng is {nepali_name: english_name}
        overlap = len(ec_muni_names & set(ne_eng.keys()))
        if overlap > best_overlap:
            best_overlap = overlap
            best_match = eng_dist
    
    if best_match and best_overlap > 0:
        ec_to_eng_dist[ec_dist_ne] = best_match

# Compare district-level ward counts
print(f"{'District':<25} {'EC Munis':>8} {'Our Munis':>9} {'EC Wards':>8} {'Our Wards':>9}")
print("-" * 65)

ec_total_munis = 0
ec_total_wards = 0
our_total_munis = 0
our_total_wards = 0
mismatches = []

for ec_ne, eng_dist in sorted(ec_to_eng_dist.items(), key=lambda x: x[1]):
    ec_munis = ec_data[ec_ne]
    ec_muni_count = len(ec_munis)
    ec_ward_count = sum(m['ward_count'] for m in ec_munis.values())
    
    our_munis = our_data.get(eng_dist, {}).get('munis', {})
    our_muni_count = len(our_munis)
    our_ward_count = sum(len(ws) for ws in our_munis.values())
    
    ec_total_munis += ec_muni_count
    ec_total_wards += ec_ward_count
    our_total_munis += our_muni_count
    our_total_wards += our_ward_count
    
    muni_diff = our_muni_count - ec_muni_count
    ward_diff = our_ward_count - ec_ward_count
    
    flag = ""
    if abs(muni_diff) > 0 or abs(ward_diff) > 2:
        flag = " ⚠️"
        mismatches.append((eng_dist, ec_muni_count, our_muni_count, ec_ward_count, our_ward_count))
    
    print(f"{eng_dist:<25} {ec_muni_count:>8} {our_muni_count:>9} {ec_ward_count:>8} {our_ward_count:>9}{flag}")

print("-" * 65)
print(f"{'TOTAL':<25} {ec_total_munis:>8} {our_total_munis:>9} {ec_total_wards:>8} {our_total_wards:>9}")

print(f"\nMatched {len(ec_to_eng_dist)}/{len(ec_data)} EC districts to our districts")
print(f"Unmatched EC districts: {set(ec_data.keys()) - set(ec_to_eng_dist.keys())}")
print(f"\nDistricts with ward mismatches: {len(mismatches)}")
for eng, ec_m, our_m, ec_w, our_w in mismatches[:20]:
    print(f"  {eng}: EC={ec_m} munis/{ec_w} wards, Ours={our_m} munis/{our_w} wards")
