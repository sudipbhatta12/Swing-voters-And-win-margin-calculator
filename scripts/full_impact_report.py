#!/usr/bin/env python3
"""
Compare original (git HEAD) vs fixed data — show ALL cascading changes.
"""
import json, os, glob, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')
PROJECT_DIR = os.path.join(SCRIPT_DIR, '..')

# Load current (fixed) data
fixed = {}
for f in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(f))[0]
    if bn == 'index': continue
    fixed[bn] = json.load(open(f, encoding='utf-8'))

# Load original data from git
original = {}
for bn in fixed:
    try:
        result = subprocess.run(
            ['git', 'show', f'HEAD:website/data/constituencies/{bn}.json'],
            capture_output=True, text=True, encoding='utf-8', cwd=PROJECT_DIR
        )
        if result.returncode == 0:
            original[bn] = json.loads(result.stdout)
    except:
        pass

# Compare
changes = []
totals = {'total_voters': [0,0], 'total_male': [0,0], 'total_female': [0,0], 
          'swing_voters': [0,0], 'first_time_voters': [0,0], 'stations': [0,0]}

for bn in sorted(fixed.keys()):
    if bn not in original:
        continue
    
    o = original[bn]
    f = fixed[bn]
    
    diffs = {}
    for key in ['total_voters', 'total_male', 'total_female', 'swing_voters', 'first_time_voters']:
        ov = o.get(key, 0)
        fv = f.get(key, 0)
        totals[key][0] += ov
        totals[key][1] += fv
        if ov != fv:
            diffs[key] = (ov, fv, fv - ov)
    
    os_count = len(o.get('polling_stations', []))
    fs_count = len(f.get('polling_stations', []))
    totals['stations'][0] += os_count
    totals['stations'][1] += fs_count
    if os_count != fs_count:
        diffs['stations'] = (os_count, fs_count, fs_count - os_count)
    
    if diffs:
        changes.append((bn, diffs))

print(f"=== WARD-LEVEL FIX: FULL IMPACT REPORT ===")
print(f"Constituencies changed: {len(changes)} / 165")
print()

# National totals
print(f"{'Metric':<20} {'Original':>12} {'Fixed':>12} {'Change':>10} {'%':>7}")
print("-" * 65)
for key, label in [('total_voters','Total Voters'), ('total_male','Male Voters'), 
                    ('total_female','Female Voters'), ('swing_voters','Swing Voters'),
                    ('first_time_voters','First-Time'), ('stations','Stations')]:
    ov, fv = totals[key]
    diff = fv - ov
    pct = (diff / ov * 100) if ov else 0
    print(f"{label:<20} {ov:>12,} {fv:>12,} {diff:>+10,} {pct:>+6.1f}%")

print()
print(f"=== PER-CONSTITUENCY CHANGES ===")
print(f"{'Constituency':<25} {'Voters':>10} {'Swing':>10} {'1stTime':>10} {'Stations':>8}")
print("-" * 68)
for bn, diffs in changes:
    v = diffs.get('total_voters', (0,0,0))
    s = diffs.get('swing_voters', (0,0,0))
    ft = diffs.get('first_time_voters', (0,0,0))
    st = diffs.get('stations', (0,0,0))
    print(f"{bn:<25} {v[2]:>+10,} {s[2]:>+10,} {ft[2]:>+10,} {st[2]:>+8}")
