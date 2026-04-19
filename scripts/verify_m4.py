#!/usr/bin/env python3
import json, os
CONST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'website', 'data', 'constituencies')
d = json.load(open(os.path.join(CONST_DIR, 'Mahottari_4.json'), encoding='utf-8'))
munis = sorted(set(s.get('municipality','') for s in d['polling_stations']))
print(f"Mahottari_4: {d['total_voters']:,} voters, {len(d['polling_stations'])} stations")
print(f"Municipalities: {munis}")
print(f"Matihani present: {'Matihani' in munis}")
print(f"Loharpatti present: {'Loharpatti' in munis}")
print(f"Manara Shisawa present: {'Manara Shisawa' in munis}")
# Regenerate just this one briefing to verify
