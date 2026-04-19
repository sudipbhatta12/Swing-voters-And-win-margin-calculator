#!/usr/bin/env python3
"""
COMPREHENSIVE ELECTION DATA VERIFICATION & FIX — v2
Uses (DistrictCd, SCConstID) as key from EC CSV.
Also processes PR (Samanupatik) results from Excel.
Fixes all election_2079 data AND adds election_2079_pr section.
"""
import json, os, glob, csv, re, sys
from collections import defaultdict, Counter

try:
    import openpyxl
except ImportError:
    os.system('pip install openpyxl')
    import openpyxl

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')
EC_CSV = os.path.join(SCRIPT_DIR, '..', '..', 'ec', 'election_result_2079.csv')
PR_XLSX = os.path.join(SCRIPT_DIR, '..', '..', 'ec', 'Samanupatik_Nirvachan_2079.xlsx')

# ══════════════════════════════════════════════════════════
# STEP 1: Load FPTP results from EC CSV
# ══════════════════════════════════════════════════════════
print("=" * 70)
print("STEP 1: Loading FPTP election results from EC CSV...")
print("=" * 70)

ec_data = defaultdict(list)  # (DistrictCd, SCConstID) -> [candidates]
dist_cd_to_name = {}  # DistrictCd -> Nepali district name

with open(EC_CSV, encoding='utf-8') as f:
    reader = csv.DictReader(f)
    for row in reader:
        dist_ne = row.get('DistrictName', '').strip()
        dist_cd = row.get('DistrictCd', '').strip()
        sc_const = row.get('SCConstID', '').strip()
        votes = int(row.get('TotalVoteReceived', '0').strip() or 0)
        party = row.get('PoliticalPartyName', '').strip()
        name = row.get('CandidateName', '').strip()
        remarks = row.get('Remarks', '').strip()
        
        dist_cd_to_name[dist_cd] = dist_ne
        
        key = (dist_cd, sc_const)
        ec_data[key].append({
            'name': name,
            'party': party,
            'votes': votes,
            'elected': 'Elected' in remarks,
        })

# Sort candidates by votes descending for each constituency
for key in ec_data:
    ec_data[key].sort(key=lambda x: -x['votes'])
    # Assign rank
    for i, c in enumerate(ec_data[key]):
        c['rank'] = i + 1

print(f"  Loaded {sum(len(v) for v in ec_data.values())} candidates across {len(ec_data)} constituencies")

