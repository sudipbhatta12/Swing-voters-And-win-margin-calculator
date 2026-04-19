#!/usr/bin/env python3
"""Audit all constituency JSON fields — find stale, missing, or inconsistent data."""
import json, glob, os

CONST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'website', 'data', 'constituencies')

# Collect all keys and values
all_keys = {}
issues = []

for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    d = json.load(open(fp, encoding='utf-8'))
    
    for k in d:
        if k not in all_keys:
            all_keys[k] = {'count': 0, 'empty': 0, 'zero': 0, 'samples': []}
        all_keys[k]['count'] += 1
        val = d[k]
        if val is None or val == '' or val == {} or val == []:
            all_keys[k]['empty'] += 1
        if val == 0:
            all_keys[k]['zero'] += 1
        if len(all_keys[k]['samples']) < 2:
            all_keys[k]['samples'].append((bn, val if not isinstance(val, (dict,list)) or len(str(val)) < 100 else f'{type(val).__name__}({len(val)} items)'))

print("=" * 80)
print("FIELD AUDIT — All 165 Constituency JSONs")
print("=" * 80)
print(f"{'FIELD':<25s} | {'PRESENT':>7s} | {'EMPTY':>5s} | {'ZERO':>4s} | SAMPLE")
print("-" * 80)
for k in sorted(all_keys.keys()):
    info = all_keys[k]
    sample_val = str(info['samples'][0][1])[:50] if info['samples'] else ''
    flag = ''
    if info['count'] < 165:
        flag = ' ⚠ MISSING IN SOME'
    if info['empty'] > 0:
        flag += f' ⚠ {info["empty"]} EMPTY'
    if info['zero'] > 0 and k not in ('constituency',):
        flag += f' ({info["zero"]} zeros)'
    print(f"{k:<25s} | {info['count']:>3}/165 | {info['empty']:>5} | {info['zero']:>4} | {sample_val}{flag}")

# Specific checks
print()
print("=" * 80)
print("CRITICAL CONSISTENCY CHECKS")
print("=" * 80)

# 1. Path to Victory — does win_target match with total_voters?
print("\n1. PATH TO VICTORY vs TOTAL_VOTERS:")
ptv_issues = 0
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    d = json.load(open(fp, encoding='utf-8'))
    tv = d.get('total_voters', 0)
    ptv = d.get('path_to_victory', {})
    wt = ptv.get('win_target', 0)
    sw = d.get('swing_voters', 0)
    # Win target should be roughly 50% of expected turnout
    # If total_voters changed but PTV wasn't recalculated, wt could be stale
    if wt > 0 and tv > 0:
        # Expected: win_target ~ total_voters * 0.65 / 2 (assuming 65% turnout, 50%+1 to win)
        expected_min = tv * 0.55 * 0.3  # very loose lower bound
        expected_max = tv * 0.75 * 0.6  # very loose upper bound
        if wt < expected_min or wt > expected_max:
            ptv_issues += 1
            if ptv_issues <= 5:
                print(f"  ⚠ {bn}: total={tv:,}, win_target={wt:,}, ratio={wt/tv:.2%}")
if ptv_issues == 0:
    print("  ✓ All look reasonable")
else:
    print(f"  ⚠ {ptv_issues} constituencies have unusual win_target ratios")

# 2. Swing voters - should be < total_voters
print("\n2. SWING VOTERS vs TOTAL:")
sw_issues = 0
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    d = json.load(open(fp, encoding='utf-8'))
    tv = d.get('total_voters', 0)
    sw = d.get('swing_voters', 0)
    if sw > tv and tv > 0:
        sw_issues += 1
        print(f"  ⚠ {bn}: swing={sw:,} > total={tv:,}")
    if sw == 0 and tv > 0:
        sw_issues += 1
        print(f"  ⚠ {bn}: swing=0 but total={tv:,}")
if sw_issues == 0:
    print("  ✓ All swing < total")

# 3. First-time voters - should be < total_voters
print("\n3. FIRST-TIME VOTERS vs TOTAL:")
ft_issues = 0
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    d = json.load(open(fp, encoding='utf-8'))
    tv = d.get('total_voters', 0)
    ft = d.get('first_time_voters', 0)
    if ft > tv * 0.5 and tv > 0:
        ft_issues += 1
        print(f"  ⚠ {bn}: first_time={ft:,} is {ft/tv:.0%} of total={tv:,}")
if ft_issues == 0:
    print("  ✓ All reasonable")

# 4. Election data — sanity check
print("\n4. ELECTION 2079 DATA:")
e79_issues = 0
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    d = json.load(open(fp, encoding='utf-8'))
    e79 = d.get('election_2079', {})
    if not e79:
        e79_issues += 1
if e79_issues > 0:
    print(f"  ⚠ {e79_issues} constituencies MISSING election_2079 data")
else:
    print("  ✓ All 165 have election_2079")

# 5. Age distribution should sum close to total_voters
print("\n5. AGE DISTRIBUTION vs TOTAL:")
age_issues = 0
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    d = json.load(open(fp, encoding='utf-8'))
    tv = d.get('total_voters', 0)
    ad = d.get('age_distribution', {})
    age_sum = sum(ad.values()) if ad else 0
    if tv > 0 and age_sum > 0:
        ratio = age_sum / tv
        if abs(ratio - 1.0) > 0.1:  # more than 10% off
            age_issues += 1
            if age_issues <= 5:
                print(f"  ⚠ {bn}: age_sum={age_sum:,} vs total={tv:,} (ratio={ratio:.2f})")
if age_issues == 0:
    print("  ✓ All within 10% of total")
else:
    print(f"  ⚠ {age_issues} have age distribution > 10% off from total")

# 6. RSP members total vs members list count
print("\n6. RSP MEMBERS CONSISTENCY:")
rsp_issues = 0
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    d = json.load(open(fp, encoding='utf-8'))
    rsp = d.get('rsp_members', {})
    if isinstance(rsp, dict) and 'total' in rsp:
        declared = rsp['total']
        actual = len(rsp.get('members', []))
        if declared != actual:
            rsp_issues += 1
            if rsp_issues <= 5:
                print(f"  ⚠ {bn}: declared={declared} but list has {actual}")
if rsp_issues == 0:
    print("  ✓ All totals match member list counts")

# 7. Check local_levels list vs mapping
print("\n7. LOCAL LEVELS IN JSON vs MAPPING:")
mapping = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'website', 'data', 'constituency_local_level_mapping.json'), encoding='utf-8'))
ll_issues = 0
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    d = json.load(open(fp, encoding='utf-8'))
    dist = d.get('district', '')
    const = str(d.get('constituency', ''))
    json_ll = set(d.get('local_levels', []))
    map_ll = set(mapping.get(dist, {}).get(const, {}).get('local_level_wards', {}).keys())
    if json_ll != map_ll and map_ll:
        ll_issues += 1
        if ll_issues <= 5:
            extra_json = json_ll - map_ll
            extra_map = map_ll - json_ll
            print(f"  ⚠ {bn}: JSON has {len(json_ll)}, mapping has {len(map_ll)}")
            if extra_json: print(f"      In JSON only: {extra_json}")
            if extra_map: print(f"      In mapping only: {extra_map}")
if ll_issues == 0:
    print("  ✓ All match")
else:
    print(f"  ⚠ {ll_issues} constituencies have mismatched local_levels")

print("\n" + "=" * 80)
print("SUMMARY OF POTENTIAL ISSUES")
print("=" * 80)
