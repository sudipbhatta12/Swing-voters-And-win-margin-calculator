#!/usr/bin/env python3
"""
Build ne_to_eng_mapping.json using bipartite one-to-one matching.

For each district, matches Nepali LL names to English municipality names
using a Hungarian-algorithm-style approach: each Nepali name maps to exactly
one English name, and each English name is used at most once.
"""
import json, os, glob
from collections import defaultdict

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')
MAPPING_FILE = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituency_local_level_mapping.json')

with open(MAPPING_FILE, encoding='utf-8') as f:
    ll_mapping = json.load(f)

# Collect English municipalities per district with their wards
eng_munis_by_dist = defaultdict(lambda: defaultdict(set))
for filepath in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    basename = os.path.splitext(os.path.basename(filepath))[0]
    if basename == 'index':
        continue
    with open(filepath, encoding='utf-8') as f:
        d = json.load(f)
    if not isinstance(d, dict):
        continue
    district = d.get('district', '')
    for s in d.get('polling_stations', []):
        muni = s.get('municipality', '')
        ward = s.get('ward', '')
        if muni and ward:
            try:
                eng_munis_by_dist[district][muni].add(int(ward))
            except (ValueError, TypeError):
                eng_munis_by_dist[district][muni].add(str(ward))

# Build district-level Nepali name -> wards
ne_names_by_dist = defaultdict(lambda: defaultdict(set))
for dist, dist_map in ll_mapping.items():
    for const_num, const_data in dist_map.items():
        for ne_name, ward_list in const_data.get('local_level_wards', {}).items():
            for w in ward_list:
                ne_names_by_dist[dist][ne_name].add(int(w) if isinstance(w, int) else w)

# One-to-one matching per district
ne_eng_map = {}
unresolved = []

for dist in sorted(set(list(ne_names_by_dist.keys()) + list(eng_munis_by_dist.keys()))):
    ne_eng_map[dist] = {}
    ne_names = ne_names_by_dist.get(dist, {})
    eng_munis = eng_munis_by_dist.get(dist, {})
    
    if not ne_names or not eng_munis:
        continue
    
    # Build score matrix: for each (ne_name, eng_name), compute ward overlap
    scores = []
    for ne_name, ne_wards in ne_names.items():
        for eng_name, eng_wards in eng_munis.items():
            overlap = len(ne_wards & eng_wards)
            if overlap > 0:
                scores.append((overlap, ne_name, eng_name))
    
    # Greedy one-to-one matching: pick highest-overlap pairs first
    scores.sort(reverse=True)
    used_ne = set()
    used_eng = set()
    
    for overlap, ne_name, eng_name in scores:
        if ne_name in used_ne or eng_name in used_eng:
            continue
        ne_eng_map[dist][ne_name] = eng_name
        used_ne.add(ne_name)
        used_eng.add(eng_name)
    
    # Check for unmatched Nepali names
    for ne_name in ne_names:
        if ne_name not in used_ne:
            unresolved.append((dist, ne_name, sorted(ne_names[ne_name])[:5]))

# Save
out_path = os.path.join(SCRIPT_DIR, 'ne_to_eng_mapping.json')
with open(out_path, 'w', encoding='utf-8') as f:
    json.dump(ne_eng_map, f, ensure_ascii=False, indent=2)

total_mapped = sum(len(v) for v in ne_eng_map.values())
print(f"Built ne_to_eng_mapping.json (one-to-one):")
print(f"  Districts: {len(ne_eng_map)}")
print(f"  Total mappings: {total_mapped}")
print(f"  Unresolved: {len(unresolved)}")

if unresolved:
    print(f"\n--- UNRESOLVED NAMES ---")
    for dist, ne_name, wards in unresolved[:40]:
        print(f"  {dist}: '{ne_name}' wards={wards}")

# Verify Mahottari
maho = ne_eng_map.get('Mahottari', {})
print(f"\n--- Mahottari verification ({len(maho)} mappings) ---")
for ne, eng in sorted(maho.items()):
    print(f"  {ne} -> {eng}")
