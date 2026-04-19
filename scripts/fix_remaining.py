#!/usr/bin/env python3
"""
PHASE 2: Fix remaining 10 unmatched constituencies + add PR data.
Rupandehi (5 const), Pyuthan (1), Kanchanpur (3), Bajhang (1).
Then process PR (Samanupatik) Excel to add PR election data to ALL constituencies.
"""
import json, os, glob, csv, re
from collections import defaultdict, Counter

try:
    import openpyxl
except:
    os.system('pip install openpyxl')
    import openpyxl

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')
EC_CSV = os.path.join(SCRIPT_DIR, '..', '..', 'ec', 'election_result_2079.csv')
PR_XLSX = os.path.join(SCRIPT_DIR, '..', '..', 'ec', 'Samanupatik_Nirvachan_2079.xlsx')

# ═══ PART A: FIX REMAINING 10 ═══
print("=" * 70)
print("PART A: Fixing remaining unmapped constituencies")
print("=" * 70)

# Load EC CSV indexed by DistrictCd, SCConstID
ec_data = defaultdict(list)
dist_cd_to_name = {}
with open(EC_CSV, encoding='utf-8') as f:
    reader = csv.DictReader(f)
    for row in reader:
        dist_cd = row.get('DistrictCd', '').strip()
        dist_ne = row.get('DistrictName', '').strip()
        sc_const = row.get('SCConstID', '').strip()
        votes = int(row.get('TotalVoteReceived', '0').strip() or 0)
        party = row.get('PoliticalPartyName', '').strip()
        name = row.get('CandidateName', '').strip()
        remarks = row.get('Remarks', '').strip()
        
        dist_cd_to_name[dist_cd] = dist_ne
        key = (dist_cd, sc_const)
        ec_data[key].append({
            'name': name, 'party': party, 'votes': votes,
            'elected': 'Elected' in remarks,
        })

for key in ec_data:
    ec_data[key].sort(key=lambda x: -x['votes'])
    for i, c in enumerate(ec_data[key]):
        c['rank'] = i + 1

# Find the correct DistrictCds for the 4 missing districts
# Print all Nepali district names and their codes
ne_to_cd = {v: k for k, v in dist_cd_to_name.items()}
print("\nAll Nepali district names in EC CSV:")
for ne_name in sorted(ne_to_cd.keys()):
    cd = ne_to_cd[ne_name]
    # Count constituencies
    consts = [k[1] for k in ec_data.keys() if k[0] == cd]
    print(f"  [{cd}] {ne_name} ({len(consts)} const)")

# Manual mapping for the 4 remaining districts
# I need to find: Rupandehi, Pyuthan, Kanchanpur, Bajhang
# Pyuthan = प्यूठान (cd probably 54 based on the fuzzy match)
# Bajhang = बझाङ्ग  (could be बझाङ vs बझाङ्ग — the extra ्ग)
# For now, let me search by printing what district codes have 5 constituencies (Rupandehi)
# and 3 constituencies (Kanchanpur)

print("\n\nDistricts with 5 constituencies (likely Rupandehi):")
for cd, ne in dist_cd_to_name.items():
    consts = [k[1] for k in ec_data.keys() if k[0] == cd]
    if len(consts) == 5:
        print(f"  [{cd}] {ne}")

print("\nDistricts with 3 constituencies (potential Kanchanpur):")
for cd, ne in dist_cd_to_name.items():
    consts = [k[1] for k in ec_data.keys() if k[0] == cd]
    if len(consts) == 3:
        print(f"  [{cd}] {ne}")

print("\nDistricts with 1 constituency (potential Pyuthan, Bajhang):")
for cd, ne in dist_cd_to_name.items():
    consts = [k[1] for k in ec_data.keys() if k[0] == cd]
    if len(consts) == 1:
        print(f"  [{cd}] {ne}")
