#!/usr/bin/env python3
"""Show just the redistribution results for Mahottari."""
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

# Pool unique stations
pool = {}
for i in range(1, 5):
    d = json.load(open(os.path.join(CONST_DIR, f'Mahottari_{i}.json'), encoding='utf-8'))
    for s in d['polling_stations']:
        key = (s.get('municipality', ''), str(s.get('ward', '')), s.get('name', ''))
        pool[key] = s

print(f"Unique stations in Mahottari district pool: {len(pool)}")
ecn = {'1': 105456, '2': 107411, '3': 110247, '4': 107606}

for const_num in ['1','2','3','4']:
    auth_wards = ll_mapping['Mahottari'][const_num].get('local_level_wards', {})
    allowed = set()
    for ne_name, ward_list in auth_wards.items():
        eng = dist_ne_eng.get(ne_name)
        if eng:
            for w in ward_list:
                allowed.add((eng, str(w)))
    
    new_stations = [s for (m,w,n), s in pool.items() if (m,w) in allowed]
    new_total = sum(s.get('total', 0) for s in new_stations)
    new_male = sum(s.get('male', 0) for s in new_stations)
    new_female = sum(s.get('female', 0) for s in new_stations)
    ecn_val = ecn[const_num]
    
    d = json.load(open(os.path.join(CONST_DIR, f'Mahottari_{const_num}.json'), encoding='utf-8'))
    old_total = d['total_voters']
    
    munis_detail = defaultdict(lambda: {'stations': 0, 'voters': 0, 'wards': set()})
    for s in new_stations:
        m = s.get('municipality', '')
        munis_detail[m]['stations'] += 1
        munis_detail[m]['voters'] += s.get('total', 0)
        munis_detail[m]['wards'].add(str(s.get('ward', '')))
    
    print(f"\nMahottari-{const_num}:")
    print(f"  OLD:  {old_total:>8,} voters")
    print(f"  NEW:  {new_total:>8,} voters (M:{new_male:,} F:{new_female:,})")
    print(f"  ECN:  {ecn_val:>8,} voters")
    print(f"  Diff: {new_total - ecn_val:>+7,} ({(new_total-ecn_val)/ecn_val*100:+.1f}%)")
    print(f"  Stations: {len(new_stations)}")
    for m in sorted(munis_detail.keys()):
        md = munis_detail[m]
        ws = sorted(md['wards'], key=lambda x: int(x) if x.isdigit() else 0)
        print(f"    {m}: {md['stations']} sta, {md['voters']:,} voters, wards={ws}")
