#!/usr/bin/env python3
"""Show JUST the summary numbers for Mahottari ward-level fix."""
import json, os
from collections import defaultdict

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')
MAPPING_FILE = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituency_local_level_mapping.json')
NE_ENG_FILE = os.path.join(SCRIPT_DIR, 'ne_to_eng_mapping.json')

with open(MAPPING_FILE, encoding='utf-8') as f:
    ll_mapping = json.load(f)
with open(NE_ENG_FILE, encoding='utf-8') as f:
    ne_eng_map = json.load(f)
dist_ne_eng = ne_eng_map.get('Mahottari', {})

pool = {}
for i in range(1, 5):
    d = json.load(open(os.path.join(CONST_DIR, f'Mahottari_{i}.json'), encoding='utf-8'))
    for s in d['polling_stations']:
        key = (s.get('municipality', ''), str(s.get('ward', '')), s.get('name', ''))
        pool[key] = s

ecn = {'1': 105456, '2': 107411, '3': 110247, '4': 107606}
print(f"{'Const':<15} {'Old':>10} {'New':>10} {'ECN':>10} {'Diff':>8} {'%':>6} {'Sta':>5}")
print("-" * 70)
total_old = total_new = total_ecn = 0

for cn in ['1','2','3','4']:
    auth_wards = ll_mapping['Mahottari'][cn].get('local_level_wards', {})
    allowed = set()
    for ne_name, ward_list in auth_wards.items():
        eng = dist_ne_eng.get(ne_name)
        if eng:
            for w in ward_list:
                allowed.add((eng, str(w)))
    
    new_stations = [s for (m,w,n), s in pool.items() if (m,w) in allowed]
    new_total = sum(s.get('total', 0) for s in new_stations)
    
    d = json.load(open(os.path.join(CONST_DIR, f'Mahottari_{cn}.json'), encoding='utf-8'))
    old_total = d['total_voters']
    ecn_val = ecn[cn]
    diff = new_total - ecn_val
    pct = diff / ecn_val * 100
    
    print(f"Mahottari-{cn:<5} {old_total:>10,} {new_total:>10,} {ecn_val:>10,} {diff:>+8,} {pct:>+5.1f}% {len(new_stations):>5}")
    total_old += old_total
    total_new += new_total
    total_ecn += ecn_val

print("-" * 70)
diff = total_new - total_ecn
print(f"{'TOTAL':<15} {total_old:>10,} {total_new:>10,} {total_ecn:>10,} {diff:>+8,} {diff/total_ecn*100:>+5.1f}%")
