#!/usr/bin/env python3
"""Investigate voter count discrepancy for Mahottari_4 and similar."""
import json, os, glob

CONST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'website', 'data', 'constituencies')

targets = ['Mahottari_4', 'Mahottari_1', 'Mahottari_2', 'Mahottari_3', 'Kathmandu_1', 'Jhapa_1']

for name in targets:
    path = os.path.join(CONST_DIR, f'{name}.json')
    with open(path, encoding='utf-8') as f:
        d = json.load(f)
    
    total = d.get('total_voters', 0)
    male = d.get('total_male', 0)
    female = d.get('total_female', 0)
    
    stations = d.get('polling_stations', [])
    station_total = sum(s.get('total', 0) for s in stations)
    station_male = sum(s.get('male', 0) for s in stations)
    station_female = sum(s.get('female', 0) for s in stations)
    
    diff = total - station_total
    diff_pct = diff / total * 100 if total else 0
    
    print(f"=== {name} ===")
    print(f"  top-level total_voters: {total:>10,}")
    print(f"  sum(station.total):     {station_total:>10,}")
    print(f"  DIFFERENCE:             {diff:>10,}  ({diff_pct:+.1f}%)")
    print(f"  male+female check:      {male+female:>10,} vs {total:>10,}  (diff={male+female-total})")
    print(f"  Stations: {len(stations)}")
    print()

# Also check how many constituencies have discrepancies > 1000
print("=" * 60)
print("ALL CONSTITUENCIES WITH station-total DIFF > 1000:")
for f in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    basename = os.path.splitext(os.path.basename(f))[0]
    if basename == 'index':
        continue
    with open(f, encoding='utf-8') as fh:
        d = json.load(fh)
    if not isinstance(d, dict):
        continue
    total = d.get('total_voters', 0)
    stations = d.get('polling_stations', [])
    station_total = sum(s.get('total', 0) for s in stations)
    diff = abs(total - station_total)
    if diff > 1000:
        print(f"  {basename:<30} top={total:>8,}  stations={station_total:>8,}  diff={total-station_total:>+7,}")
