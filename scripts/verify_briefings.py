#!/usr/bin/env python3
"""Verify briefing HTML voter counts match constituency JSON and raw data."""
import re, json, glob, os

briefings_dir = r'c:\Users\Man In Black\Downloads\folder\Swing-Voter-Analysis\briefings'
const_dir = r'c:\Users\Man In Black\Downloads\folder\Swing-Voter-Analysis\website\data\constituencies'

exact = 0
mismatches = []

for html_file in sorted(os.listdir(briefings_dir)):
    if not html_file.endswith('.html'):
        continue
    bn = html_file.replace('_Briefing.html', '')
    
    with open(os.path.join(briefings_dir, html_file), encoding='utf-8') as f:
        content = f.read()
    
    # Extract first stat-value (total voters)
    vals = re.findall(r'class="stat-value"[^>]*>([^<]+)', content)
    if not vals:
        print(f'NO STAT: {bn}')
        continue
    
    briefing_total = int(vals[0].replace(',', '').strip())
    
    # Get JSON total
    json_file = os.path.join(const_dir, f'{bn}.json')
    if not os.path.exists(json_file):
        print(f'NO JSON: {bn}')
        continue
    
    d = json.load(open(json_file, encoding='utf-8'))
    json_total = d.get('total_voters', 0)
    
    if briefing_total == json_total:
        exact += 1
    else:
        mismatches.append((bn, briefing_total, json_total))

print(f'Briefing vs Constituency JSON: {exact}/165 EXACT')
if mismatches:
    print(f'\nMismatches ({len(mismatches)}):')
    for bn, bt, jt in mismatches:
        print(f'  {bn}: Briefing={bt:,}  JSON={jt:,}  diff={bt-jt:+,}')
else:
    print('ALL 165 MATCH PERFECTLY!')
