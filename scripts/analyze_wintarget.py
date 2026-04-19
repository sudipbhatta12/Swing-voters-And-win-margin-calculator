import json, os, glob

base = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'website', 'data', 'constituencies')
results = []
for fp in sorted(glob.glob(os.path.join(base, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    d = json.load(open(fp, encoding='utf-8'))
    ptv = d.get('path_to_victory', {})
    e79 = d.get('election_2079', {})
    wt = ptv.get('win_target', 0)
    tv = d.get('total_voters', 0)
    enp = ptv.get('enp', 3)
    winner_v = e79.get('winner_votes', 0) or 0
    if wt and winner_v:
        gap = winner_v - wt
        ratio = wt / winner_v
        results.append((bn, tv, wt, enp, winner_v, gap, ratio))

# Sort by gap (winner votes - win_target)
results.sort(key=lambda x: x[5], reverse=True)
print('Top 15 where win_target is MUCH LOWER than actual winner votes:')
print(f'{"Name":25} {"Voters":>8} {"WinTarget":>10} {"ENP":>5} {"WinnerVotes":>11} {"Gap":>8} {"WT/WV":>6}')
for bn,tv,wt,enp,wv,gap,r in results[:15]:
    print(f'{bn:25} {tv:8,} {wt:10,} {enp:5.1f} {wv:11,} {gap:8,} {r:6.1%}')

print()
# Summary  
wts = [wt for _,_,wt,_,_,_,_ in results]
wvs = [wv for _,_,_,_,wv,_,_ in results]
rats = [r for _,_,_,_,_,_,r in results]
print(f'Total constituencies analyzed: {len(results)}')
print(f'Average win_target: {sum(wts)/len(wts):,.0f}')
print(f'Average actual winner votes: {sum(wvs)/len(wvs):,.0f}')
print(f'Average win_target/winner ratio: {sum(rats)/len(rats):.1%}')

# How many where win_target < 70% of winner votes
low = sum(1 for r in rats if r < 0.7)
vlow = sum(1 for r in rats if r < 0.5)
print(f'Win_target < 70% of winner: {low}/{len(results)}')
print(f'Win_target < 50% of winner: {vlow}/{len(results)}')
