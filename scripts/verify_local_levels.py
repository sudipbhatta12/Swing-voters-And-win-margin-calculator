#!/usr/bin/env python3
"""Verify local level mapping matches Excel for all 165 constituencies."""
import json, re
import openpyxl

EXCEL = r'c:\Users\Man In Black\Downloads\folder\RSP_Constituency_Census_Data 22_Local Level Mapping.xlsx'
MAPPING = r'c:\Users\Man In Black\Downloads\folder\Swing-Voter-Analysis\website\data\constituency_local_level_mapping.json'
NAME_MAP = {'Chitwan':'Chitawan','Dhanusha':'Dhanusa','Kapilvastu':'Kapilbastu',
    'Nawalparasi East':'Nawalpur','Nawalparasi West':'Parasi',
    'Rukum East':'Eastern Rukum','Rukum West':'Western Rukum','Tehrathum':'Terhathum',
    'Mahotari':'Mahottari'}

def eng(t):
    m = re.search(r'\(([^)]+)\)', str(t))
    return m.group(1).strip() if m else str(t).strip()

# Parse Excel
wb = openpyxl.load_workbook(EXCEL)
excel = {}
for row in wb['Sheet1'].iter_rows(min_row=2, values_only=True):
    if not row[1] or not row[2] or not row[3]: continue
    e = eng(row[1])
    jd = NAME_MAP.get(e, e)
    cn = str(int(row[2])) if isinstance(row[2], (int,float)) else str(row[2])
    key = (jd, cn)
    if key not in excel: excel[key] = {}
    muni = row[3].strip()
    wards = sorted([int(w.strip()) for w in str(row[4]).split(',') if w.strip().isdigit()])
    excel[key][muni] = wards

# Load mapping
mapping = json.load(open(MAPPING, encoding='utf-8'))

# Compare
exact = 0
mismatch = 0

# First show Mahottari-4 specifically
print("=== MAHOTTARI-4 CHECK ===")
key = ('Mahottari', '4')
if key in excel:
    print("Excel says:")
    total_w = 0
    for muni, wards in sorted(excel[key].items()):
        print(f"  {muni}: wards {wards} ({len(wards)} wards)")
        total_w += len(wards)
    print(f"  TOTAL: {len(excel[key])} local levels, {total_w} wards")

print()
m4 = mapping.get('Mahottari', {}).get('4', {})
if m4:
    print("Our mapping says:")
    total_w = 0
    for muni, wards in sorted(m4.get('local_level_wards', {}).items()):
        print(f"  {muni}: wards {sorted(wards)} ({len(wards)} wards)")
        total_w += len(wards)
    print(f"  TOTAL: {len(m4.get('local_level_wards', {}))} local levels, {total_w} wards")

# Now check ALL 165
print()
print("=== CHECKING ALL 165 CONSTITUENCIES ===")
for (jd, cn), excel_munis in sorted(excel.items()):
    map_data = mapping.get(jd, {}).get(cn, {})
    map_munis = map_data.get('local_level_wards', {})
    
    # Compare muni names
    excel_names = set(excel_munis.keys())
    map_names = set(map_munis.keys())
    
    # Compare wards
    match = True
    for muni in excel_names | map_names:
        e_wards = sorted(excel_munis.get(muni, []))
        m_wards = sorted(map_munis.get(muni, []))
        if e_wards != m_wards:
            match = False
    
    if excel_names != map_names:
        match = False
    
    if match:
        exact += 1
    else:
        mismatch += 1
        print(f"  MISMATCH {jd}_{cn}:")
        extra_excel = excel_names - map_names
        extra_map = map_names - excel_names
        if extra_excel:
            print(f"    In Excel but not mapping: {extra_excel}")
        if extra_map:
            print(f"    In mapping but not Excel: {extra_map}")
        for muni in sorted(excel_names & map_names):
            e_w = sorted(excel_munis.get(muni, []))
            m_w = sorted(map_munis.get(muni, []))
            if e_w != m_w:
                print(f"    Ward diff in {muni}: Excel={e_w} vs Map={m_w}")

print(f"\nRESULT: {exact}/165 EXACT, {mismatch} mismatches")
