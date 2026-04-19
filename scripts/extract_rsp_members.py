#!/usr/bin/env python3
"""
Extract RSP member data from the Extracted members data folder
and populate missing rsp_members in constituency JSONs.
"""
import json, os, glob, re
import openpyxl
from collections import defaultdict

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')
MEMBERS_DIR = r'c:\Users\Man In Black\Downloads\folder\Extracted members data'

# District name mapping: folder/filename -> JSON district name
DIST_NAME_MAP = {
    # Bagmati
    'Chitwan': 'Chitawan', 'chitwan': 'Chitawan',
    'Kavrepalanchowk': 'Kavrepalanchok',
    'Ramechap': 'Ramechhap',
    'Sindupalchowk': 'Sindhupalchok', 'Sindhupalchowk': 'Sindhupalchok',
    'Sindhupal chowk': 'Sindhupalchok',  # space in filename
    # Koshi
    'Illam': 'Ilam',
    'SankhuwaSabha': 'Sankhuwasabha', 'sankhuwasabha': 'Sankhuwasabha',
    'Tehrathum': 'Terhathum', 'therathum': 'Terhathum',
    'Udayepur': 'Udayapur', 'udayepur': 'Udayapur',
    'okhaldhunga': 'Okhaldhunga', 'panchthar': 'Panchthar',
    # Madhesh
    'Dhanusa': 'Dhanusa', 'Dhanusha': 'Dhanusa',
    'Mahotari': 'Mahottari',
    'Paras': 'Parsa',
    # Gandaki
    'Tanahu': 'Tanahun',
    'Nawalpur': 'Nawalpur',
    # Lumbini
    'Kapilwastu': 'Kapilbastu', 'Kapilvastu': 'Kapilbastu',
    'Arghakachi': 'Arghakhanchi', 'Arghakhachi': 'Arghakhanchi',
    'Bake': 'Banke',
    'Rukum east': 'Eastern Rukum', 'Rukum East': 'Eastern Rukum', 'RukumEast': 'Eastern Rukum',
    'Rukum west': 'Western Rukum', 'Rukum West': 'Western Rukum', 'RukumWest': 'Western Rukum',
    'Rukum (west)': 'Western Rukum',
    'Nawalparasi East': 'Nawalpur', 'Nawalparasi West': 'Parasi',
    # Sudurpashchim
    'Sudupaschim': 'Sudurpashchim',
    'Acham': 'Achham',
}

def normalize_dist(name):
    """Map folder district name to JSON district name."""
    return DIST_NAME_MAP.get(name, name)

def extract_const_num(filename):
    """Extract constituency number from filename like 'Kathmandu 1.xlsx'."""
    m = re.search(r'(\d+)\.xlsx$', filename, re.IGNORECASE)
    return m.group(1) if m else None

def extract_dist_name(filename):
    """Extract district name from filename like 'Kathmandu 1.xlsx'."""
    m = re.match(r'(.+?)\s*\d+\.xlsx$', filename, re.IGNORECASE)
    return m.group(1).strip() if m else None

print("=== Scanning RSP Member Excel Files ===\n")

member_data = {}  # { (json_dist, const_num): { total, members_list } }

for province in os.listdir(MEMBERS_DIR):
    prov_path = os.path.join(MEMBERS_DIR, province)
    if not os.path.isdir(prov_path):
        continue
    
    for district in os.listdir(prov_path):
        dist_path = os.path.join(prov_path, district)
        if not os.path.isdir(dist_path):
            continue
        
        json_dist = normalize_dist(district)
        
        for xlsx_file in os.listdir(dist_path):
            if not xlsx_file.endswith('.xlsx') or xlsx_file.startswith('~'):
                continue
            
            const_num = extract_const_num(xlsx_file)
            file_dist = extract_dist_name(xlsx_file)
            
            # Files without a number (e.g. Lamjung.xlsx) = constituency 1
            if not const_num:
                # Check if it's just "District.xlsx" 
                base = os.path.splitext(xlsx_file)[0].strip()
                if base:
                    file_dist = base
                    const_num = '1'
                else:
                    continue
            
            # Use the district name from the filename if available (more accurate)
            if file_dist:
                json_dist_final = normalize_dist(file_dist)
            else:
                json_dist_final = json_dist
            
            xlsx_path = os.path.join(dist_path, xlsx_file)
            
            try:
                wb = openpyxl.load_workbook(xlsx_path, read_only=True)
                ws = wb[wb.sheetnames[0]]
                
                # Count members - find data rows (skip header rows)
                # Data rows have an integer in column 1 (SN)
                total = 0
                members = []
                
                for row in ws.iter_rows(min_row=1, values_only=True):
                    if not row or not row[0]:
                        continue
                    # Check if first column is a number (SN)
                    try:
                        sn = int(row[0])
                    except (ValueError, TypeError):
                        continue
                    
                    total += 1
                    # Extract member info: SN, ID, Name, Phone, Email, Location, Ward, Date
                    name = str(row[2]).strip() if len(row) > 2 and row[2] else 'N/A'
                    phone = str(row[3]).strip() if len(row) > 3 and row[3] else ''
                    email = str(row[4]).strip() if len(row) > 4 and row[4] else ''
                    ward = str(row[5]).strip() if len(row) > 5 and row[5] else ''
                    
                    members.append({
                        'name': name,
                        'phone': phone,
                        'ward': ward
                    })
                
                wb.close()
                
                key = (json_dist_final, const_num)
                member_data[key] = {
                    'total': total,
                    'members': members
                }
                
            except Exception as e:
                print(f"  ERROR: {xlsx_path}: {e}")

print(f"Extracted member data for {len(member_data)} constituencies\n")

# Now update constituency JSONs
print("=== Updating Constituency Files ===\n")
updated = 0
already_had = 0
added = 0

for filepath in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(filepath))[0]
    if bn == 'index':
        continue
    
    with open(filepath, encoding='utf-8') as f:
        existing = json.load(f)
    
    if not isinstance(existing, dict):
        continue
    
    dist = existing.get('district', '')
    const = str(existing.get('constituency', ''))
    key = (dist, const)
    
    md = member_data.get(key)
    if not md:
        continue
    
    had_before = 'rsp_members' in existing
    
    # Build rsp_members structure
    existing['rsp_members'] = {
        'total': md['total'],
        'members': md['members']
    }
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)
    
    if had_before:
        already_had += 1
        status = "updated"
    else:
        added += 1
        status = "ADDED"
    
    print(f"  {bn}: {md['total']} members ({status})")
    updated += 1

print(f"\n=== RESULTS ===")
print(f"Total updated: {updated}")
print(f"Newly added: {added}")
print(f"Already had (updated): {already_had}")

# Check how many still missing
missing = 0
for fp in glob.glob(os.path.join(CONST_DIR, '*.json')):
    bn2 = os.path.splitext(os.path.basename(fp))[0]
    if bn2 == 'index': continue
    d2 = json.load(open(fp, encoding='utf-8'))
    if isinstance(d2, dict) and 'rsp_members' not in d2:
        missing += 1
        print(f"  STILL MISSING: {bn2}")

print(f"\nStill missing rsp_members: {missing}")
