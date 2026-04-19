#!/usr/bin/env python3
"""
FINAL COMPREHENSIVE VERIFICATION — ALL 165 CONSTITUENCIES
=========================================================
Checks every data field for completeness, consistency, and correctness.
"""
import json, os, glob
from collections import Counter

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')
MAPPING_FILE = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituency_local_level_mapping.json')
BRIEFING_DIR = os.path.join(SCRIPT_DIR, '..', 'briefings')

mapping = json.load(open(MAPPING_FILE, encoding='utf-8'))

errors = []
warnings = []
stats = Counter()

def err(const, msg):
    errors.append(f"❌ {const}: {msg}")
    
def warn(const, msg):
    warnings.append(f"⚠ {const}: {msg}")

files = sorted(glob.glob(os.path.join(CONST_DIR, '*.json')))
const_files = [f for f in files if os.path.splitext(os.path.basename(f))[0] != 'index']

print(f"Verifying {len(const_files)} constituency files...\n")

total_voters_all = 0
total_swing_all = 0
total_first_time_all = 0
total_stations_all = 0

for fp in const_files:
    bn = os.path.splitext(os.path.basename(fp))[0]
    d = json.load(open(fp, encoding='utf-8'))
    stats['total'] += 1
    
    dist = d.get('district', '')
    const = str(d.get('constituency', ''))
    province = d.get('province', '')
    
    # ══════════════════════════════════════════
    # 1. BASIC FIELDS
    # ══════════════════════════════════════════
    if not dist: err(bn, "Missing district")
    if not const: err(bn, "Missing constituency number")
    if not province: err(bn, "Missing province")
    
    # ══════════════════════════════════════════
    # 2. TOTAL VOTERS
    # ══════════════════════════════════════════
    tv = d.get('total_voters', 0)
    male = d.get('male_voters', 0)
    female = d.get('female_voters', 0)
    
    if tv == 0: err(bn, "total_voters is 0")
    elif tv < 1000: warn(bn, f"total_voters unusually low: {tv}")
    elif tv > 500000: warn(bn, f"total_voters unusually high: {tv}")
    
    if male + female != tv and tv > 0:
        warn(bn, f"male({male}) + female({female}) = {male+female} != total({tv})")
    
    total_voters_all += tv
    
    # ══════════════════════════════════════════
    # 3. LOCAL LEVELS
    # ══════════════════════════════════════════
    local_levels = d.get('local_levels', [])
    if not local_levels: err(bn, "No local_levels")
    
    # Verify against mapping
    map_entry = mapping.get(dist, {}).get(const, {})
    if map_entry:
        map_lls = list(map_entry.get('local_level_wards', {}).keys())
        if len(local_levels) != len(map_lls):
            err(bn, f"local_levels count ({len(local_levels)}) != mapping ({len(map_lls)})")
        stats['ll_match'] += 1
    else:
        err(bn, f"Not found in mapping file: {dist}/{const}")
    
    # ══════════════════════════════════════════
    # 4. POLLING STATIONS
    # ══════════════════════════════════════════
    stations = d.get('polling_stations', [])
    if not stations: err(bn, "No polling_stations")
    
    total_stations_all += len(stations)
    
    has_swing = 0
    has_first_time = 0
    has_top_community = 0
    station_voter_sum = 0
    
    for s in stations:
        if not isinstance(s, dict): continue
        if s.get('swing_voters', 0) > 0: has_swing += 1
        if s.get('first_time', 0) > 0: has_first_time += 1
        if s.get('top_community'): has_top_community += 1
        station_voter_sum += s.get('total', 0)
    
    swing_total = sum(s.get('swing_voters', 0) for s in stations if isinstance(s, dict))
    ft_total = sum(s.get('first_time', 0) for s in stations if isinstance(s, dict))
    total_swing_all += swing_total
    total_first_time_all += ft_total
    
    if has_swing == 0 and len(stations) > 0:
        warn(bn, f"No stations have swing_voters data ({len(stations)} stations)")
    elif has_swing < len(stations) * 0.5:
        warn(bn, f"Only {has_swing}/{len(stations)} stations have swing_voters")
    
    if has_first_time == 0 and len(stations) > 0:
        warn(bn, f"No stations have first_time data")
    
    if has_top_community == 0 and len(stations) > 0:
        warn(bn, f"No stations have top_community data")
    
    # Check station totals approximately match
    if tv > 0 and station_voter_sum > 0:
        ratio = station_voter_sum / tv
        if abs(ratio - 1.0) > 0.05:
            warn(bn, f"Station voter sum ({station_voter_sum:,}) differs from total ({tv:,}) by {abs(ratio-1)*100:.1f}%")
    
    # ══════════════════════════════════════════
    # 5. ELECTION 2079
    # ══════════════════════════════════════════
    e79 = d.get('election_2079', {})
    if not e79:
        err(bn, "No election_2079 data")
    else:
        if not e79.get('winner_party'): warn(bn, "No winner_party in election_2079")
        if not e79.get('rsp_votes') and e79.get('rsp_votes') != 0:
            warn(bn, "No rsp_votes in election_2079")
        rsp_v = e79.get('rsp_votes', 0) or 0
        if rsp_v == 0: warn(bn, "rsp_votes is 0 in election_2079")
        
        gap = e79.get('gap_to_winner_abs', 0) or 0
        rank = e79.get('rsp_rank', 0) or 0
        if rank > 1 and gap == 0:
            warn(bn, f"RSP rank #{rank} but gap_to_winner_abs is 0")
        stats['e79'] += 1
    
    # ══════════════════════════════════════════
    # 6. PATH TO VICTORY
    # ══════════════════════════════════════════
    ptv = d.get('path_to_victory', {})
    if not ptv:
        err(bn, "No path_to_victory")
    else:
        cap = ptv.get('required_capture_rate', 0)
        enp = ptv.get('enp', 0)
        wt = ptv.get('win_target', 0)
        rsp_base = ptv.get('rsp_base_votes', 0)
        sp = ptv.get('swing_pool', 0)
        diff = ptv.get('difficulty', '')
        
        if enp == 0: err(bn, "PTV enp is 0")
        if wt == 0: err(bn, "PTV win_target is 0")
        if sp == 0: err(bn, "PTV swing_pool is 0")
        
        # Verify capture rate calculation
        needed = max(0, wt - rsp_base)
        expected_cap = round(needed / sp * 100, 1) if sp > 0 else 0
        if abs(expected_cap - cap) > 0.2:
            err(bn, f"Capture rate mismatch: stored={cap}%, computed={expected_cap}%")
        
        # Check difficulty matches capture rate
        if cap <= 15 and diff != 'leaning_rsp':
            warn(bn, f"cap={cap}% but difficulty='{diff}' (expected leaning_rsp)")
        elif 15 < cap <= 25 and diff != 'competitive':
            warn(bn, f"cap={cap}% but difficulty='{diff}' (expected competitive)")
        elif 25 < cap <= 40 and diff != 'challenging':
            warn(bn, f"cap={cap}% but difficulty='{diff}' (expected challenging)")
        elif cap > 40 and diff != 'uphill':
            warn(bn, f"cap={cap}% but difficulty='{diff}' (expected uphill)")
        
        # PTV total_voters should match main total_voters
        ptv_tv = ptv.get('total_voters', 0)
        if ptv_tv != tv:
            err(bn, f"PTV total_voters ({ptv_tv:,}) != main total_voters ({tv:,})")
        
        stats['ptv'] += 1
    
    # ══════════════════════════════════════════
    # 7. CENSUS MACRODATA
    # ══════════════════════════════════════════
    cm = d.get('census_macrodata', {})
    if not cm:
        err(bn, "No census_macrodata")
    else:
        if cm.get('total_ethnic_groups', 0) == 0: warn(bn, "census: total_ethnic_groups is 0")
        if not cm.get('caste_ethnicity'): err(bn, "census: no caste_ethnicity")
        if not cm.get('religion'): err(bn, "census: no religion")
        if not cm.get('mother_tongue'): err(bn, "census: no mother_tongue")
        if not cm.get('literacy'): warn(bn, "census: no literacy")
        if not cm.get('census_population'): warn(bn, "census: no census_population")
        stats['census'] += 1
    
    # ══════════════════════════════════════════
    # 8. AGE DISTRIBUTION
    # ══════════════════════════════════════════
    age = d.get('age_distribution', {})
    if not age:
        warn(bn, "No age_distribution")
    else:
        age_total = sum(age.values())
        if age_total == 0: err(bn, "age_distribution sums to 0")
        stats['age'] += 1
    
    # ══════════════════════════════════════════
    # 9. COMMUNITIES
    # ══════════════════════════════════════════
    comm = d.get('communities', {})
    if not comm:
        warn(bn, "No communities data")
    else:
        stats['communities'] += 1
    
    # ══════════════════════════════════════════
    # 10. BRIEFING FILE EXISTS
    # ══════════════════════════════════════════
    briefing_fn = f"{bn}_Briefing.html"
    briefing_fp = os.path.join(BRIEFING_DIR, briefing_fn)
    if not os.path.exists(briefing_fp):
        err(bn, f"Briefing file not found: {briefing_fn}")
    else:
        stats['briefing'] += 1
        fsize = os.path.getsize(briefing_fp)
        if fsize < 50000:
            warn(bn, f"Briefing file unusually small: {fsize:,} bytes")

