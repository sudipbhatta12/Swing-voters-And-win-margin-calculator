#!/usr/bin/env python3
"""Check municipality sharing across Mahottari constituencies and look at ward-level detail."""
import json, os
from collections import defaultdict

CONST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'website', 'data', 'constituencies')

# Check all Mahottari constituencies for municipality overlap
all_munis = defaultdict(list)  # muni -> list of constituencies
for i in range(1, 5):
    path = os.path.join(CONST_DIR, f'Mahottari_{i}.json')
    with open(path, encoding='utf-8') as f:
        d = json.load(f)
    munis = set()
    for s in d.get('polling_stations', []):
        munis.add(s.get('municipality', ''))
    for m in munis:
        all_munis[m].append(f'Mahottari-{i}')
    print(f"Mahottari-{i}: total={d['total_voters']:>8,}  stations={len(d['polling_stations'])}  munis={sorted(munis)}")

print(f"\nMUNICIPALITY SHARING:")
for m in sorted(all_munis.keys()):
    constituencies = all_munis[m]
    shared = " [SHARED]" if len(constituencies) > 1 else ""
    print(f"  {m}: {constituencies}{shared}")

# Now check the same for a BIGGER sample
print(f"\n\n=== GLOBAL: Municipalities shared across constituencies ===")
global_munis = defaultdict(list)
for f in sorted(os.listdir(CONST_DIR)):
    if not f.endswith('.json') or f == 'index.json':
        continue
    path = os.path.join(CONST_DIR, f)
    with open(path, encoding='utf-8') as fh:
        d = json.load(fh)
    if not isinstance(d, dict):
        continue
    name = os.path.splitext(f)[0]
    munis = set()
    for s in d.get('polling_stations', []):
        munis.add(s.get('municipality', ''))
    for m in munis:
        global_munis[m].append(name)

shared_count = 0
for m, constits in sorted(global_munis.items()):
    if len(constits) > 1:
        shared_count += 1

print(f"Total unique municipalities: {len(global_munis)}")
print(f"Municipalities shared across 2+ constituencies: {shared_count}")

# Show first 20 shared ones
shown = 0
for m, constits in sorted(global_munis.items()):
    if len(constits) > 1 and shown < 20:
        print(f"  {m}: {constits}")
        shown += 1
