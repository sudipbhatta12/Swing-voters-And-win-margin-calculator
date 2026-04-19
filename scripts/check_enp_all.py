import json, glob, os
from collections import Counter

CONST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'website', 'data', 'constituencies')

enp_values = []
enp_counts = Counter()

for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    d = json.load(open(fp, encoding='utf-8'))
    enp = d.get('path_to_victory', {}).get('enp', None)
    enp_values.append((bn, enp))
    enp_counts[enp] += 1

print("=== ENP Distribution Across All 165 Constituencies ===")
for val, cnt in sorted(enp_counts.items()):
    print(f"  ENP = {val}: {cnt} constituencies ({cnt/165*100:.0f}%)")

print(f"\nTotal constituencies: {len(enp_values)}")
print(f"Unique ENP values: {len(enp_counts)}")

if len(enp_counts) == 1:
    print("\n❌ BUG CONFIRMED: ALL constituencies have the SAME ENP!")
    print("   ENP is NOT being calculated per constituency.")

# Show a few examples with their actual candidate data to verify
print("\n=== Sample ENP vs Actual Candidates ===")
samples = ['Kathmandu_1', 'Chitawan_2', 'Jhapa_1', 'Kathmandu_9', 'Dolakha_1']
for bn, enp in enp_values:
    if bn in samples:
        d = json.load(open(os.path.join(CONST_DIR, bn + '.json'), encoding='utf-8'))
        cands = d.get('election_2079', {}).get('candidates', [])
        total_v = d.get('election_2079', {}).get('total_valid_votes', 0)
        
        # Calculate correct ENP
        if total_v > 0 and cands:
            shares = [c.get('votes', 0) / total_v for c in cands if c.get('votes', 0) > 0]
            hhi = sum(s**2 for s in shares)
            correct_enp = round(1/hhi, 1) if hhi > 0 else 0
        else:
            correct_enp = 0
        
        print(f"\n  {bn}: JSON ENP={enp}, Calculated ENP={correct_enp}, Candidates={len(cands)}")
        for c in cands[:5]:
            v = c.get('votes', 0)
            share = v/total_v*100 if total_v else 0
            print(f"    {c.get('party_abbrev', c.get('party','')[:10]):10s} {v:>8,} ({share:.1f}%)")
