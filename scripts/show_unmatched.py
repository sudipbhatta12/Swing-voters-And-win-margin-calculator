#!/usr/bin/env python3
"""
Show the 50 unmatched Nepali names and attempt to fix them.
Then apply the fix: remove wrong stations from source JSONs.
"""
import json, os, glob, re
from collections import defaultdict

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')
MAPPING_FILE = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituency_local_level_mapping.json')

with open(MAPPING_FILE, encoding='utf-8') as f:
    ll_mapping = json.load(f)

with open(os.path.join(SCRIPT_DIR, 'ne_to_eng_mapping.json'), encoding='utf-8') as f:
    ne_eng_map = json.load(f)

# Find unmatched
unmatched = []
for dist, dist_map in ll_mapping.items():
    for const_num, const_data in dist_map.items():
        for ne_name in const_data.get('local_level_wards', {}):
            if ne_name not in ne_eng_map.get(dist, {}):
                unmatched.append((dist, const_num, ne_name))

print(f"Total unmatched: {len(unmatched)}")
print()

# For each unmatched, show what English munis are available
all_const = {}
for filepath in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    basename = os.path.splitext(os.path.basename(filepath))[0]
    if basename == 'index':
        continue
    with open(filepath, encoding='utf-8') as f:
        d = json.load(f)
    if isinstance(d, dict):
        all_const[basename] = d

eng_by_dist = defaultdict(set)
for basename, d in all_const.items():
    dist = d.get('district', '')
    for s in d.get('polling_stations', []):
        eng_by_dist[dist].add(s.get('municipality', ''))

for dist, const_num, ne_name in unmatched:
    # Show available English names not yet mapped
    already_mapped = set(ne_eng_map.get(dist, {}).values())
    available = eng_by_dist.get(dist, set()) - already_mapped
    print(f"  {dist}-{const_num}: '{ne_name}'")
    if available:
        print(f"    Available English: {sorted(available)}")
    else:
        print(f"    No unmapped English names available")
