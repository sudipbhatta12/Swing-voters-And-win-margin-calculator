"""Quick verification of sample constituency data."""
import json, os

CONST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'website', 'data', 'constituencies')

# Check Kathmandu_1 (well-known constituency)
for bn in ['Kathmandu_1', 'Chitawan_1', 'Kaski_1', 'Eastern_Rukum_1', 'Rupandehi_1']:
    fp = os.path.join(CONST_DIR, f'{bn}.json')
    if not os.path.exists(fp): continue
    d = json.load(open(fp, encoding='utf-8'))
    e79 = d.get('election_2079', {})
    pr = d.get('election_2079_pr', {})
    
    print(f"\n{'='*60}")
    print(f"  {bn}")
    print(f"{'='*60}")
    print(f"  FPTP:")
    print(f"    Winner: {e79.get('winner_party')} ({e79.get('winner_name','')[:20]})")
    print(f"    Winner votes: {e79.get('winner_votes',0):,}")
    print(f"    Runner-up: {e79.get('runner_up_party')} ({e79.get('runner_up_name','')[:20]})")
    print(f"    Margin: {e79.get('margin_absolute',0):,} ({e79.get('margin_pct',0)}%)")
    print(f"    Total valid: {e79.get('total_valid_votes',0):,}")
    print(f"    RSP: {e79.get('rsp_votes',0):,} votes, rank {e79.get('rsp_rank',0)}, share {e79.get('rsp_vote_share',0)}%")
    print(f"    Gap to winner: {e79.get('gap_to_winner_abs',0):,}")
    print(f"    Candidates: {e79.get('total_candidates',0)}")
    cands = e79.get('candidates', [])
    for c in cands[:5]:
        print(f"      #{c['rank']}: {c['party_abbrev']} - {c['votes']:,}")
    
    if pr:
        print(f"  PR:")
        print(f"    Winner: {pr.get('winner_party')} ({pr.get('winner_votes',0):,})")
        print(f"    RSP: {pr.get('rsp_votes',0):,} votes, rank {pr.get('rsp_rank',0)}, share {pr.get('rsp_vote_share',0)}%")
        print(f"    Top parties:")
        for p in pr.get('top_parties', [])[:5]:
            print(f"      #{p['rank']}: {p['party_abbrev']} - {p['votes']:,} ({p['vote_share']}%)")

# Overall summary stats
print(f"\n\n{'='*60}")
print("OVERALL SUMMARY")
print(f"{'='*60}")

import glob
from collections import Counter

total = 0
has_fptp = has_pr = has_rsp_fptp = has_rsp_pr = 0
has_candidates = has_winner_votes = has_gap = 0
rsp_won_fptp = rsp_won_pr = 0
total_rsp_fptp_votes = total_rsp_pr_votes = 0

for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    total += 1
    d2 = json.load(open(fp, encoding='utf-8'))
    e = d2.get('election_2079', {})
    p = d2.get('election_2079_pr', {})
    
    if e: has_fptp += 1
    if p: has_pr += 1
    if e.get('candidates'): has_candidates += 1
    if e.get('winner_votes'): has_winner_votes += 1
    if e.get('gap_to_winner_abs', -1) >= 0: has_gap += 1
    
    rv = e.get('rsp_votes', 0) or 0
    if rv > 0: has_rsp_fptp += 1; total_rsp_fptp_votes += rv
    if e.get('rsp_rank') == 1: rsp_won_fptp += 1
    
    prv = p.get('rsp_votes', 0) or 0
    if prv > 0: has_rsp_pr += 1; total_rsp_pr_votes += prv
    if p.get('rsp_rank') == 1: rsp_won_pr += 1

print(f"  Total constituencies: {total}")
print(f"  Has FPTP data: {has_fptp}/{total}")
print(f"  Has PR data: {has_pr}/{total}")
print(f"  Has candidates list: {has_candidates}/{total}")
print(f"  Has winner_votes: {has_winner_votes}/{total}")
print(f"  Has gap_to_winner: {has_gap}/{total}")
print(f"")
print(f"  RSP FPTP: contested {has_rsp_fptp}, won {rsp_won_fptp}")
print(f"  RSP PR: contested {has_rsp_pr}, won {rsp_won_pr}")
print(f"  Total RSP FPTP votes: {total_rsp_fptp_votes:,}")
print(f"  Total RSP PR votes: {total_rsp_pr_votes:,}")
print(f"  PR advantage: {total_rsp_pr_votes - total_rsp_fptp_votes:+,}")
