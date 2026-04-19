"""
Final comprehensive data verification across all 165 constituency JSONs.
Checks that all recent changes (Option B win_target, PR data, FPTP fixes) are consistent.
"""
import json, os, glob

CONST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'website', 'data', 'constituencies')

errors = []
warnings = []
stats = {
    'total': 0, 'has_fptp': 0, 'has_pr': 0, 'has_ptv': 0,
    'has_swing': 0, 'has_stations': 0, 'has_census': 0,
    'has_ses': 0, 'has_brain_drain': 0, 'has_communities': 0,
    'difficulties': {}, 'rsp_contested': 0, 'rsp_won': 0,
}

for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    stats['total'] += 1
    d = json.load(open(fp, encoding='utf-8'))
    
    # Basic fields
    tv = d.get('total_voters', 0)
    if tv == 0: errors.append(f'{bn}: total_voters is 0')
    
    male = d.get('total_male', 0)
    female = d.get('total_female', 0)
    if male + female > 0 and abs((male + female) - tv) > tv * 0.05:
        warnings.append(f'{bn}: male({male})+female({female})={male+female} != total({tv})')
    
    sw = d.get('swing_voters', 0)
    ft = d.get('first_time_voters', 0)
    if sw > 0: stats['has_swing'] += 1
    if sw > tv: errors.append(f'{bn}: swing_voters({sw}) > total_voters({tv})')
    
    # Polling stations
    stations = d.get('polling_stations', [])
    if stations: stats['has_stations'] += 1
    station_total = sum(s.get('total', 0) for s in stations if isinstance(s, dict))
    if stations and station_total > 0 and abs(station_total - tv) > tv * 0.05:
        warnings.append(f'{bn}: station_sum({station_total}) != total_voters({tv}), diff={abs(station_total-tv)}')
    
    # Path to Victory
    ptv = d.get('path_to_victory', {})
    if ptv: stats['has_ptv'] += 1
    wt = ptv.get('win_target', 0)
    vn = ptv.get('votes_needed', 0)
    cr = ptv.get('required_capture_rate', 0)
    rb = ptv.get('rsp_base_votes', 0)
    diff = ptv.get('difficulty', '')
    
    if wt == 0: errors.append(f'{bn}: PTV win_target is 0')
    if diff: stats['difficulties'][diff] = stats['difficulties'].get(diff, 0) + 1
    
    # Verify PTV internal consistency
    if wt and rb >= 0:
        expected_vn = max(0, wt - rb)
        if vn != expected_vn:
            errors.append(f'{bn}: votes_needed({vn}) != win_target({wt})-rsp_base({rb})={expected_vn}')
    
    # FPTP 2079
    e79 = d.get('election_2079', {})
    if e79 and e79.get('winner_party'):
        stats['has_fptp'] += 1
        winner_v = e79.get('winner_votes', 0) or 0
        rsp_v = e79.get('rsp_votes', 0) or 0
        rsp_r = e79.get('rsp_rank', 0) or 0
        total_valid = e79.get('total_valid_votes', 0) or 0
        
        if rsp_v > 0: stats['rsp_contested'] += 1
        if e79.get('winner_party') in ['RSP', 'रास्वपा', 'Rastriya Swatantra Party']:
            stats['rsp_won'] += 1
        
        # Verify win_target vs actual winner (Option B check)
        if winner_v > 0 and wt > 0:
            ratio = wt / winner_v
            if ratio < 0.5:
                warnings.append(f'{bn}: win_target({wt}) still < 50% of winner({winner_v}), ratio={ratio:.1%}')
            elif ratio > 1.5:
                warnings.append(f'{bn}: win_target({wt}) > 150% of winner({winner_v}), ratio={ratio:.1%}')
        
        # Verify candidates list
        cands = e79.get('candidates', [])
        if not cands:
            warnings.append(f'{bn}: no candidates list in FPTP data')
        elif len(cands) > 0:
            cand_sum = sum(c.get('votes', 0) for c in cands)
            if total_valid > 0 and abs(cand_sum - total_valid) > total_valid * 0.05:
                warnings.append(f'{bn}: candidate_votes_sum({cand_sum}) != total_valid({total_valid})')
    
    # PR 2079
    pr = d.get('election_2079_pr', {})
    if pr and pr.get('winner_party'):
        stats['has_pr'] += 1
        pr_rsp = pr.get('rsp_votes', 0) or 0
        pr_total = pr.get('total_valid_votes', 0) or 0
        if pr_total == 0: warnings.append(f'{bn}: PR total_valid_votes is 0')
    
    # Census, SES, Brain Drain
    if d.get('census'): stats['has_census'] += 1
    if d.get('ses_profile'): stats['has_ses'] += 1
    if d.get('brain_drain'): stats['has_brain_drain'] += 1
    if d.get('top_communities'): stats['has_communities'] += 1

# Report
print("=" * 60)
print("COMPREHENSIVE DATA VERIFICATION REPORT")
print("=" * 60)
print(f"\nTotal constituencies: {stats['total']}")
print(f"\nData Coverage:")
print(f"  FPTP 2079 results:   {stats['has_fptp']}/165")
print(f"  PR 2079 results:     {stats['has_pr']}/165")
print(f"  Path to Victory:     {stats['has_ptv']}/165")
print(f"  Swing voters:        {stats['has_swing']}/165")
print(f"  Polling stations:    {stats['has_stations']}/165")
print(f"  Census data:         {stats['has_census']}/165")
print(f"  SES profile:         {stats['has_ses']}/165")
print(f"  Brain drain:         {stats['has_brain_drain']}/165")
print(f"  Communities:         {stats['has_communities']}/165")

print(f"\nRSP Performance:")
print(f"  RSP contested FPTP:  {stats['rsp_contested']}/165")
print(f"  RSP won FPTP:        {stats['rsp_won']}/165")

print(f"\nDifficulty Distribution:")
for d_name, cnt in sorted(stats['difficulties'].items()):
    print(f"  {d_name:20s}: {cnt}")

print(f"\n{'='*60}")
print(f"ERRORS ({len(errors)}):")
for e in errors[:20]:
    print(f"  ❌ {e}")
if len(errors) > 20: print(f"  ... and {len(errors)-20} more")

print(f"\nWARNINGS ({len(warnings)}):")
for w in warnings[:20]:
    print(f"  ⚠ {w}")
if len(warnings) > 20: print(f"  ... and {len(warnings)-20} more")

print(f"\n{'='*60}")
print(f"RESULT: {'PASS' if len(errors) == 0 else 'ISSUES FOUND'}")
print(f"  {len(errors)} errors, {len(warnings)} warnings")
