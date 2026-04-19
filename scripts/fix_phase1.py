#!/usr/bin/env python3
"""
Phase 1.1: Enrich polling station data in constituency JSONs.
Merges swing_voters, first_time, top_community from statistics.json station_breakdown
into the constituency JSON polling_stations array.

Phase 1.2: Recalculate Path to Victory using updated total_voters.

Phase 1.3: Fix election 2079 gap (ensure gap fields are populated).
"""
import json, os, glob

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')
RAW_DIR = r'c:\Users\Man In Black\Downloads\folder\data'
MAPPING_FILE = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituency_local_level_mapping.json')

mapping = json.load(open(MAPPING_FILE, encoding='utf-8'))

# ═══════════════════════════════════════════════
# Load all station_breakdown data
# ═══════════════════════════════════════════════
print("Loading station_breakdown from all districts...")
all_stations = {}  # (muni, ward, name_prefix) -> station_data
all_stations_by_mw = {}  # (muni, ward) -> [station_data]

for prov in range(1, 8):
    prov_dir = os.path.join(RAW_DIR, f'Province_{prov}')
    if not os.path.isdir(prov_dir): continue
    for dn in os.listdir(prov_dir):
        sf = os.path.join(prov_dir, dn, 'statistics.json')
        if not os.path.exists(sf): continue
        stats = json.load(open(sf, encoding='utf-8'))
        for s in stats.get('station_breakdown', []):
            muni = s.get('region', '')
            ward = str(s.get('ward', ''))
            name = s.get('name', '')
            key = (muni, ward)
            if key not in all_stations_by_mw:
                all_stations_by_mw[key] = []
            all_stations_by_mw[key].append(s)

total_raw = sum(len(v) for v in all_stations_by_mw.values())
print(f"  {total_raw} raw stations loaded across {len(all_stations_by_mw)} (muni,ward) pairs")

# ═══════════════════════════════════════════════
# Phase 1.1: Enrich polling stations
# ═══════════════════════════════════════════════
print("\n=== Phase 1.1: Enriching polling stations ===")
enriched = 0
matched = 0
unmatched = 0

for filepath in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(filepath))[0]
    if bn == 'index': continue
    
    with open(filepath, encoding='utf-8') as f:
        data = json.load(f)
    
    stations = data.get('polling_stations', [])
    changed = False
    
    for ps in stations:
        muni = ps.get('municipality', '')
        ward = str(ps.get('ward', ''))
        ps_name = ps.get('name', '')
        
        # Find matching raw station
        candidates = all_stations_by_mw.get((muni, ward), [])
        
        best = None
        if len(candidates) == 1:
            best = candidates[0]
        elif len(candidates) > 1:
            # Try exact name match
            for c in candidates:
                if c.get('name', '') == ps_name:
                    best = c
                    break
            # Try prefix match
            if not best:
                for c in candidates:
                    cn = c.get('name', '')
                    if cn and ps_name and (cn.startswith(ps_name[:10]) or ps_name.startswith(cn[:10])):
                        best = c
                        break
            # Try total match
            if not best:
                for c in candidates:
                    if c.get('total', 0) == ps.get('total', -1):
                        best = c
                        break
        
        if best:
            matched += 1
            # Add swing_voters
            sv = best.get('swing_voters', 0)
            if isinstance(sv, (int, float)):
                ps['swing_voters'] = int(sv)
            
            # Add first_time
            ft = best.get('first_time', 0)
            if isinstance(ft, (int, float)):
                ps['first_time'] = int(ft)
            
            # Add top_community
            tc = best.get('top_community', {})
            if isinstance(tc, dict) and tc:
                ps['top_community'] = tc
            
            # Add migration_risk if present
            mr = best.get('migration_risk', '')
            if mr:
                ps['migration_risk'] = mr
            
            changed = True
        else:
            unmatched += 1
    
    if changed:
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        enriched += 1

print(f"  Enriched: {enriched}/165 files")
print(f"  Matched: {matched} stations")
print(f"  Unmatched: {unmatched} stations")

# ═══════════════════════════════════════════════
# Phase 1.2: Recalculate Path to Victory
# ═══════════════════════════════════════════════
print("\n=== Phase 1.2: Recalculating Path to Victory ===")
ptv_updated = 0

for filepath in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(filepath))[0]
    if bn == 'index': continue
    
    with open(filepath, encoding='utf-8') as f:
        data = json.load(f)
    
    tv = data.get('total_voters', 0)
    sw = data.get('swing_voters', 0)
    ft = data.get('first_time_voters', 0)
    
    # Get RSP base from election 2079
    e79 = data.get('election_2079', {})
    rsp_votes = e79.get('rsp_votes', 0) or 0
    rsp_share = e79.get('rsp_vote_share', 0) or 0
    
    if tv == 0:
        continue
    
    # Calculate
    turnout_rate = 0.65
    estimated_turnout = round(tv * turnout_rate)
    win_target = estimated_turnout // 2 + 1
    rsp_base = rsp_votes  # use actual 2079 votes as base
    votes_needed = max(0, win_target - rsp_base)
    
    # Capture rate: what % of swing pool needs to be captured
    swing_pool = sw if sw > 0 else max(1, tv - rsp_base)
    capture_rate = round(votes_needed / swing_pool * 100, 1) if swing_pool > 0 else 0
    
    # Difficulty based on capture rate
    if capture_rate <= 15:
        difficulty = 'leaning_rsp'
    elif capture_rate <= 25:
        difficulty = 'competitive'
    elif capture_rate <= 40:
        difficulty = 'challenging'
    else:
        difficulty = 'uphill'
    
    data['path_to_victory'] = {
        'total_voters': tv,
        'estimated_turnout': estimated_turnout,
        'turnout_rate': turnout_rate,
        'win_target': win_target,
        'rsp_base_votes': rsp_base,
        'swing_pool': swing_pool,
        'votes_needed': votes_needed,
        'required_capture_rate': capture_rate,
        'difficulty': difficulty,
        'rsp_2079_votes': rsp_votes,
        'rsp_2079_share': rsp_share,
    }
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    ptv_updated += 1

print(f"  Updated {ptv_updated}/165 path_to_victory")

# Sample
d = json.load(open(os.path.join(CONST_DIR, 'Kathmandu_1.json'), encoding='utf-8'))
ptv = d['path_to_victory']
print(f"\n  Sample (KTM-1): total={ptv['total_voters']:,}, turnout={ptv['estimated_turnout']:,}, ")
print(f"    win_target={ptv['win_target']:,}, rsp_base={ptv['rsp_base_votes']:,}, ")
print(f"    needed={ptv['votes_needed']:,}, capture={ptv['required_capture_rate']}%, difficulty={ptv['difficulty']}")

# ═══════════════════════════════════════════════
# Verify enrichment
# ═══════════════════════════════════════════════
print("\n=== Verification ===")
for fp in ['Kathmandu_1.json', 'Gorkha_2.json', 'Morang_1.json']:
    full = os.path.join(CONST_DIR, fp)
    if not os.path.exists(full): continue
    d2 = json.load(open(full, encoding='utf-8'))
    ps2 = d2.get('polling_stations', [])
    has_sw = sum(1 for s in ps2 if s.get('swing_voters', 0) > 0)
    has_ft = sum(1 for s in ps2 if s.get('first_time', 0) > 0)
    has_tc = sum(1 for s in ps2 if s.get('top_community'))
    print(f"  {fp}: {len(ps2)} stations, swing={has_sw}, first_time={has_ft}, top_community={has_tc}")
