#!/usr/bin/env python3
"""Check what the briefing HTML actually shows for Mahottari_4 voter totals."""
import re, os

briefing_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'briefings', 'Mahottari_4_Briefing.html')
with open(briefing_path, 'r', encoding='utf-8') as f:
    html = f.read()

# Find Total Voters stat card value
pattern = r'data-i18n="total_voters"[^<]*<.*?stat-value[^>]*>([^<]+)<'
match = re.search(pattern, html, re.DOTALL)
print(f"Total Voters in briefing HTML: {match.group(1) if match else 'NOT FOUND'}")

# Find Swing Voters stat card
pattern2 = r'data-i18n="swing_voters"[^<]*<.*?stat-value[^>]*>([^<]+)<'
match2 = re.search(pattern2, html, re.DOTALL)
print(f"Swing Voters in briefing HTML: {match2.group(1) if match2 else 'NOT FOUND'}")

# Find station count
pattern3 = r'data-i18n="lbl_polling_stations"[^<]*<.*?info-value[^>]*>(\d+)<'
match3 = re.search(pattern3, html, re.DOTALL)
print(f"Polling Stations in briefing HTML: {match3.group(1) if match3 else 'NOT FOUND'}")

# Find the "All Polling Stations" header count
pattern4 = r'All Polling Stations.*?\((\d+)\)'
match4 = re.search(pattern4, html)
print(f"All Polling Stations section count: {match4.group(1) if match4 else 'NOT FOUND'}")

# Check the generate log for Mahottari_4
print("\n--- Checking what generate_briefings outputs for Mahottari_4 ---")
import subprocess, sys
env = os.environ.copy()
env['PYTHONIOENCODING'] = 'utf-8'
r = subprocess.run(
    [sys.executable, 'generate_briefings.py', 'Mahottari_4'],
    capture_output=True, text=True, encoding='utf-8', env=env,
    cwd=os.path.dirname(os.path.abspath(__file__))
)
for line in r.stdout.split('\n'):
    if 'Mahottari' in line or 'reassign' in line or 'Station' in line or 'llname' in line or 'unresolved' in line:
        print(f"  {line.rstrip()}")

# Now re-read the freshly generated briefing
with open(briefing_path, 'r', encoding='utf-8') as f:
    html = f.read()
match = re.search(pattern, html, re.DOTALL)
print(f"\nAfter regen - Total Voters: {match.group(1) if match else 'NOT FOUND'}")
