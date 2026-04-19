#!/usr/bin/env python3
"""Check ward overlaps in the authoritative mapping and find the ward table code."""
import json, os
from collections import defaultdict

CONST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'website', 'data', 'constituencies')
MAPPING_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'website', 'data', 'constituency_local_level_mapping.json')

with open(MAPPING_FILE, encoding='utf-8') as f:
    ll_mapping = json.load(f)

# Find all LLs that appear in multiple constituencies with overlapping wards
overlap_count = 0
print("=== LLs with ward overlap across constituencies ===")
for dist, dist_map in ll_mapping.items():
    ll_claims = defaultdict(list)  # {ne_name: [(const, wards), ...]}
    for const, const_data in dist_map.items():
        for ne_name, wards in const_data.get('local_level_wards', {}).items():
            ll_claims[ne_name].append((const, set(wards)))
    
    for ne_name, claims in ll_claims.items():
        if len(claims) > 1:
            # Check if wards overlap
            all_wards = set()
            has_overlap = False
            for const, wards in claims:
                if all_wards & wards:
                    has_overlap = True
                all_wards |= wards
            
            if has_overlap:
                overlap_count += 1
                print(f"  {dist} - {ne_name}:")
                for const, wards in claims:
                    print(f"    Const {const}: {sorted(wards)}")

print(f"\nTotal LLs with actual ward overlap: {overlap_count}")

# Now check what the Mahottari_4 JSON local_level_wards field actually has
print("\n=== Mahottari_4 JSON local_level_wards ===")
with open(os.path.join(CONST_DIR, 'Mahottari_4.json'), encoding='utf-8') as f:
    d = json.load(f)
llw = d.get('local_level_wards', {})
for k, v in llw.items():
    print(f"  {k}: {v}")
lls = d.get('local_levels', [])
print(f"\nlocal_levels: {lls}")
