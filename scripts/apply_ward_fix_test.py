#!/usr/bin/env python3
"""
Apply ward-level redistribution to 5 test constituencies.
Writes the fixed data back to the source JSON files.
"""
import json, os, glob
from collections import defaultdict

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')
MAPPING_FILE = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituency_local_level_mapping.json')
NE_ENG_FILE = os.path.join(SCRIPT_DIR, 'ne_to_eng_mapping.json')

with open(MAPPING_FILE, encoding='utf-8') as f:
    ll_mapping = json.load(f)
with open(NE_ENG_FILE, encoding='utf-8') as f:
    ne_eng_map = json.load(f)

def fix_district(district_name):
    """Fix all constituencies in a district at the ward level."""
    if district_name not in ll_mapping:
        print(f"  No mapping for {district_name}")
        return
    
    dist_ne_eng = ne_eng_map.get(district_name, {})
    dist_map = ll_mapping[district_name]
    
    # Find all constituency files for this district
    const_files = {}  # {const_num: (basename, data)}
    for filepath in glob.glob(os.path.join(CONST_DIR, '*.json')):
        basename = os.path.splitext(os.path.basename(filepath))[0]
        if basename == 'index':
            continue
        d = json.load(open(filepath, encoding='utf-8'))
        if isinstance(d, dict) and d.get('district', '') == district_name:
            const_files[str(d.get('constituency', ''))] = (basename, d)
    
    if not const_files:
        print(f"  No files for {district_name}")
        return
    
    # Pool unique stations from all constituencies in this district
    pool = {}  # {(muni, ward, name): station}
    for cn, (bn, d) in const_files.items():
        for s in d['polling_stations']:
            key = (s.get('municipality', ''), str(s.get('ward', '')), s.get('name', ''))
            pool[key] = s
    
    print(f"\n{district_name}: {len(pool)} unique stations in pool, {len(const_files)} constituencies")
    
    # Redistribute
    for cn in sorted(dist_map.keys()):
        if cn not in const_files:
            continue
        
        basename, d = const_files[cn]
        auth_wards = dist_map[cn].get('local_level_wards', {})
        
        allowed = set()
        for ne_name, ward_list in auth_wards.items():
            eng = dist_ne_eng.get(ne_name)
            if eng:
                for w in ward_list:
                    allowed.add((eng, str(w)))
        
        if not allowed:
            print(f"  {basename}: no mapping resolved, skipping")
            continue
        
        new_stations = [s for (m,w,n), s in pool.items() if (m,w) in allowed]
        new_stations.sort(key=lambda s: (s.get('municipality',''), int(s.get('ward',0)) if str(s.get('ward','')).isdigit() else 0, s.get('name','')))
        
        if not new_stations:
            print(f"  {basename}: 0 stations matched, skipping")
            continue
        
        old_total = d['total_voters']
        new_total = sum(s.get('total', 0) for s in new_stations)
        
        # Update
        d['polling_stations'] = new_stations
        d['total_voters'] = new_total
        d['total_male'] = sum(s.get('male', 0) for s in new_stations)
        d['total_female'] = sum(s.get('female', 0) for s in new_stations)
        d['swing_voters'] = sum(s.get('swing_voters', 0) for s in new_stations)
        d['first_time_voters'] = sum(s.get('first_time_voters', 0) for s in new_stations)
        
        # Update local_levels
        auth_ll = dist_map[cn].get('local_levels', d.get('local_levels', []))
        if auth_ll:
            d['local_levels'] = auth_ll
        
        # Write back
        filepath = os.path.join(CONST_DIR, f'{basename}.json')
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
        
        change = new_total - old_total
        print(f"  {basename}: {old_total:>10,} -> {new_total:>10,} ({change:>+8,}), {len(new_stations)} stations")

# Apply to 5 test districts (Mahottari = 4 constituencies, + Bara = 1 more)
test_districts = ['Mahottari', 'Bara']
for dist in test_districts:
    fix_district(dist)

# Verify
print("\n=== VERIFICATION ===")
ecn_mahottari = {'1': 105456, '2': 107411, '3': 110247, '4': 107606}
for cn, ecn_val in ecn_mahottari.items():
    d = json.load(open(os.path.join(CONST_DIR, f'Mahottari_{cn}.json'), encoding='utf-8'))
    t = d['total_voters']
    diff = t - ecn_val
    print(f"  Mahottari-{cn}: ours={t:>8,}  ECN={ecn_val:>8,}  diff={diff:>+6,} ({diff/ecn_val*100:>+5.1f}%)")
