#!/usr/bin/env python3
"""
P0 FIX SCRIPT — Fix Province Typo + Rebuild index.json
=======================================================
Fixes:
  1. "Sudurpaschim Province" → "Sudurpashchim Province" in all JSONs
  2. Rebuilds index.json from the 165 individual constituency JSONs
"""
import json, glob, os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')

print("=" * 70)
print("P0 FIX — Province Typo + Index Rebuild")
print("=" * 70)

# ═══════════════════════════════════════════════════════════════
# FIX 1: Province name typo
# ═══════════════════════════════════════════════════════════════
print("\n━━━ FIX 1: Province Name Typo ━━━")
typo_fixed = 0
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.basename(fp)
    if bn == 'index.json':
        continue
    with open(fp, 'r', encoding='utf-8') as f:
        d = json.load(f)
    
    changed = False
    if d.get('province') == 'Sudurpaschim Province':
        d['province'] = 'Sudurpashchim Province'
        changed = True
    
    if changed:
        with open(fp, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
        typo_fixed += 1
        print(f"  ✅ Fixed: {bn}")

if typo_fixed == 0:
    print("  ✅ No province typos found (already fixed)")
else:
    print(f"  ✅ Fixed {typo_fixed} files")

# ═══════════════════════════════════════════════════════════════
# FIX 2: Rebuild index.json
# ═══════════════════════════════════════════════════════════════
print("\n━━━ FIX 2: Rebuild index.json ━━━")

entries = []
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.basename(fp).replace('.json', '')
    if bn == 'index':
        continue
    
    with open(fp, 'r', encoding='utf-8') as f:
        d = json.load(f)
    
    e79 = d.get('election_2079', {})
    ptv = d.get('path_to_victory', {})
    
    entry = {
        'id': bn,
        'file': bn + '.json',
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
    }
    entries.append(entry)

index_path = os.path.join(CONST_DIR, 'index.json')
with open(index_path, 'w', encoding='utf-8') as f:
    json.dump(entries, f, ensure_ascii=False, indent=2)

print(f"  ✅ Rebuilt index.json with {len(entries)} entries")

# Verify totals
total_voters = sum(e['total_voters'] for e in entries)
total_swing = sum(e['swing_voters'] for e in entries)
print(f"  📊 Total voters: {total_voters:,}")
print(f"  📊 Total swing: {total_swing:,}")
print(f"  📊 Provinces: {len(set(e['province'] for e in entries))}")

print("\n" + "=" * 70)
print("✅ ALL P0 FIXES APPLIED")
print("=" * 70)
print("\nNext: Run 'python ceo_master_audit.py' to verify fixes")
