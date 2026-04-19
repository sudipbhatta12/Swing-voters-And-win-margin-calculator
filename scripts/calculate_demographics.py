#!/usr/bin/env python3
"""
Calculate swing voters, first-time voters, age distribution, and top communities
for all 165 constituencies from statistics.json station_breakdown data.
"""
import json, os, glob

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')
RAW_DIR = r'c:\Users\Man In Black\Downloads\folder\data'
MAPPING_FILE = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituency_local_level_mapping.json')

mapping = json.load(open(MAPPING_FILE, encoding='utf-8'))

# Load all statistics.json
print("Loading statistics.json files...")
all_stats = {}
for prov in range(1, 8):
    prov_dir = os.path.join(RAW_DIR, f'Province_{prov}')
    if not os.path.isdir(prov_dir): continue
    for dn in os.listdir(prov_dir):
        sf = os.path.join(prov_dir, dn, 'statistics.json')
        if os.path.exists(sf):
            all_stats[dn] = json.load(open(sf, encoding='utf-8'))
print(f"  {len(all_stats)} districts loaded")

# Build station lookup: (muni, ward_str) -> [station_dicts]
muni_stations = {}
for folder, stats in all_stats.items():
    for s in stats.get('station_breakdown', []):
        key = (s.get('region', ''), str(s.get('ward', '')))
        muni_stations.setdefault(key, []).append(s)

# Build muni -> district folder mapping for age distribution
muni_to_folder = {}
for folder, stats in all_stats.items():
    for s in stats.get('station_breakdown', []):
        r = s.get('region', '')
        if r and r not in muni_to_folder:
            muni_to_folder[r] = folder

print(f"  {len(muni_stations)} (muni, ward) station pairs")

# For each constituency, aggregate
print("\nComputing demographics...")
const_results = {}

for json_dist in mapping:
    for const_num in mapping[json_dist]:
        ll_wards = mapping[json_dist][const_num].get('local_level_wards', {})
        
        swing = 0
        first_time = 0
        communities = {}
        total_st = 0
        
        # Track which district folders this constituency spans
        dist_folders = set()
        
        for ne_muni, wards in ll_wards.items():
            if ne_muni in muni_to_folder:
                dist_folders.add(muni_to_folder[ne_muni])
            
            for w in wards:
                stations = muni_stations.get((ne_muni, str(w)), [])
                for s in stations:
                    st = s.get('total', 0)
                    total_st += st
                    
                    # Swing voters
                    sv = s.get('swing_voters', 0)
                    swing += int(sv) if isinstance(sv, (int, float)) else 0
                    
                    # First-time voters
                    ft = s.get('first_time', 0)
                    first_time += int(ft) if isinstance(ft, (int, float)) else 0
                    
                    # Top communities (dict: {community: count})
                    tc = s.get('top_community', {})
                    if isinstance(tc, dict):
                        for comm, cnt in tc.items():
                            if isinstance(cnt, (int, float)):
                                communities[comm] = communities.get(comm, 0) + int(cnt)
        
        # Estimate age distribution from district-level data, scaled proportionally
        age_dist = {}
        for folder in dist_folders:
            dist_stats = all_stats.get(folder, {})
            dist_total = dist_stats.get('total_voters', 0)
            dist_age = dist_stats.get('age_distribution', {})
            if dist_total > 0 and dist_age:
                ratio = total_st / dist_total
                for bracket, count in dist_age.items():
                    age_dist[bracket] = age_dist.get(bracket, 0) + round(count * ratio)
        
        # Average age
        age_map = {'18-25': 21.5, '26-35': 30.5, '36-50': 43, '51-65': 58, '65+': 72}
        age_total = sum(age_dist.values()) if age_dist else 0
        avg_age = sum(age_map.get(k, 40) * v for k, v in age_dist.items()) / age_total if age_total else 0
        
        # Sort communities
        sorted_comm = dict(sorted(communities.items(), key=lambda x: -x[1])[:20])
        
        const_results[(json_dist, const_num)] = {
            'swing_voters': swing,
            'first_time_voters': first_time,
            'top_communities': sorted_comm,
            'age_distribution': age_dist,
            'average_age': round(avg_age, 1),
        }

# Stats
has = lambda f: sum(1 for v in const_results.values() if v.get(f))
print(f"  swing_voters: {has('swing_voters')}/165")
print(f"  first_time_voters: {has('first_time_voters')}/165")
print(f"  top_communities: {has('top_communities')}/165")
print(f"  age_distribution: {has('age_distribution')}/165")

# Update JSONs
print("\nUpdating constituency files...")
updated = 0
for filepath in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(filepath))[0]
    if bn == 'index': continue
    
    with open(filepath, encoding='utf-8') as f:
        existing = json.load(f)
    
    dist = existing.get('district', '')
    const = str(existing.get('constituency', ''))
    cr = const_results.get((dist, const))
    if not cr: continue
    
    if cr['swing_voters'] > 0:
        existing['swing_voters'] = cr['swing_voters']
    if cr['first_time_voters'] > 0:
        existing['first_time_voters'] = cr['first_time_voters']
    if cr['top_communities']:
        existing['top_communities'] = cr['top_communities']
    if cr['age_distribution']:
        existing['age_distribution'] = cr['age_distribution']
    if cr['average_age'] > 0:
        existing['average_age'] = cr['average_age']
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)
    updated += 1

print(f"  Updated {updated} files")

# Final check
print("\n=== FINAL ===")
fields = ['swing_voters', 'first_time_voters', 'age_distribution', 'average_age', 'top_communities']
for field in fields:
    count = sum(1 for fp in glob.glob(os.path.join(CONST_DIR, '*.json'))
                if os.path.splitext(os.path.basename(fp))[0] != 'index'
                and field in json.load(open(fp, encoding='utf-8'))
                and json.load(open(fp, encoding='utf-8'))[field])
    print(f"  {field}: {count}/165")

d = json.load(open(os.path.join(CONST_DIR, 'Kathmandu_1.json'), encoding='utf-8'))
print(f"\nSample (Kathmandu_1):")
print(f"  total_voters: {d.get('total_voters', 0):,}")
print(f"  swing_voters: {d.get('swing_voters', 0):,}")
print(f"  first_time_voters: {d.get('first_time_voters', 0):,}")
print(f"  age_distribution: {d.get('age_distribution', {})}")
print(f"  average_age: {d.get('average_age', 0)}")
tc = d.get('top_communities', {})
print(f"  top_communities ({len(tc)}): {dict(list(tc.items())[:5])}")

nat_s = sum(json.load(open(fp, encoding='utf-8')).get('swing_voters', 0) 
            for fp in glob.glob(os.path.join(CONST_DIR, '*.json'))
            if os.path.splitext(os.path.basename(fp))[0] != 'index')
nat_f = sum(json.load(open(fp, encoding='utf-8')).get('first_time_voters', 0)
            for fp in glob.glob(os.path.join(CONST_DIR, '*.json'))
            if os.path.splitext(os.path.basename(fp))[0] != 'index')
print(f"\nNational swing: {nat_s:,}")
print(f"National first-time: {nat_f:,}")
