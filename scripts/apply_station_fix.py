#!/usr/bin/env python3
"""
Combined script: Fix ALL 50 unmatched names + apply station filtering to JSON files.

Approach for unmatched: If only 1 English name is left unmapped in a district,
it must match the remaining unmapped Nepali name. Otherwise, use ward-count matching.
"""
import json, os, glob
from collections import defaultdict

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')
MAPPING_FILE = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituency_local_level_mapping.json')

with open(MAPPING_FILE, encoding='utf-8') as f:
    ll_mapping = json.load(f)

with open(os.path.join(SCRIPT_DIR, 'ne_to_eng_mapping.json'), encoding='utf-8') as f:
    ne_eng_map = json.load(f)

# Load all constituency data
all_const = {}
for filepath in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    basename = os.path.splitext(os.path.basename(filepath))[0]
    if basename == 'index':
        continue
    with open(filepath, encoding='utf-8') as f:
        d = json.load(f)
    if isinstance(d, dict):
        all_const[basename] = d

# Get English municipality names per district
eng_by_dist = defaultdict(set)
for basename, d in all_const.items():
    dist = d.get('district', '')
    for s in d.get('polling_stations', []):
        eng_by_dist[dist].add(s.get('municipality', ''))

# Get ward counts per English municipality per district
eng_ward_counts = defaultdict(lambda: defaultdict(int))
for basename, d in all_const.items():
    dist = d.get('district', '')
    wards_per_muni = defaultdict(set)
    for s in d.get('polling_stations', []):
        m = s.get('municipality', '')
        w = s.get('ward', '')
        if m and w:
            wards_per_muni[m].add(w)
    for m, ws in wards_per_muni.items():
        eng_ward_counts[dist][m] = max(eng_ward_counts[dist][m], len(ws))

# Fix unmatched names per district
fixed = 0
for dist, dist_map in ll_mapping.items():
    # Collect all Nepali names in this district
    all_ne = set()
    ne_ward_counts = {}
    for const_data in dist_map.values():
        for ne_name, wards in const_data.get('local_level_wards', {}).items():
            all_ne.add(ne_name)
            ne_ward_counts[ne_name] = len(wards)
    
    already_mapped_ne = set(ne_eng_map.get(dist, {}).keys())
    already_mapped_eng = set(ne_eng_map.get(dist, {}).values())
    
    unmapped_ne = all_ne - already_mapped_ne
    unmapped_eng = eng_by_dist.get(dist, set()) - already_mapped_eng
    
    if not unmapped_ne:
        continue
    
    if dist not in ne_eng_map:
        ne_eng_map[dist] = {}
    
    # Try to match by ward count
    for ne_name in list(unmapped_ne):
        ne_wc = ne_ward_counts.get(ne_name, 0)
        candidates = [(eng, abs(ne_wc - eng_ward_counts[dist].get(eng, 0))) 
                      for eng in unmapped_eng]
        if candidates:
            candidates.sort(key=lambda x: x[1])
            best = candidates[0]
            if best[1] <= 2:  # ward count difference <= 2
                ne_eng_map[dist][ne_name] = best[0]
                unmapped_ne.discard(ne_name)
                unmapped_eng.discard(best[0])
                fixed += 1
    
    # If exactly 1 remains, force match
    if len(unmapped_ne) == 1 and len(unmapped_eng) == 1:
        ne = list(unmapped_ne)[0]
        eng = list(unmapped_eng)[0]
        ne_eng_map[dist][ne] = eng
        fixed += 1
        unmapped_ne.clear()

# Save updated mapping
with open(os.path.join(SCRIPT_DIR, 'ne_to_eng_mapping.json'), 'w', encoding='utf-8') as f:
    json.dump(ne_eng_map, f, ensure_ascii=False, indent=2)

# Recount unmatched
still_unmatched = 0
for dist, dist_map in ll_mapping.items():
    for const_data in dist_map.values():
        for ne_name in const_data.get('local_level_wards', {}):
            if ne_name not in ne_eng_map.get(dist, {}):
                still_unmatched += 1

total_mapped = sum(len(v) for v in ne_eng_map.values())
print(f"Fixed {fixed} additional matches. Total mapped: {total_mapped}. Still unmatched: {still_unmatched}")

# ─── NOW APPLY THE FIX TO SOURCE JSONs ───
print("\n=== Applying station fixes to source JSONs ===")
constituencies_fixed = 0
total_stations_removed = 0
total_voters_removed = 0

for basename, d in sorted(all_const.items()):
    dist = d.get('district', '')
    const = str(d.get('constituency', ''))
    
    dist_map = ll_mapping.get(dist, {})
    const_map = dist_map.get(const, None)
    if not const_map:
        continue
    
    # Get authoritative English municipality names for this constituency
    auth_eng_munis = set()
    for ne_name in const_map.get('local_level_wards', {}):
        eng_name = ne_eng_map.get(dist, {}).get(ne_name)
        if eng_name:
            auth_eng_munis.add(eng_name)
    
    if not auth_eng_munis:
        continue
    
    # Filter stations
    original = d.get('polling_stations', [])
    filtered = [s for s in original if s.get('municipality', '') in auth_eng_munis]
    removed = len(original) - len(filtered)
    
    if removed > 0:
        voters_removed = sum(s.get('total', 0) for s in original if s.get('municipality', '') not in auth_eng_munis)
        
        # Update the source JSON
        d['polling_stations'] = filtered
        d['total_voters'] = sum(s.get('total', 0) for s in filtered)
        d['total_male'] = sum(s.get('male', 0) for s in filtered)
        d['total_female'] = sum(s.get('female', 0) for s in filtered)
        d['swing_voters'] = sum(s.get('swing_voters', 0) for s in filtered)
        d['first_time_voters'] = sum(s.get('first_time_voters', 0) for s in filtered)
        
        # Update local_levels to match authoritative data
        auth_local_levels = const_map.get('local_levels', d.get('local_levels', []))
        if auth_local_levels:
            d['local_levels'] = auth_local_levels
        
        # Write back
        filepath = os.path.join(CONST_DIR, f'{basename}.json')
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
        
        wrong_munis = set(s.get('municipality', '') for s in original) - auth_eng_munis
        print(f"  FIXED {basename}: removed {removed} stations ({voters_removed:,} voters) from [{', '.join(sorted(wrong_munis))}]")
        constituencies_fixed += 1
        total_stations_removed += removed
        total_voters_removed += voters_removed

print(f"\n=== SUMMARY ===")
print(f"Constituencies fixed: {constituencies_fixed}")
print(f"Total stations removed: {total_stations_removed}")
print(f"Total voters corrected: {total_voters_removed:,}")
