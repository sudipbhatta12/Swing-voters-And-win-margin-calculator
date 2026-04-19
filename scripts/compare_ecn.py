#!/usr/bin/env python3
"""Compare our data vs ECN correct numbers for Mahottari."""
import json, os

correct = {
    'Mahottari_1': {'total': 105456, 'male': 56126, 'female': 49328},
    'Mahottari_2': {'total': 107411, 'male': 58773, 'female': 48638},
    'Mahottari_3': {'total': 110247, 'male': 59864, 'female': 50383},
    'Mahottari_4': {'total': 107606, 'male': 60150, 'female': 47456},
}

CONST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'website', 'data', 'constituencies')

for name, ecn in correct.items():
    path = os.path.join(CONST_DIR, f'{name}.json')
    d = json.load(open(path, encoding='utf-8'))
    our_total = d.get('total_voters', 0)
    our_male = d.get('total_male', 0)
    our_female = d.get('total_female', 0)
    stations = d.get('polling_stations', [])
    munis = sorted(set(s.get('municipality', '') for s in stations))
    
    diff = our_total - ecn['total']
    print(f"{name}:")
    print(f"  ECN:  total={ecn['total']:>8,}  M={ecn['male']:>6,}  F={ecn['female']:>6,}")
    print(f"  Ours: total={our_total:>8,}  M={our_male:>6,}  F={our_female:>6,}")
    print(f"  DIFF: {diff:>+8,} ({diff/ecn['total']*100:+.1f}%)")
    print(f"  Stations: {len(stations)}, Munis: {munis}")
    
    # Show station breakdown by municipality
    from collections import defaultdict
    muni_stats = defaultdict(lambda: {'total': 0, 'male': 0, 'female': 0, 'stations': 0})
    for s in stations:
        m = s.get('municipality', '')
        muni_stats[m]['total'] += s.get('total', 0)
        muni_stats[m]['male'] += s.get('male', 0)
        muni_stats[m]['female'] += s.get('female', 0)
        muni_stats[m]['stations'] += 1
    
    for m in sorted(muni_stats.keys()):
        ms = muni_stats[m]
        print(f"    {m}: {ms['total']:>8,} voters ({ms['stations']} stations)")
    print()

# District total  
ecn_dist = sum(e['total'] for e in correct.values())
our_dist = 0
for i in range(1, 5):
    d = json.load(open(os.path.join(CONST_DIR, f'Mahottari_{i}.json'), encoding='utf-8'))
    our_dist += d.get('total_voters', 0)
print(f"District total:")
print(f"  ECN:  {ecn_dist:>10,}")
print(f"  Ours: {our_dist:>10,}")
print(f"  DIFF: {our_dist - ecn_dist:>+10,}")
