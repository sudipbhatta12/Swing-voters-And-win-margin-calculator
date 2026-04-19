"""
Fix ENP for all 165 constituencies.
Recalculates ENP from actual FPTP candidate vote shares,
then cascades the fix to win_target, votes_needed, capture_rate, difficulty.
"""
import json, glob, os

CONST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'website', 'data', 'constituencies')

PROVINCE_TURNOUT = {
    'Koshi Province': 0.61, 'Madhesh Province': 0.57, 'Bagmati Province': 0.65,
    'Gandaki Province': 0.67, 'Lumbini Province': 0.63, 'Karnali Province': 0.66,
    'Sudurpashchim Province': 0.65
}

changes = []
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    
    d = json.load(open(fp, encoding='utf-8'))
    e79 = d.get('election_2079', {})
    ptv = d.get('path_to_victory', {})
    cands = e79.get('candidates', [])
    total_valid = e79.get('total_valid_votes', 0)
    
    old_enp = ptv.get('enp', 5.0)
    
    # Calculate correct ENP from candidate vote shares
    if total_valid > 0 and cands:
        shares = [c.get('votes', 0) / total_valid for c in cands if c.get('votes', 0) > 0]
        hhi = sum(s**2 for s in shares)
        new_enp = round(1 / hhi, 1) if hhi > 0 else 3.0
    else:
        new_enp = 3.0  # default fallback
    
    # Recalculate win_target with correct ENP
    total_voters = d.get('total_voters', 0)
    province = d.get('province', '')
    turnout_rate = PROVINCE_TURNOUT.get(province, 0.63)
    estimated_turnout = round(total_voters * turnout_rate)
    
    winner_votes = e79.get('winner_votes', 0) or 0
    
    enp_target = round(estimated_turnout / (new_enp + 1)) if new_enp > 0 else estimated_turnout
    winner_based = round(winner_votes * 0.85) if winner_votes > 0 else enp_target
    new_wt = max(winner_based, enp_target)
    
    rsp_base = ptv.get('rsp_base_votes', 0)
    swing_pool = ptv.get('swing_pool', 0)
    
    new_vn = max(0, new_wt - rsp_base)
    new_cr = round(new_vn / swing_pool * 100, 1) if swing_pool > 0 else 0
    
    if new_cr <= 15:
        new_diff = 'leaning_rsp'
    elif new_cr <= 30:
        new_diff = 'competitive'
    elif new_cr <= 50:
        new_diff = 'challenging'
    else:
        new_diff = 'uphill'
    
    old_wt = ptv.get('win_target', 0)
    old_diff = ptv.get('difficulty', '')
    
    # Update the JSON
    ptv['enp'] = new_enp
    ptv['win_target'] = new_wt
    ptv['votes_needed'] = new_vn
    ptv['required_capture_rate'] = new_cr
    ptv['difficulty'] = new_diff
    ptv['estimated_turnout'] = estimated_turnout
    ptv['turnout_rate'] = turnout_rate
    
    d['path_to_victory'] = ptv
    
    with open(fp, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    
    if old_enp != new_enp or old_wt != new_wt:
        changes.append({
            'name': bn, 'old_enp': old_enp, 'new_enp': new_enp,
            'old_wt': old_wt, 'new_wt': new_wt,
            'old_diff': old_diff, 'new_diff': new_diff
        })

# Report
print(f"Updated {len(changes)} constituencies with corrected ENP\n")

# Show ENP distribution
from collections import Counter
enp_counter = Counter()
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    d = json.load(open(fp, encoding='utf-8'))
    enp_counter[d.get('path_to_victory', {}).get('enp', 0)] += 1

print("New ENP Distribution:")
for val, cnt in sorted(enp_counter.items()):
    print(f"  ENP {val:>4}: {cnt} constituencies {'█' * cnt}")

# Show difficulty distribution
diff_counter = Counter()
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    d = json.load(open(fp, encoding='utf-8'))
    diff_counter[d.get('path_to_victory', {}).get('difficulty', '')] += 1

print("\nNew Difficulty Distribution:")
for d_name, cnt in sorted(diff_counter.items()):
    print(f"  {d_name:20s}: {cnt}")

# Show notable changes
print("\nBiggest ENP changes:")
changes.sort(key=lambda x: abs(x['old_enp'] - x['new_enp']), reverse=True)
for c in changes[:10]:
    print(f"  {c['name']:25s}  ENP: {c['old_enp']}->{c['new_enp']}  WT: {c['old_wt']:,}->{c['new_wt']:,}  Diff: {c['old_diff']}->{c['new_diff']}")
