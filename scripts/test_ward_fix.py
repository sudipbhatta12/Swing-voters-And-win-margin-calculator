#!/usr/bin/env python3
"""
Ward-level fix for 5 TEST constituencies.
Carefully verifies the ne_eng mapping, then fixes station assignment at the ward level.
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

# ── Step 0: Verify mapping for Mahottari ──
print("=== VERIFYING NE_ENG MAPPING FOR MAHOTTARI ===")
dist_ne_eng = ne_eng_map.get('Mahottari', {})
for ne, eng in sorted(dist_ne_eng.items()):
    print(f"  {ne} -> {eng}")

# Known correct from Wikipedia:
# Mahottari-4: Samsi RM, Sonama RM, Ramgopalpur Muni, Aurahi W3-6, Manara Shiswa W1-7
# Let's verify the mapping matches
print("\n=== AUTHORITATIVE WARD ASSIGNMENTS ===")
for const_num in ['1','2','3','4']:
    const_data = ll_mapping['Mahottari'][const_num]
    print(f"\nMahottari-{const_num}:")
    for ne_name, wards in const_data.get('local_level_wards', {}).items():
        eng = dist_ne_eng.get(ne_name, '???')
        print(f"  {ne_name} -> {eng}: wards {wards}")

# ── Step 1: Load all Mahottari station data ──
print("\n=== CURRENT STATION DATA ===")
mahottari_data = {}
for i in range(1, 5):
    path = os.path.join(CONST_DIR, f'Mahottari_{i}.json')
    d = json.load(open(path, encoding='utf-8'))
    mahottari_data[str(i)] = d
    munis = sorted(set(s.get('municipality', '') for s in d.get('polling_stations', [])))
    print(f"Mahottari-{i}: {d['total_voters']:,} voters, {len(d['polling_stations'])} stations")
    print(f"  municipalities: {munis}")
    # Show per-muni ward breakdown
    muni_wards = defaultdict(set)
    for s in d['polling_stations']:
        muni_wards[s.get('municipality', '')].add(str(s.get('ward', '')))
    for m in sorted(muni_wards.keys()):
        ws = sorted(muni_wards[m], key=lambda x: int(x) if x.isdigit() else 0)
        print(f"    {m}: wards {ws}")

# ── Step 2: Pool all unique stations from the district ──
print("\n=== POOLING UNIQUE STATIONS ===")
pool = {}  # {(muni, ward, name): station}
for i in range(1, 5):
    for s in mahottari_data[str(i)]['polling_stations']:
        key = (s.get('municipality', ''), str(s.get('ward', '')), s.get('name', ''))
        if key not in pool:
            pool[key] = s

# Count unique stations per municipality
muni_unique = defaultdict(lambda: defaultdict(list))
for (muni, ward, name), s in pool.items():
    muni_unique[muni][ward].append(s)

print(f"Total unique stations in pool: {len(pool)}")
for muni in sorted(muni_unique.keys()):
    wards = sorted(muni_unique[muni].keys(), key=lambda x: int(x) if x.isdigit() else 0)
    total_v = sum(s.get('total', 0) for w_stations in muni_unique[muni].values() for s in w_stations)
    print(f"  {muni}: {len(wards)} wards ({wards}), {total_v:,} voters")

# ── Step 3: Redistribute using authoritative mapping ──
print("\n=== REDISTRIBUTING AT WARD LEVEL ===")
ecn = {'1': 105456, '2': 107411, '3': 110247, '4': 107606}

for const_num in ['1','2','3','4']:
    const_data = ll_mapping['Mahottari'][const_num]
    auth_wards = const_data.get('local_level_wards', {})
    
    # Build allowed (eng_muni, ward_int) pairs
    allowed = set()
    for ne_name, ward_list in auth_wards.items():
        eng = dist_ne_eng.get(ne_name, None)
        if eng:
            for w in ward_list:
                allowed.add((eng, str(w)))
    
    # Collect matching stations from pool
    new_stations = []
    for (muni, ward, name), s in pool.items():
        if (muni, ward) in allowed:
            new_stations.append(s)
    
    new_stations.sort(key=lambda s: (s.get('municipality',''), int(s.get('ward',0)) if str(s.get('ward','')).isdigit() else 0))
    
    new_total = sum(s.get('total', 0) for s in new_stations)
    new_male = sum(s.get('male', 0) for s in new_stations)
    new_female = sum(s.get('female', 0) for s in new_stations)
    old_total = mahottari_data[const_num]['total_voters']
    ecn_val = ecn[const_num]
    
    new_munis = sorted(set(s.get('municipality','') for s in new_stations))
    
    print(f"\nMahottari-{const_num}:")
    print(f"  Old: {old_total:>8,} voters, {len(mahottari_data[const_num]['polling_stations'])} stations")
    print(f"  New: {new_total:>8,} voters, {len(new_stations)} stations")
    print(f"  ECN: {ecn_val:>8,} voters")
    print(f"  Diff from ECN: {new_total - ecn_val:+,}")
    print(f"  Municipalities: {new_munis}")
    for s in new_stations[:3]:
        print(f"    Sample: {s.get('municipality','')} W-{s.get('ward','')} = {s.get('name','')}")
