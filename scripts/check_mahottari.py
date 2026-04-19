#!/usr/bin/env python3
"""Investigate voter count discrepancy for Mahottari_4."""
import json, os
from collections import Counter, defaultdict

CONST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'website', 'data', 'constituencies')

with open(os.path.join(CONST_DIR, 'Mahottari_4.json'), encoding='utf-8') as f:
    d = json.load(f)

stations = d.get('polling_stations', [])
total = d.get('total_voters', 0)
print(f"Total stations: {len(stations)}")
print(f"Total voters (top-level): {total:,}")

# Group by municipality
muni_totals = defaultdict(int)
muni_count = Counter()
for s in stations:
    m = s.get('municipality', '')
    muni_totals[m] += s.get('total', 0)
    muni_count[m] += 1

print(f"Municipalities: {len(muni_totals)}")
for m in sorted(muni_totals.keys()):
    print(f"  {m}: {muni_totals[m]:>8,} voters, {muni_count[m]} stations")

# Check for duplicate station entries
names = [(s.get('municipality',''), s.get('ward',''), s.get('name','')) for s in stations]
dupes = len(names) - len(set(names))
print(f"\nDuplicate station entries: {dupes}")

# Check local levels
lls = d.get('local_levels', [])
if isinstance(lls, list) and lls:
    print(f"\nLocal levels ({len(lls)}):")
    if isinstance(lls[0], dict):
        for ll in lls:
            print(f"  {ll.get('name','?')} - {len(ll.get('wards',[]))} wards")
    else:
        for ll in lls:
            print(f"  {ll}")

# Check ward-level distribution
ward_totals = defaultdict(int)
for s in stations:
    key = f"{s.get('municipality', '')} W-{s.get('ward', '')}"
    ward_totals[key] += s.get('total', 0)

print(f"\nUnique wards: {len(ward_totals)}")
for w in sorted(ward_totals.keys()):
    print(f"  {w}: {ward_totals[w]:>6,}")

# Now compare: which other Mahottari constituencies overlap?
print("\n=== CROSS-CHECK: Mahottari 1-4 municipality assignments ===")
for i in range(1, 5):
    path = os.path.join(CONST_DIR, f'Mahottari_{i}.json')
    with open(path, encoding='utf-8') as f:
        di = json.load(f)
    munis = set()
    for s in di.get('polling_stations', []):
        munis.add(s.get('municipality', ''))
    print(f"  Mahottari-{i}: total={di['total_voters']:>8,}  munis={sorted(munis)}")
