#!/usr/bin/env python3
"""
Ward-level station redistribution across all 165 constituencies.

Uses the authoritative mapping (constituency_local_level_mapping.json) which has
WARD-level assignments (e.g., Aurahi wards 3-6 belong to Mahottari-4, wards 1-2
belong to Mahottari-2). Stations are redistributed at the (municipality, ward)
level, not just municipality level.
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

# Group constituencies by district
district_basenames = defaultdict(dict)
for basename, d in all_const.items():
    district_basenames[d.get('district', '')][str(d.get('constituency', ''))] = basename

# ── Step 1: Build UNIQUE station pool per (municipality, ward) per district ──
# Deduplicate stations across constituencies
district_stations = defaultdict(dict)  
# {dist: {(municipality, ward, station_name): station_dict}}

for basename, d in all_const.items():
    dist = d.get('district', '')
    for s in d.get('polling_stations', []):
        if not isinstance(s, dict):
            continue
        key = (s.get('municipality', ''), str(s.get('ward', '')), s.get('name', ''))
        if key not in district_stations[dist]:
            district_stations[dist][key] = s

# ── Step 2: Build correct (municipality, ward) → constituency assignment ──
redistributed = 0

for dist, dist_map in ll_mapping.items():
    if dist not in district_basenames:
        continue
    
    dist_ne_eng = ne_eng_map.get(dist, {})
    
    # Build: const_num → set of (eng_muni, ward_int) pairs
    const_allowed_pairs = {}  # {const_num: {(eng_muni, ward_int)}}
    for const_num, const_data in dist_map.items():
        pairs = set()
        for ne_name, ward_list in const_data.get('local_level_wards', {}).items():
            eng_name = dist_ne_eng.get(ne_name)
            if eng_name:
                for w in ward_list:
                    pairs.add((eng_name, int(w) if isinstance(w, int) else w))
        const_allowed_pairs[const_num] = pairs
    
    # ── Step 3: Assign stations from pool to correct constituency ──
    for const_num, allowed_pairs in const_allowed_pairs.items():
        basename = district_basenames[dist].get(const_num)
        if not basename or basename not in all_const:
            continue
        
        if not allowed_pairs:
            continue
        
        d = all_const[basename]
        old_stations = d.get('polling_stations', [])
        old_total = d.get('total_voters', 0)
        old_munis = set(s.get('municipality', '') for s in old_stations)
        
        # Collect stations from the pool that match allowed (muni, ward) pairs
        new_stations = []
        for (muni, ward_str, sname), station in district_stations[dist].items():
            try:
                ward_int = int(ward_str)
            except (ValueError, TypeError):
                ward_int = ward_str
            if (muni, ward_int) in allowed_pairs:
                new_stations.append(station)
        
        if not new_stations:
            continue
        
        # Sort stations for consistency
        new_stations.sort(key=lambda s: (s.get('municipality',''), int(s.get('ward',0)) if str(s.get('ward','')).isdigit() else 0, s.get('name','')))
        
        new_munis = set(s.get('municipality', '') for s in new_stations)
        
        # Check if anything changed
        if new_munis == old_munis and len(new_stations) == len(old_stations):
            # Quick check: same station count and same municipalities = likely no change
            continue
        
        # Update
        d['polling_stations'] = new_stations
        d['total_voters'] = sum(s.get('total', 0) for s in new_stations)
        d['total_male'] = sum(s.get('male', 0) for s in new_stations)
        d['total_female'] = sum(s.get('female', 0) for s in new_stations)
        d['swing_voters'] = sum(s.get('swing_voters', 0) for s in new_stations)
        d['first_time_voters'] = sum(s.get('first_time_voters', 0) for s in new_stations)
        
        auth_ll = dist_map[const_num].get('local_levels', d.get('local_levels', []))
        if auth_ll:
            d['local_levels'] = auth_ll
        
        new_total = d['total_voters']
        removed_m = old_munis - new_munis
        added_m = new_munis - old_munis
        parts = []
        if removed_m:
            parts.append(f"-[{','.join(sorted(removed_m))}]")
        if added_m:
            parts.append(f"+[{','.join(sorted(added_m))}]")
        change = ' '.join(parts) if parts else 'ward-filter'
        
        print(f"  {basename}: {old_total:,} -> {new_total:,} ({new_total-old_total:+,}), {len(old_stations)}->{len(new_stations)} sta, {change}")
        
        filepath = os.path.join(CONST_DIR, f'{basename}.json')
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
        
        redistributed += 1

print(f"\nTotal constituencies changed: {redistributed}")

# ── Verify Mahottari ──
ecn = {'1': 105456, '2': 107411, '3': 110247, '4': 107606}
print(f"\n--- Mahottari verification ---")
total_ecn = 0
total_ours = 0
for i in range(1, 5):
    path = os.path.join(CONST_DIR, f'Mahottari_{i}.json')
    d = json.load(open(path, encoding='utf-8'))
    t = d['total_voters']
    e = ecn[str(i)]
    munis = sorted(set(s.get('municipality', '') for s in d.get('polling_stations', [])))
    print(f"  Mahottari-{i}: ours={t:>8,}  ecn={e:>8,}  diff={t-e:>+7,}  munis={munis}")
    total_ecn += e
    total_ours += t
print(f"  District:     ours={total_ours:>8,}  ecn={total_ecn:>8,}  diff={total_ours-total_ecn:>+7,}")

# ── National total ──
nat = 0
for bn in all_const:
    try:
        d = json.load(open(os.path.join(CONST_DIR, f'{bn}.json'), encoding='utf-8'))
        nat += d.get('total_voters', 0)
    except:
        pass
print(f"\nNational total: {nat:,} (ECN: 17,988,570, diff: {nat-17988570:+,})")