# ══════════════════════════════════════════
# REPORT
# ══════════════════════════════════════════
print("=" * 70)
print("FINAL VERIFICATION REPORT — ALL 165 CONSTITUENCIES")
print("=" * 70)

print(f"\n📊 COVERAGE:")
print(f"  Constituency files:     {stats['total']}/165")
print(f"  Mapping matches:        {stats['ll_match']}/165")
print(f"  Election 2079 data:     {stats['e79']}/165")
print(f"  Path to Victory:        {stats['ptv']}/165")
print(f"  Census macrodata:       {stats['census']}/165")
print(f"  Age distribution:       {stats['age']}/165")
print(f"  Communities:            {stats['communities']}/165")
print(f"  Briefing files:         {stats['briefing']}/165")

print(f"\n📈 TOTALS:")
print(f"  Total voters:           {total_voters_all:,}")
print(f"  Total stations:         {total_stations_all:,}")
print(f"  Total swing voters:     {total_swing_all:,}")
print(f"  Total first-time:       {total_first_time_all:,}")

# Difficulty distribution
diffs = Counter()
for fp in const_files:
    d = json.load(open(fp, encoding='utf-8'))
    diff = d.get('path_to_victory', {}).get('difficulty', 'unknown')
    diffs[diff] += 1
print(f"\n🎯 DIFFICULTY DISTRIBUTION:")
for diff in ['leaning_rsp', 'competitive', 'challenging', 'uphill', 'unknown']:
    if diffs[diff]:
        print(f"  {diff}: {diffs[diff]}")

print(f"\n{'='*70}")
print(f"❌ ERRORS: {len(errors)}")
print(f"{'='*70}")
if errors:
    for e in sorted(errors):
        print(f"  {e}")
else:
    print("  NONE — All clean! ✅")

print(f"\n{'='*70}")
print(f"⚠ WARNINGS: {len(warnings)}")
print(f"{'='*70}")
if warnings:
    for w in sorted(warnings):
        print(f"  {w}")
else:
    print("  NONE — Perfect! ✅")

print(f"\n{'='*70}")
if len(errors) == 0:
    print("✅ VERIFICATION PASSED — ALL 165 CONSTITUENCIES CLEAN")
elif len(errors) < 5:
    print(f"⚠ MOSTLY CLEAN — {len(errors)} errors to investigate")
else:
    print(f"❌ ISSUES FOUND — {len(errors)} errors need fixing")
print(f"{'='*70}")
