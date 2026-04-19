#!/usr/bin/env python3
"""Check how many constituencies had voter counts changed by the ward filtering."""
import json, os, glob, re

BRIEFING_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'briefings')
CONST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'website', 'data', 'constituencies')

results = []
total_orig = 0
total_new = 0

for filepath in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    basename = os.path.splitext(os.path.basename(filepath))[0]
    if basename == 'index':
        continue
    
    # Read original JSON voters
    with open(filepath, encoding='utf-8') as f:
        d = json.load(f)
    if not isinstance(d, dict):
        continue
    orig_voters = d.get('total_voters', 0)
    orig_stations = len(d.get('polling_stations', []))
    
    # Read briefing HTML voters
    briefing_path = os.path.join(BRIEFING_DIR, f'{basename}_Briefing.html')
    if not os.path.exists(briefing_path):
        continue
    
    with open(briefing_path, 'r', encoding='utf-8') as f:
        html = f.read()
    
    match = re.search(r'data-i18n="total_voters"[^<]*<[^>]*>[^<]*<[^>]*>([^<]+)<', html, re.DOTALL)
    new_voters_str = match.group(1).replace(',', '') if match else str(orig_voters)
    try:
        new_voters = int(new_voters_str)
    except ValueError:
        new_voters = orig_voters
    
    # Count stations in briefing
    match2 = re.search(r'All Polling Stations[^(]*\((\d+)\)', html)
    new_stations = int(match2.group(1)) if match2 else orig_stations
    
    diff = orig_voters - new_voters
    total_orig += orig_voters
    total_new += new_voters
    
    if diff > 500:  # Significant change
        results.append((basename, orig_voters, new_voters, diff, orig_stations, new_stations))

# Sort by biggest change
results.sort(key=lambda x: -x[3])

print(f"TOTAL CONSTITUENCIES: 165")
print(f"CONSTITUENCIES WITH SIGNIFICANT VOTER CHANGE (>500): {len(results)}")
print(f"NATIONAL TOTAL (original JSON): {total_orig:>12,}")
print(f"NATIONAL TOTAL (briefing HTML): {total_new:>12,}")
print(f"NATIONAL DIFFERENCE:            {total_orig - total_new:>12,}")
print()
print(f"{'Constituency':<30} {'Orig':>10} {'New':>10} {'Diff':>10} {'Sta.Orig':>8} {'Sta.New':>8}")
print("-" * 86)
for name, orig, new, diff, os_, ns in results:
    print(f"{name:<30} {orig:>10,} {new:>10,} {diff:>+10,} {os_:>8} {ns:>8}")
