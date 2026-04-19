"""
Option B Win Target Fix:
win_target = max(winner_2079_votes * 0.85, estimated_turnout / (ENP + 1))

This gives a realistic target based on what the last winner actually got,
with a floor of the ENP-based minimum plurality.
"""
import json, os, glob

CONST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'website', 'data', 'constituencies')

updated = 0
changes = []
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    d = json.load(open(fp, encoding='utf-8'))
    
    ptv = d.get('path_to_victory', {})
    e79 = d.get('election_2079', {})
    tv = d.get('total_voters', 0)
    if tv == 0: continue
    
    # Get current values
    old_wt = ptv.get('win_target', 0)
    enp = ptv.get('enp', 3.0)
    turnout_rate = ptv.get('turnout_rate', 0.65)
    estimated_turnout = ptv.get('estimated_turnout', round(tv * turnout_rate))
    rsp_base = ptv.get('rsp_base_votes', 0)
    swing_pool = ptv.get('swing_pool', tv)
    
    # Winner votes from 2079
    winner_votes = e79.get('winner_votes', 0) or 0
    
    # Option B formula
    enp_target = round(estimated_turnout / (enp + 1))
    winner_based = round(winner_votes * 0.85) if winner_votes > 0 else enp_target
    new_wt = max(winner_based, enp_target)
    
    # Recalculate derived values
    votes_needed = max(0, new_wt - rsp_base)
    capture_rate = round(votes_needed / swing_pool * 100, 1) if swing_pool > 0 else 0
    
    # Difficulty thresholds (same as before)
    if capture_rate <= 15:
        difficulty = 'leaning_rsp'
    elif capture_rate <= 25:
        difficulty = 'competitive'
    elif capture_rate <= 40:
        difficulty = 'challenging'
    else:
        difficulty = 'uphill'
    
    # Update PTV
    ptv['win_target'] = new_wt
    ptv['votes_needed'] = votes_needed
    ptv['required_capture_rate'] = capture_rate
    ptv['difficulty'] = difficulty
    
    if new_wt != old_wt:
        changes.append((bn, old_wt, new_wt, winner_votes, enp))
    
    d['path_to_victory'] = ptv
    with open(fp, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    updated += 1

print(f"Updated: {updated}/165")
print(f"Changed: {len(changes)}/165")
print()

# Show some sample changes
changes.sort(key=lambda x: x[2] - x[1], reverse=True)
print(f"{'Name':25} {'Old WinT':>10} {'New WinT':>10} {'Change':>8} {'WinnerV':>10} {'ENP':>5}")
for bn, old, new, wv, enp in changes[:15]:
    print(f"{bn:25} {old:10,} {new:10,} {new-old:+8,} {wv:10,} {enp:5.1f}")

# Summary
old_avg = sum(c[1] for c in changes) / len(changes) if changes else 0
new_avg = sum(c[2] for c in changes) / len(changes) if changes else 0
print(f"\nAverage old win_target: {old_avg:,.0f}")
print(f"Average new win_target: {new_avg:,.0f}")
print(f"Average increase: {new_avg - old_avg:+,.0f}")
