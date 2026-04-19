#!/usr/bin/env python3
"""
Phase 1.3: Fix election gap text
Phase 1.4: Populate census_macrodata from nso_census_data.json
"""
import json, os, glob

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')
NSO_FILE = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'nso_census_data.json')
MAPPING_FILE = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituency_local_level_mapping.json')

mapping = json.load(open(MAPPING_FILE, encoding='utf-8'))

# ═══════════════════════════════════════════════
# Phase 1.3: Fix election 2079 gap
# ═══════════════════════════════════════════════
print("=== Phase 1.3: Checking election 2079 gap ===")
gaps_fixed = 0
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    d = json.load(open(fp, encoding='utf-8'))
    e79 = d.get('election_2079', {})
    
    # Ensure gap fields exist
    gap_abs = e79.get('gap_to_winner_abs', 0)
    gap_pct = e79.get('gap_to_winner_pct', 0)
    rsp_votes = e79.get('rsp_votes', 0) or 0
    rsp_rank = e79.get('rsp_rank', 0)
    
    if gap_abs == 0 and rsp_rank and rsp_rank > 1:
        # Calculate gap from margin if RSP didn't win
        winner_votes = e79.get('winner_votes', 0) or 0
        if winner_votes > 0 and rsp_votes > 0:
            gap_abs = winner_votes - rsp_votes
            gap_pct = round(gap_abs / (winner_votes + rsp_votes) * 100, 1)
            e79['gap_to_winner_abs'] = gap_abs
            e79['gap_to_winner_pct'] = gap_pct
            gaps_fixed += 1
    
    d['election_2079'] = e79
    with open(fp, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=2)

print(f"  Fixed {gaps_fixed} election gaps")

# Sample
d = json.load(open(os.path.join(CONST_DIR, 'Kathmandu_1.json'), encoding='utf-8'))
e79 = d.get('election_2079', {})
print(f"  KTM-1: gap_abs={e79.get('gap_to_winner_abs')}, gap_pct={e79.get('gap_to_winner_pct')}")
print(f"  KTM-1: rsp_votes={e79.get('rsp_votes')}, rsp_rank={e79.get('rsp_rank')}")

# ═══════════════════════════════════════════════
# Phase 1.4: Populate census_macrodata
# ═══════════════════════════════════════════════
print("\n=== Phase 1.4: Populating census_macrodata ===")

# Load NSO data
if not os.path.exists(NSO_FILE):
    print(f"  ⚠ NSO census file not found: {NSO_FILE}")
else:
    nso = json.load(open(NSO_FILE, encoding='utf-8'))
    print(f"  NSO data keys: {list(nso.keys())}")
    
    # Check structure
    districts = nso.get('districts', {})
    municipalities = nso.get('municipalities', {})
    wards = nso.get('wards', {})
    print(f"  Districts: {len(districts)}, Municipalities: {len(municipalities)}, Wards: {len(wards)}")
    
    # For each constituency, aggregate census_macrodata from its local levels
    populated = 0
    for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
        bn = os.path.splitext(os.path.basename(fp))[0]
        if bn == 'index': continue
        d = json.load(open(fp, encoding='utf-8'))
        dist = d.get('district', '')
        const = str(d.get('constituency', ''))
        
        ll_wards = mapping.get(dist, {}).get(const, {}).get('local_level_wards', {})
        
        # Aggregate across all local levels in this constituency
        agg = {
            'caste_ethnicity': {},
            'religion': {},
            'mother_tongue': {},
            'literacy': {},
            'marital_status': {},
            'total_ethnic_groups': 0,
        }
        
        found_any = False
        for ne_muni in ll_wards:
            # Try to find this muni in NSO data
            muni_data = municipalities.get(ne_muni, {})
            if not muni_data:
                # Try without suffix
                for nso_name, nso_data in municipalities.items():
                    if ne_muni.startswith(nso_name) or nso_name.startswith(ne_muni):
                        muni_data = nso_data
                        break
            
            if muni_data:
                found_any = True
                for field in ['caste_ethnicity', 'religion', 'mother_tongue']:
                    fd = muni_data.get(field, {})
                    for k, v in fd.items():
                        if isinstance(v, (int, float)):
                            agg[field][k] = agg[field].get(k, 0) + v
                
                for field in ['literacy', 'marital_status']:
                    fd = muni_data.get(field, {})
                    for k, v in fd.items():
                        if isinstance(v, (int, float)):
                            agg[field][k] = agg[field].get(k, 0) + v
        
        if found_any:
            agg['total_ethnic_groups'] = len(agg.get('caste_ethnicity', {}))
            d['census_macrodata'] = agg
            with open(fp, 'w', encoding='utf-8') as f:
                json.dump(d, f, ensure_ascii=False, indent=2)
            populated += 1
    
    print(f"  Populated census_macrodata in {populated}/165 constituencies")
    
    # Show sample
    d = json.load(open(os.path.join(CONST_DIR, 'Kathmandu_1.json'), encoding='utf-8'))
    cm = d.get('census_macrodata', {})
    print(f"  KTM-1 census_macrodata:")
    print(f"    ethnic_groups: {cm.get('total_ethnic_groups', 0)}")
    print(f"    literacy: {cm.get('literacy', {})}")
    ce = cm.get('caste_ethnicity', {})
    print(f"    top castes: {dict(sorted(ce.items(), key=lambda x: -x[1])[:5])}")
