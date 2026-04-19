#!/usr/bin/env python3
"""
FINAL: Fix last 10 constituencies + Add PR data to ALL 165.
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

# ═══ COMMON: Party abbreviation mapping ═══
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
    if 'राष्ट्रिय जनमोर्चा' in n: return 'RJM'
    if 'संघीय लोकतान्त्रिक' in n: return 'SLRM'
    if 'जनसमाजवादी' in n: return 'JanaSam'
    if 'नेपालका लागि नेपाली' in n: return 'NLP'
    if 'मार्क्सवादी लेनिनवादी' in n: return 'CPN-ML'
    if 'नेपाली कांग्रेस (बी.पी' in n: return 'NC-BP'
    if 'मजदुर किसान' in n: return 'NMKP'
    if 'तराई-मधेश' in n or 'तराइ-मधेश' in n: return 'TMLP'
    if 'सचेत नेपाली' in n: return 'SNP'
    if 'नेश्नलिष्ट पिपल्स' in n: return 'NPP'
    if 'विवेकशील' in n: return 'Bibeksheel'
    if 'मार्क्सवादी' in n and 'पुष्पलाल' in n: return 'CPN-ML-P'
    if 'स्वतन्त्र' in n and 'राष्ट्रिय' not in n: return 'IND'
    return n[:30]

RSP_NAMES = ['राष्ट्रिय स्वतन्त्र पार्टी']

# ═══ PART 1: Load FPTP data ═══
print("=" * 70)
print("LOADING FPTP DATA...")
print("=" * 70)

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
        ec_data[(dist_cd, sc_const)].append({
            'name': name, 'party': party, 'votes': votes,
            'elected': 'Elected' in remarks,
        })
for key in ec_data:
    ec_data[key].sort(key=lambda x: -x['votes'])
    for i, c in enumerate(ec_data[key]):
        c['rank'] = i + 1

# Complete English -> DistrictCd mapping (HARDCODED for reliability)
EN_TO_CD = {
    'Taplejung': '1', 'Panchthar': '2', 'Ilam': '3', 'Jhapa': '4',
    'Sankhuwasabha': '5', 'Terhathum': '6', 'Bhojpur': '7', 'Dhankuta': '8',
    'Morang': '9', 'Sunsari': '10', 'Solukhumbu': '11', 'Khotang': '12',
    'Okhaldhunga': '13', 'Udayapur': '14', 'Saptari': '15', 'Siraha': '16',
    'Dolakha': '17', 'Ramechhap': '18', 'Sindhuli': '19', 'Dhanusa': '20',
    'Mahottari': '21', 'Sarlahi': '22', 'Rasuwa': '23', 'Dhading': '24',
    'Nuwakot': '25', 'Kathmandu': '26', 'Bhaktapur': '27', 'Lalitpur': '28',
    'Kavrepalanchok': '29', 'Sindhupalchok': '30', 'Makwanpur': '31',
    'Rautahat': '32', 'Bara': '33', 'Parsa': '34', 'Chitawan': '35',
    'Gorkha': '36', 'Manang': '37', 'Lamjung': '38', 'Kaski': '39',
    'Tanahun': '40', 'Syangja': '41', 'Gulmi': '42', 'Palpa': '43',
    'Arghakhanchi': '44', 'Nawalpur': '45', 'Rupandehi': '46',
    'Kapilbastu': '47', 'Mustang': '48', 'Myagdi': '49', 'Baglung': '50',
    'Parbat': '51', 'Eastern Rukum': '52', 'Rolpa': '53', 'Pyuthan': '54',
    'Salyan': '55', 'Dang': '56', 'Dolpa': '57', 'Mugu': '58', 'Jumla': '59',
    'Kalikot': '60', 'Humla': '61', 'Jajarkot': '62', 'Dailekh': '63',
    'Surkhet': '64', 'Banke': '65', 'Bardiya': '66', 'Bajura': '67',
    'Achham': '68', 'Bajhang': '69', 'Doti': '70', 'Kailali': '71',
    'Darchula': '72', 'Baitadi': '73', 'Dadeldhura': '74', 'Kanchanpur': '75',
    'Western Rukum': '78', 'Parasi': '77',
}

# ═══ PART 2: Load PR data ═══
print("\nLOADING PR DATA...")

wb = openpyxl.load_workbook(PR_XLSX, read_only=True)
ws = wb.active

# Build NE district name -> DistrictCd
ne_to_cd = {v: k for k, v in dist_cd_to_name.items()}

pr_data = defaultdict(list)  # (DistrictCd, SCConstID) -> [{'party': ..., 'votes': ...}]

for row in ws.iter_rows(min_row=2, values_only=True):
    if not row or not row[0]: continue
    sn, dist_ne, const, party, votes = row
    if not dist_ne or not const or not party: continue
    
    dist_ne = str(dist_ne).strip()
    const = str(int(const)) if isinstance(const, (int, float)) else str(const).strip()
    party = str(party).strip()
    votes = int(votes) if votes else 0
    
    # Find DistrictCd for this Nepali district name
    cd = ne_to_cd.get(dist_ne)
    if not cd:
        # Fuzzy match
        for csv_ne, csv_cd in ne_to_cd.items():
            if dist_ne[:4] == csv_ne[:4]:
                cd = csv_cd
                break
    if cd:
        pr_data[(cd, const)].append({'party': party, 'party_abbrev': get_party_abbrev(party), 'votes': votes})

wb.close()

# Sort PR data by votes desc
for key in pr_data:
    pr_data[key].sort(key=lambda x: -x['votes'])

print(f"  Loaded PR data for {len(pr_data)} constituencies")

# ═══ PART 3: Apply ALL fixes ═══
print(f"\n{'='*70}")
print("APPLYING FIXES TO ALL 165 CONSTITUENCIES...")
print("=" * 70)

fptp_fixed = 0
pr_added = 0
errors = []

for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    
    with open(fp, encoding='utf-8') as f:
        d = json.load(f)
    
    eng_dist = d.get('district', '')
    const = str(d.get('constituency', ''))
    e79 = d.get('election_2079', {})
    if not e79: e79 = {}
    
    dist_cd = EN_TO_CD.get(eng_dist)
    if not dist_cd:
        errors.append(f"{bn}: No DistrictCd for '{eng_dist}'")
        continue
    
    # ── FPTP fix (only for the 10 previously unmatched) ──
    if not e79.get('candidates'):
        ec_key = (dist_cd, const)
        ec_cands = ec_data.get(ec_key, [])
        
        if ec_cands:
            winner = ec_cands[0]
            runner_up = ec_cands[1] if len(ec_cands) > 1 else None
            total_valid = sum(c['votes'] for c in ec_cands)
            
            rsp_cand = None
            for c in ec_cands:
                if any(rn in c['party'] for rn in RSP_NAMES):
                    rsp_cand = c; break
            
            e79['winner_party'] = get_party_abbrev(winner['party'])
            e79['winner_party_np'] = winner['party']
            e79['winner_votes'] = winner['votes']
            e79['winner_name'] = winner['name']
            e79['total_valid_votes'] = total_valid
            e79['total_candidates'] = len(ec_cands)
            
            if runner_up:
                e79['runner_up_party'] = get_party_abbrev(runner_up['party'])
                e79['runner_up_party_np'] = runner_up['party']
                e79['runner_up_name'] = runner_up['name']
                e79['runner_up_votes'] = runner_up['votes']
                ec_margin = winner['votes'] - runner_up['votes']
                e79['margin_absolute'] = ec_margin
                e79['margin_pct'] = round(ec_margin / total_valid * 100, 2) if total_valid > 0 else 0
            
            if rsp_cand:
                e79['rsp_votes'] = rsp_cand['votes']
                e79['rsp_vote_share'] = round(rsp_cand['votes'] / total_valid * 100, 2) if total_valid > 0 else 0
                e79['rsp_rank'] = rsp_cand['rank']
                e79['rsp_candidate'] = rsp_cand['name']
                if rsp_cand['rank'] == 1:
                    e79['gap_to_winner_abs'] = 0; e79['gap_to_winner_pct'] = 0
                else:
                    gap = winner['votes'] - rsp_cand['votes']
                    e79['gap_to_winner_abs'] = gap
                    e79['gap_to_winner_pct'] = round(gap / total_valid * 100, 2) if total_valid > 0 else 0
            else:
                e79['rsp_votes'] = 0; e79['rsp_vote_share'] = 0; e79['rsp_rank'] = 0
                e79['rsp_candidate'] = ''; e79['gap_to_winner_abs'] = 0; e79['gap_to_winner_pct'] = 0
            
            candidates = []
            for c in ec_cands:
                candidates.append({
                    'name': c['name'], 'party': c['party'],
                    'party_abbrev': get_party_abbrev(c['party']),
                    'votes': c['votes'], 'rank': c['rank'],
                })
            e79['candidates'] = candidates
            fptp_fixed += 1
            print(f"  ✅ FPTP fixed: {bn}")
    
    # ── PR data ──
    pr_key = (dist_cd, const)
    pr_cands = pr_data.get(pr_key, [])
    
    if pr_cands:
        pr_total = sum(c['votes'] for c in pr_cands)
        
        # Find RSP in PR
        pr_rsp = None
        for c in pr_cands:
            if any(rn in c['party'] for rn in RSP_NAMES):
                pr_rsp = c; break
        
        # Find PR winner (rank 1)
        pr_winner = pr_cands[0] if pr_cands else None
        
        pr_section = {
            'total_valid_votes': pr_total,
            'total_parties': len(pr_cands),
            'winner_party': pr_winner['party_abbrev'] if pr_winner else '',
            'winner_party_np': pr_winner['party'] if pr_winner else '',
            'winner_votes': pr_winner['votes'] if pr_winner else 0,
        }
        
        if pr_rsp:
            rank = next((i+1 for i, c in enumerate(pr_cands) if c is pr_rsp), 0)
            pr_section['rsp_votes'] = pr_rsp['votes']
            pr_section['rsp_vote_share'] = round(pr_rsp['votes'] / pr_total * 100, 2) if pr_total > 0 else 0
            pr_section['rsp_rank'] = rank
            
            if rank == 1:
                pr_section['rsp_gap_to_winner'] = 0
            else:
                pr_section['rsp_gap_to_winner'] = pr_winner['votes'] - pr_rsp['votes']
        else:
            pr_section['rsp_votes'] = 0
            pr_section['rsp_vote_share'] = 0
            pr_section['rsp_rank'] = 0
            pr_section['rsp_gap_to_winner'] = 0
        
        # Top 5 parties in PR
        pr_section['top_parties'] = []
        for i, c in enumerate(pr_cands[:10]):
            pr_section['top_parties'].append({
                'rank': i + 1,
                'party': c['party'],
                'party_abbrev': c['party_abbrev'],
                'votes': c['votes'],
                'vote_share': round(c['votes'] / pr_total * 100, 2) if pr_total > 0 else 0,
            })
        
        d['election_2079_pr'] = pr_section
        pr_added += 1
    
    d['election_2079'] = e79
    with open(fp, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=2)

# ═══ RESULTS ═══
print(f"\n{'='*70}")
print("RESULTS")
print("=" * 70)
print(f"  FPTP newly fixed: {fptp_fixed}")
print(f"  PR data added: {pr_added}/165")
print(f"  Errors: {len(errors)}")
for e in errors:
    print(f"    ❌ {e}")

# Final stats
rsp_fptp = rsp_pr = rsp_won_fptp = rsp_won_pr = 0
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    d2 = json.load(open(fp, encoding='utf-8'))
    e2 = d2.get('election_2079', {})
    pr2 = d2.get('election_2079_pr', {})
    if (e2.get('rsp_votes', 0) or 0) > 0: rsp_fptp += 1
    if e2.get('rsp_rank') == 1: rsp_won_fptp += 1
    if (pr2.get('rsp_votes', 0) or 0) > 0: rsp_pr += 1
    if pr2.get('rsp_rank') == 1: rsp_won_pr += 1

print(f"\n  RSP FPTP: contested {rsp_fptp}/165, won {rsp_won_fptp}")
print(f"  RSP PR: contested {rsp_pr}/165, won PR in {rsp_won_pr} constituencies")

# Compare RSP FPTP vs PR votes for sample constituencies
print(f"\n  RSP FPTP vs PR comparison (top 10 by PR votes):")
comparisons = []
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    dd = json.load(open(fp, encoding='utf-8'))
    fptp_v = dd.get('election_2079', {}).get('rsp_votes', 0) or 0
    pr_v = dd.get('election_2079_pr', {}).get('rsp_votes', 0) or 0
    if pr_v > 0:
        comparisons.append((bn, fptp_v, pr_v, pr_v - fptp_v))

comparisons.sort(key=lambda x: -x[2])
for bn, fv, pv, diff in comparisons[:10]:
    print(f"    {bn}: FPTP={fv:,}  PR={pv:,}  (diff={diff:+,})")

print(f"\n✅ All done!")
