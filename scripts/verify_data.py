#!/usr/bin/env python3
"""Verify data completeness across all constituency JSON files."""
import json, os, glob

data_dir = os.path.join(os.path.dirname(__file__), '..', 'website', 'data', 'constituencies')
files = sorted(glob.glob(os.path.join(data_dir, '*.json')))
print(f"Total constituency files: {len(files)}")

total_lls = 0
total_wards = 0
total_stations = 0
missing_comm = 0
by_district = {}

for f in files:
    with open(f, encoding='utf-8') as fh:
        d = json.load(fh)
    if not isinstance(d, dict):
        print(f"  SKIPPING (not a dict): {os.path.basename(f)}")
        continue
    dist = d.get('district', '?')
    const = d.get('constituency', '?')
    lls = d.get('local_levels', [])
    
    ll_count = len(lls) if isinstance(lls, list) else 0
    total_lls += ll_count
    
    stations = d.get('polling_stations', [])
    total_stations += len(stations)
    
    ward_set = set()
    for s in stations:
        w = s.get('ward', '')
        m = s.get('municipality', '')
        ward_set.add(f"{m}_W{w}")
        tc = s.get('top_community', {})
        if not tc:
            missing_comm += 1
    
    total_wards += len(ward_set)
    
    if dist not in by_district:
        by_district[dist] = []
    by_district[dist].append({
        'const': const,
        'lls': ll_count,
        'wards': len(ward_set),
        'stations': len(stations)
    })

print(f"Total local levels referenced: {total_lls}")
print(f"Total unique wards (by station data): {total_wards}")
print(f"Total polling stations: {total_stations}")
print(f"Stations missing top_community: {missing_comm}")
print(f"Total districts: {len(by_district)}")

# Show summary per district
print(f"\n{'District':<25} {'Const':<8} {'LLs':<6} {'Wards':<8} {'Stations':<10}")
print("-" * 60)
for dist in sorted(by_district.keys()):
    for c in by_district[dist]:
        print(f"{dist:<25} {c['const']:<8} {c['lls']:<6} {c['wards']:<8} {c['stations']:<10}")

# Show Bara specifically
print(f"\n=== BARA DETAIL ===")
for c in by_district.get('Bara', []):
    print(f"  Bara-{c['const']}: {c['lls']} LLs, {c['wards']} wards, {c['stations']} stations")
