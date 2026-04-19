#!/usr/bin/env python3
"""
PHASE 1: Audit election data structure across all 165 constituencies.
Maps all fields present in election_2079 and election_2074.
"""
import json, os, glob
from collections import Counter, defaultdict

CONST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'website', 'data', 'constituencies')

# ── Gather all fields ──
e79_fields = Counter()
e74_fields = Counter()
e79_issues = []
e74_issues = []

has_e79 = has_e74 = 0
no_rsp = 0
no_gap = 0
no_candidates = 0

for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    d = json.load(open(fp, encoding='utf-8'))
    
    # ── Election 2079 ──
    e79 = d.get('election_2079', {})
    if e79:
        has_e79 += 1
        for k in e79.keys():
            e79_fields[k] += 1
        
        # Check for issues
        rsp_v = e79.get('rsp_votes', 0) or 0
        if rsp_v == 0: no_rsp += 1
        
        gap = e79.get('gap_to_winner_abs', 0) or 0
        rank = e79.get('rsp_rank', 0) or 0
        if rank > 1 and gap == 0: no_gap += 1
        
        cands = e79.get('candidates', [])
        if not cands: no_candidates += 1
        
        # Consistency checks
        total_valid = e79.get('total_valid_votes', 0) or 0
        winner_votes = e79.get('winner_votes', 0) or 0
        
        # Check if candidates vote sum matches total_valid
        if cands:
            cand_sum = sum(c.get('votes', 0) for c in cands if isinstance(c, dict))
            if total_valid > 0 and abs(cand_sum - total_valid) > 10:
                e79_issues.append(f"{bn}: candidate vote sum ({cand_sum:,}) != total_valid ({total_valid:,})")
        
        # Check winner is actually top vote-getter
        if cands and winner_votes > 0:
            max_votes = max((c.get('votes', 0) for c in cands if isinstance(c, dict)), default=0)
            if max_votes != winner_votes:
                e79_issues.append(f"{bn}: winner_votes ({winner_votes:,}) != max candidate votes ({max_votes:,})")
        
        # Check RSP rank
        if cands and rsp_v > 0:
            rsp_cands = [c for c in cands if isinstance(c, dict) and c.get('party', '').upper() in ['RSP', 'RASTRIYA SWATANTRA PARTY', 'रास्वप']]
            if rsp_cands:
                actual_rsp_votes = rsp_cands[0].get('votes', 0)
                if actual_rsp_votes != rsp_v:
                    e79_issues.append(f"{bn}: rsp_votes ({rsp_v:,}) != RSP candidate votes ({actual_rsp_votes:,})")
        
        # Check gap calculation
        if rsp_v > 0 and winner_votes > 0 and rank > 1:
            expected_gap = winner_votes - rsp_v
            if gap > 0 and abs(expected_gap - gap) > 10:
                e79_issues.append(f"{bn}: gap ({gap:,}) != winner_votes({winner_votes:,}) - rsp_votes({rsp_v:,}) = {expected_gap:,}")
    
    # ── Election 2074 ──
    e74 = d.get('election_2074', {})
    if e74:
        has_e74 += 1
        for k in e74.keys():
            e74_fields[k] += 1

# ── REPORT ──
print("=" * 70)
print("ELECTION DATA AUDIT")
print("=" * 70)

print(f"\n📊 ELECTION 2079:")
print(f"  Has data: {has_e79}/165")
print(f"  RSP votes = 0: {no_rsp}/165")
print(f"  gap_to_winner = 0 (rank > 1): {no_gap}/165")
print(f"  No candidates list: {no_candidates}/165")
print(f"\n  Fields present:")
for k, v in sorted(e79_fields.items(), key=lambda x: -x[1]):
    print(f"    {k}: {v}/165")

print(f"\n📊 ELECTION 2074:")
print(f"  Has data: {has_e74}/165")
print(f"\n  Fields present:")
for k, v in sorted(e74_fields.items(), key=lambda x: -x[1]):
    print(f"    {k}: {v}/165")

print(f"\n{'='*70}")
print(f"ELECTION 2079 ISSUES: {len(e79_issues)}")
print(f"{'='*70}")
if e79_issues:
    for issue in sorted(e79_issues):
        print(f"  ❌ {issue}")
else:
    print("  NONE ✅")

# Show sample data for one constituency
print(f"\n{'='*70}")
print("SAMPLE: Kathmandu_1")
print(f"{'='*70}")
d = json.load(open(os.path.join(CONST_DIR, 'Kathmandu_1.json'), encoding='utf-8'))
e79 = d.get('election_2079', {})
for k, v in sorted(e79.items()):
    if k == 'candidates':
        print(f"  candidates: [{len(v)} entries]")
        for c in v[:5]:
            print(f"    {c}")
    else:
        print(f"  {k}: {v}")

e74 = d.get('election_2074', {})
print(f"\n  election_2074:")
for k, v in sorted(e74.items()):
    if k == 'candidates':
        print(f"    candidates: [{len(v)} entries]")
    else:
        print(f"    {k}: {v}")
