#!/usr/bin/env python3
"""
Fix voter math: set total_voters = total_male + total_female
for all constituencies where they don't match.
Then rebuild index.json.
"""
import json, glob, os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')

print("=" * 70)
print("FIX VOTER MATH — total_voters = total_male + total_female")
print("=" * 70)

fixed = 0
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.basename(fp)
    if bn == 'index.json':
        continue
    
    with open(fp, 'r', encoding='utf-8') as f:
        d = json.load(f)
    
    male = d.get('total_male', 0)
    female = d.get('total_female', 0)
    old_total = d.get('total_voters', 0)
    correct_total = male + female
    
    if old_total != correct_total and male > 0 and female > 0:
        diff = old_total - correct_total
        d['total_voters'] = correct_total
        
        # Also fix path_to_victory.total_voters
        ptv = d.get('path_to_victory', {})
        if ptv and ptv.get('total_voters') == old_total:
            ptv['total_voters'] = correct_total
            # Recalc swing_pool = total_voters - rsp_base_votes
            rsp_base = ptv.get('rsp_base_votes', 0)
            ptv['swing_pool'] = correct_total - rsp_base
            d['path_to_victory'] = ptv
        
        with open(fp, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
        
        fixed += 1
        if abs(diff) > 5:
            print(f"  ⚠ {bn}: {old_total:,} → {correct_total:,} (diff={diff:+,})")
        else:
            print(f"  ✅ {bn}: {old_total:,} → {correct_total:,} (diff={diff:+,})")

print(f"\n  Fixed {fixed} files")

# Rebuild index.json
print("\n━━━ Rebuilding index.json ━━━")
entries = []
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.basename(fp).replace('.json', '')
    if bn == 'index':
        continue
    with open(fp, 'r', encoding='utf-8') as f:
        d = json.load(f)
    e79 = d.get('election_2079', {})
    ptv = d.get('path_to_victory', {})
    entries.append({
        'id': bn, 'file': bn + '.json',
        'province': d.get('province', ''),
        'district': d.get('district', ''),
        'constituency': d.get('constituency', ''),
        'total_voters': d.get('total_voters', 0),
        'total_male': d.get('total_male', 0),
        'total_female': d.get('total_female', 0),
        'total_stations': len(d.get('polling_stations', [])),
        'swing_voters': d.get('swing_voters', 0),
        'first_time_voters': d.get('first_time_voters', 0),
        'winner_2079': e79.get('winner_party', ''),
        'margin_2079': e79.get('margin_pct', 0),
        'rsp_vote_share_2079': e79.get('rsp_vote_share', 0),
        'rsp_rank_2079': e79.get('rsp_rank', 0),
        'required_capture_rate': ptv.get('required_capture_rate', 0),
        'difficulty': ptv.get('difficulty', ''),
        'local_levels': d.get('local_levels', []),
        'migration_risk_score': d.get('migration_risk_score', 0.0),
    })

with open(os.path.join(CONST_DIR, 'index.json'), 'w', encoding='utf-8') as f:
    json.dump(entries, f, ensure_ascii=False, indent=2)
print(f"  ✅ Rebuilt index.json with {len(entries)} entries")

total_v = sum(e['total_voters'] for e in entries)
print(f"  📊 New national total: {total_v:,}")

print("\n" + "=" * 70)
print("✅ VOTER MATH FIX COMPLETE")
print("=" * 70)
