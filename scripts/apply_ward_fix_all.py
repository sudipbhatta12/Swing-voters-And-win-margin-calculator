#!/usr/bin/env python3
"""
Apply ward-level station redistribution to ALL 165 constituencies.
Pools unique stations per district, then assigns them to the correct
constituency using the authoritative ward-level mapping.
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

# Load all constituency JSONs
all_const = {}
for filepath in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    basename = os.path.splitext(os.path.basename(filepath))[0]
    if basename == 'index':
        continue
    with open(filepath, encoding='utf-8') as f:
        d = json.load(f)
    if isinstance(d, dict):
        all_const[basename] = d

# Group by district
district_basenames = defaultdict(dict)
for basename, d in all_const.items():
    district_basenames[d.get('district', '')][str(d.get('constituency', ''))] = basename

total_changed = 0
total_districts = 0

for dist in sorted(ll_mapping.keys()):
    if dist not in district_basenames:
        continue
    
    dist_ne_eng = ne_eng_map.get(dist, {})
    dist_map = ll_mapping[dist]
    
    # Pool unique stations from all constituencies in this district
    pool = {}
    for cn, bn in district_basenames[dist].items():
        if bn in all_const:
            for s in all_const[bn]['polling_stations']:
                key = (s.get('municipality', ''), str(s.get('ward', '')), s.get('name', ''))
                pool[key] = s
    
    changed_in_dist = 0
    
    for cn in sorted(dist_map.keys()):
        if cn not in district_basenames[dist]:
            continue
        
        basename = district_basenames[dist][cn]
        d = all_const[basename]
        auth_wards = dist_map[cn].get('local_level_wards', {})
        
        # Build allowed (eng_muni, ward_str) pairs
        allowed = set()
        for ne_name, ward_list in auth_wards.items():
            eng = dist_ne_eng.get(ne_name)
            if eng:
                for w in ward_list:
                    allowed.add((eng, str(w)))
        
        if not allowed:
            continue
        
        # Collect matching stations
        new_stations = [s for (m, w, n), s in pool.items() if (m, w) in allowed]
        new_stations.sort(key=lambda s: (s.get('municipality',''), int(s.get('ward',0)) if str(s.get('ward','')).isdigit() else 0, s.get('name','')))
        
        if not new_stations:
            continue
        
        old_munis = set(s.get('municipality', '') for s in d['polling_stations'])
        new_munis = set(s.get('municipality', '') for s in new_stations)
        old_count = len(d['polling_stations'])
        
        if new_munis == old_munis and len(new_stations) == old_count:
            continue
        
        old_total = d['total_voters']
        d['polling_stations'] = new_stations
        d['total_voters'] = sum(s.get('total', 0) for s in new_stations)
        d['total_male'] = sum(s.get('male', 0) for s in new_stations)
        d['total_female'] = sum(s.get('female', 0) for s in new_stations)
        d['swing_voters'] = sum(s.get('swing_voters', 0) for s in new_stations)
        d['first_time_voters'] = sum(s.get('first_time_voters', 0) for s in new_stations)
        
        auth_ll = dist_map[cn].get('local_levels', d.get('local_levels', []))
        if auth_ll:
            d['local_levels'] = auth_ll
        
        new_total = d['total_voters']
        filepath = os.path.join(CONST_DIR, f'{basename}.json')
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
        
        removed = old_munis - new_munis
        added = new_munis - old_munis
        parts = []
        if removed: parts.append(f"-[{','.join(sorted(removed))}]")
        if added: parts.append(f"+[{','.join(sorted(added))}]")
        change_str = ' '.join(parts) if parts else 'ward-filter'
        
        print(f"  {basename}: {old_total:,} -> {new_total:,} ({new_total-old_total:+,}), {old_count}->{len(new_stations)} sta, {change_str}")
        changed_in_dist += 1
        total_changed += 1
    
    if changed_in_dist > 0:
        total_districts += 1

print(f"\n=== SUMMARY ===")
print(f"Districts processed: {len(ll_mapping)}")
print(f"Districts with changes: {total_districts}")
print(f"Constituencies changed: {total_changed}")

# National total
nat = 0
for bn in all_const:
    d = json.load(open(os.path.join(CONST_DIR, f'{bn}.json'), encoding='utf-8'))
    nat += d.get('total_voters', 0)
print(f"National total: {nat:,} (ECN: 17,988,570, diff: {nat-17988570:+,})")