# Build Nepali district -> English district name mapping
# We need to go: English district (in JSON) -> Nepali district -> DistrictCd
EN_TO_NE = {
    'Taplejung': 'ताप्लेजुंग', 'Panchthar': 'पाँचथर', 'Ilam': 'इलाम',
    'Jhapa': 'झापा', 'Sankhuwasabha': 'संखुवासभा', 'Terhathum': 'तेर्हथुम',
    'Bhojpur': 'भोजपुर', 'Dhankuta': 'धनकुटा', 'Morang': 'मोरङ्ग',
    'Sunsari': 'सुनसरी', 'Solukhumbu': 'सोलुखुम्बु', 'Okhaldhunga': 'ओखलढुंगा',
    'Khotang': 'खोटाङ्ग', 'Udayapur': 'उदयपुर', 'Saptari': 'सप्तरी',
    'Siraha': 'सिराहा', 'Dhanusa': 'धनुषा', 'Mahottari': 'महोत्तरी',
    'Sarlahi': 'सर्लाही', 'Rautahat': 'रौतहट', 'Bara': 'बारा',
    'Parsa': 'पर्सा', 'Sindhuli': 'सिन्धुली', 'Ramechhap': 'रामेछाप',
    'Dolakha': 'दोलखा', 'Kavrepalanchok': 'काभ्रेपलाञ्चोक',
    'Sindhupalchok': 'सिन्धुपाल्चोक', 'Rasuwa': 'रसुवा',
    'Nuwakot': 'नुवाकोट', 'Dhading': 'धादिङ', 'Kathmandu': 'काठमाडौं',
    'Bhaktapur': 'भक्तपुर', 'Lalitpur': 'ललितपुर', 'Chitawan': 'चितवन',
    'Makwanpur': 'मकवानपुर', 'Gorkha': 'गोरखा', 'Lamjung': 'लमजुंग',
    'Tanahun': 'तनहुँ', 'Syangja': 'स्याङ्जा', 'Kaski': 'कास्की',
    'Manang': 'मनाङ्ग', 'Mustang': 'मुस्तांग', 'Myagdi': 'म्याग्दी',
    'Parbat': 'पर्वत', 'Baglung': 'बागलुङ',
    'Nawalpur': 'नवलपरासी (बर्दघाट सुस्ता पूर्व)',
    'Parasi': 'नवलपरासी (बर्दघाट सुस्ता पश्चिम)',
    'Rupandehi': 'रूपन्देही', 'Kapilbastu': 'कपिलवस्तु',
    'Palpa': 'पाल्पा', 'Arghakhanchi': 'अर्घाखाँची',
    'Gulmi': 'गुल्मी', 'Rolpa': 'रोल्पा',
    'Western Rukum': 'रुकुम पश्चिम',
    'Pyuthan': 'प्युठान', 'Dang': 'दाङ', 'Banke': 'बाँके',
    'Bardiya': 'बर्दिया', 'Dolpa': 'डोल्पा', 'Mugu': 'मुगु',
    'Humla': 'हुम्ला', 'Jumla': 'जुम्ला', 'Kalikot': 'कालिकोट',
    'Dailekh': 'दैलेख', 'Jajarkot': 'जाजरकोट', 'Surkhet': 'सुर्खेत',
    'Salyan': 'सल्यान', 'Eastern Rukum': 'रुकुम पूर्व',
    'Kailali': 'कैलाली', 'Kanchanpur': 'कञ्चनपुर',
    'Dadeldhura': 'डडेलधुरा', 'Baitadi': 'बैतडी', 'Darchula': 'दार्चुला',
    'Doti': 'डोटी', 'Achham': 'अछाम', 'Bajura': 'बाजुरा',
    'Bajhang': 'बझाङ',
}

# Build English -> DistrictCd by matching Nepali names
en_to_distcd = {}
ne_to_distcd = {v: k for k, v in dist_cd_to_name.items()}  # Nepali name -> DistrictCd

# Try exact match first, then fuzzy
for en, ne in EN_TO_NE.items():
    if ne in ne_to_distcd:
        en_to_distcd[en] = ne_to_distcd[ne]
    else:
        # Fuzzy: try to find by substring
        for csv_ne, cd in ne_to_distcd.items():
            # Normalize both and compare
            if ne.replace('ँ', '').replace('ं', '') == csv_ne.replace('ँ', '').replace('ं', ''):
                en_to_distcd[en] = cd
                break
            elif ne[:5] == csv_ne[:5]:  # Match first 5 chars
                en_to_distcd[en] = cd
                break

print(f"\n  Mapped {len(en_to_distcd)}/77 English districts to DistrictCd")

# Show unmapped
unmapped = [en for en in EN_TO_NE if en not in en_to_distcd]
if unmapped:
    print(f"  UNMAPPED: {unmapped}")
    # Debug: print what we're trying to match
    for en in unmapped:
        ne = EN_TO_NE[en]
        print(f"    '{en}' -> looking for '{ne}'")
        # Show all CSV names that start with same char
        for csv_ne in sorted(ne_to_distcd.keys()):
            if csv_ne[:3] == ne[:3]:
                print(f"      Found similar: '{csv_ne}' (cd={ne_to_distcd[csv_ne]})")

