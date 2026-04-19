#!/usr/bin/env python3
"""Report brain drain data by district, sorted by risk level."""
from load_brain_drain import load_brain_drain_data
from collections import Counter

data = load_brain_drain_data()
dists = data.get('districts', {})
print(f'Total districts with data: {len(dists)}')
print()

risk_order = {'CRITICAL': 0, 'HIGH': 1, 'MODERATE': 2, 'LOW': 3}
sorted_d = sorted(dists.items(), key=lambda x: (risk_order.get(x[1]['risk'], 5), x[1]['growth_rate']))

print(f'{"RISK":10s} | {"DISTRICT":20s} | {"GROWTH":>8s} | {"POP 2011":>11s} | {"POP 2078":>11s} | {"CHANGE":>11s} | ABSENTEES')
print('-' * 110)
for d, info in sorted_d:
    print(f'{info["risk"]:10s} | {d:20s} | {info["growth_rate"]:+6.2f}%  | {info["pop_2011"]:>11,} | {info["pop_2078"]:>11,} | {info["change"]:>+11,} | {info["absentees"]:>9,} ({info["absentee_pct"]}%)')

print()
risk_counts = Counter(info['risk'] for info in dists.values())
print('Summary by Risk Level:')
for r in ['CRITICAL', 'HIGH', 'MODERATE', 'LOW']:
    print(f'  {r}: {risk_counts.get(r, 0)} districts')

print()
print('Districts with migration cause:')
for d, info in sorted_d:
    if info.get('migration_cause'):
        print(f'  {d:20s} [{info["risk"]:8s}] -> {info["migration_cause"]}')

print()
print('Municipalities with data:')
munis = data.get('municipalities', {})
print(f'  {len(munis)} municipalities loaded')
for m, info in list(munis.items())[:5]:
    print(f'  {m}: {info}')