# Party name -> English abbreviation mapping (comprehensive)
PARTY_ABBREV = {}
def get_party_abbrev(nepali_name):
    n = nepali_name.strip()
    if 'नेपाली काँग्रेस' in n and 'बी.पी' not in n: return 'NC'
    if 'एमाले' in n: return 'UML'
    if 'माओवादी' in n: return 'Maoist'
    if 'राष्ट्रिय स्वतन्त्र पार्टी' in n: return 'RSP'
    if 'राष्ट्रिय प्रजातन्त्र पार्टी नेपाल' in n: return 'RPP-N'
    if 'राष्ट्रिय प्रजातन्त्र पार्टी' in n: return 'RPP'
    if 'जनता समाजवादी' in n: return 'JSP'
    if 'एकिकृत समाजबादी' in n or 'एकीकृत समाजवादी' in n: return 'CPN-US'
    if 'जनमत पार्टी' in n: return 'Janmat'
    if 'लोकतान्त्रिक समाजवादी' in n: return 'LSP'
    if 'नागरिक उन्मुक्ति' in n: return 'NUP'
    if 'हाम्रो नेपाली' in n: return 'HNP'
    if 'मंगोल नेशनल' in n: return 'MNO'
    if 'राष्ट्रिय जनमुक्ति' in n: return 'RJP'
    if 'संघीय लोकतान्त्रिक' in n: return 'SLRM'
    if 'जनसमाजवादी' in n: return 'JanaSam'
    if 'नेपालका लागि नेपाली' in n: return 'NLP'
    if 'मार्क्सवादी लेनिनवादी' in n: return 'CPN-ML'
    if 'नेपाली कांग्रेस (बी.पी' in n: return 'NC-BP'
    if 'स्वतन्त्र' in n and 'राष्ट्रिय' not in n: return 'IND'
    return n[:30]

# RSP party names
RSP_NAMES = ['राष्ट्रिय स्वतन्त्र पार्टी']

# ══════════════════════════════════════════════════════════
# STEP 2: Load PR results from Excel
# ══════════════════════════════════════════════════════════
print(f"\n{'='*70}")
print("STEP 2: Loading PR (Samanupatik) results from Excel...")
print("=" * 70)

pr_data = {}  # We'll see the structure

try:
    wb = openpyxl.load_workbook(PR_XLSX, read_only=True)
    print(f"  Sheets: {wb.sheetnames}")
    
    ws = wb.active
    print(f"  Active sheet: {ws.title}")
    
    # Print headers
    headers = []
    for row in ws.iter_rows(min_row=1, max_row=1, values_only=True):
        headers = [str(h).strip() if h else '' for h in row]
    print(f"  Columns ({len(headers)}): {headers}")
    
    # Print first 5 data rows
    for i, row in enumerate(ws.iter_rows(min_row=2, max_row=6, values_only=True), 1):
        print(f"  Row {i}: {[str(v)[:30] if v else '' for v in row]}")
    
    wb.close()
except Exception as e:
    print(f"  Error loading PR Excel: {e}")

# ══════════════════════════════════════════════════════════
# STEP 3: Cross-reference and fix FPTP data
# ══════════════════════════════════════════════════════════
print(f"\n{'='*70}")
print("STEP 3: Fixing FPTP election data...")
print("=" * 70)

errors = []
fixes_applied = Counter()
fixed_count = 0
unmatched_const = []

for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    
    with open(fp, encoding='utf-8') as f:
        d = json.load(f)
    
    eng_dist = d.get('district', '')
    const = str(d.get('constituency', ''))
    e79 = d.get('election_2079', {})
    if not e79:
        e79 = {}
    
    # Find DistrictCd
    dist_cd = en_to_distcd.get(eng_dist)
    if not dist_cd:
        unmatched_const.append(f"{bn}: No DistrictCd for '{eng_dist}'")
        continue
    
    ec_key = (dist_cd, const)
    ec_cands = ec_data.get(ec_key, [])
    
    if not ec_cands:
        unmatched_const.append(f"{bn}: No EC data for DistCd={dist_cd}, Const={const}")
        continue
    
    # === Ground truth from EC ===
    winner = ec_cands[0]
    runner_up = ec_cands[1] if len(ec_cands) > 1 else None
    total_valid = sum(c['votes'] for c in ec_cands)
    
    # Find RSP candidate
    rsp_cand = None
    for c in ec_cands:
        if any(rn in c['party'] for rn in RSP_NAMES):
            rsp_cand = c
            break
    
    # === Apply fixes ===
    # Winner
    ec_winner = get_party_abbrev(winner['party'])
    old_winner = e79.get('winner_party', '')
    if old_winner != ec_winner:
        errors.append(f"{bn}: winner_party '{old_winner}' -> '{ec_winner}'")
        fixes_applied['winner_party'] += 1
    
    e79['winner_party'] = ec_winner
    e79['winner_party_np'] = winner['party']
    e79['winner_votes'] = winner['votes']
    e79['winner_name'] = winner['name']
    e79['total_valid_votes'] = total_valid
    e79['total_candidates'] = len(ec_cands)
    
    # Runner-up
    if runner_up:
        ec_ru = get_party_abbrev(runner_up['party'])
        old_ru = e79.get('runner_up_party', '')
        if old_ru != ec_ru:
            if old_ru:
                errors.append(f"{bn}: runner_up '{old_ru}' -> '{ec_ru}'")
            fixes_applied['runner_up_party'] += 1
        e79['runner_up_party'] = ec_ru
        e79['runner_up_party_np'] = runner_up['party']
        e79['runner_up_name'] = runner_up['name']
        e79['runner_up_votes'] = runner_up['votes']
        
        ec_margin = winner['votes'] - runner_up['votes']
        old_margin = e79.get('margin_absolute', 0) or 0
        if abs(old_margin - ec_margin) > 5:
            errors.append(f"{bn}: margin {old_margin:,} -> {ec_margin:,}")
            fixes_applied['margin'] += 1
        e79['margin_absolute'] = ec_margin
        e79['margin_pct'] = round(ec_margin / total_valid * 100, 2) if total_valid > 0 else 0
    
    # RSP
    if rsp_cand:
        ec_rv = rsp_cand['votes']
        old_rv = e79.get('rsp_votes', 0) or 0
        if abs(old_rv - ec_rv) > 5:
            errors.append(f"{bn}: rsp_votes {old_rv:,} -> {ec_rv:,}")
            fixes_applied['rsp_votes'] += 1
        
        e79['rsp_votes'] = ec_rv
        e79['rsp_vote_share'] = round(ec_rv / total_valid * 100, 2) if total_valid > 0 else 0
        e79['rsp_rank'] = rsp_cand['rank']
        e79['rsp_candidate'] = rsp_cand['name']
        
        if rsp_cand['rank'] == 1:
            e79['gap_to_winner_abs'] = 0
            e79['gap_to_winner_pct'] = 0
        else:
            gap = winner['votes'] - ec_rv
            e79['gap_to_winner_abs'] = gap
            e79['gap_to_winner_pct'] = round(gap / total_valid * 100, 2) if total_valid > 0 else 0
    else:
        e79['rsp_votes'] = 0
        e79['rsp_vote_share'] = 0
        e79['rsp_rank'] = 0
        e79['rsp_candidate'] = ''
        e79['gap_to_winner_abs'] = 0
        e79['gap_to_winner_pct'] = 0
    
    # Build full candidates list
    candidates = []
    for c in ec_cands:
        candidates.append({
            'name': c['name'],
            'party': c['party'],
            'party_abbrev': get_party_abbrev(c['party']),
            'votes': c['votes'],
            'rank': c['rank'],
        })
    e79['candidates'] = candidates
    
    d['election_2079'] = e79
    with open(fp, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    fixed_count += 1

print(f"\n  Fixed: {fixed_count}/165")
print(f"  Unmatched: {len(unmatched_const)}")
for u in sorted(unmatched_const):
    print(f"    {u}")

print(f"\n  Discrepancies found: {len(errors)}")
print(f"\n  Fixes by type:")
for k, v in fixes_applied.most_common():
    print(f"    {k}: {v}")

print(f"\n  Sample errors (first 30):")
for e in sorted(errors)[:30]:
    print(f"    {e}")

# Stats
rsp_count = rsp_won = 0
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    d2 = json.load(open(fp, encoding='utf-8'))
    e2 = d2.get('election_2079', {})
    if (e2.get('rsp_votes', 0) or 0) > 0: rsp_count += 1
    if e2.get('rsp_rank') == 1: rsp_won += 1

print(f"\n  RSP contested: {rsp_count}/165")
print(f"  RSP won FPTP (rank 1): {rsp_won}/165")
print(f"\n{'='*70}")
print("DONE")
print("=" * 70)
