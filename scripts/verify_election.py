#!/usr/bin/env python3
"""
COMPREHENSIVE ELECTION DATA VERIFICATION & FIX
Cross-references constituency JSON election_2079 data against original CSV source.
Identifies and fixes all discrepancies.
"""
import json, os, glob, csv, re
from collections import defaultdict

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')
CSV_DIR = os.path.join(SCRIPT_DIR, '..', '..', 'election-nepal-data', 'results', 'central-election')
MAPPING_FILE = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituency_local_level_mapping.json')

# ── Load mapping to get province/district Nepali names ──
mapping = json.load(open(MAPPING_FILE, encoding='utf-8'))

# ── Build Nepali district folder name lookup ──
# Walk the CSV directory to map province+district to CSV paths
print("Loading original election CSV data...")
csv_data = {}  # (english_district, const_number) -> list of candidate dicts
district_map = {}  # English district -> (prov_folder, dist_folder)

# Create a mapping from English district names to Nepali folder names
# by examining CSV content (DistrictName column has Nepali name)
for prov_folder in os.listdir(CSV_DIR):
    prov_path = os.path.join(CSV_DIR, prov_folder)
    if not os.path.isdir(prov_path): continue
    for dist_folder in os.listdir(prov_path):
        dist_path = os.path.join(prov_path, dist_folder)
        if not os.path.isdir(dist_path): continue
        for csv_file in sorted(glob.glob(os.path.join(dist_path, '*.csv'))):
            const_num = os.path.splitext(os.path.basename(csv_file))[0]
            try:
                with open(csv_file, encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    candidates = []
                    for row in reader:
                        candidates.append({
                            'name': row.get('CandidateName', '').strip(),
                            'gender': row.get('Gender', '').strip(),
                            'age': int(row.get('Age', '0').strip() or 0),
                            'party': row.get('PoliticalPartyName', '').strip(),
                            'district_ne': row.get('DistrictName', '').strip(),
                            'const_id': row.get('CenterConstID', '').strip(),
                            'votes': int(row.get('TotalVotesReceived', '0').strip() or 0),
                            'status': row.get('EStatus', '').strip(),
                            'rank': int(row.get('Rank', '0').strip() or 0),
                        })
                    if candidates:
                        # Store by Nepali dist folder + const number
                        key = (dist_folder, const_num)
                        csv_data[key] = candidates
            except Exception as e:
                print(f"  Error reading {csv_file}: {e}")

print(f"  Loaded {len(csv_data)} constituency CSVs")

# ── Build mapping from English district to Nepali district folder ──
# We'll use constituency JSONs to match
# Method: For each JSON, look at its district name, find matching CSV data
# We need the Nepali district folder name -> English district name mapping

# First, get all Nepali dist folder names from CSV
ne_dist_folders = set()
for prov_folder in os.listdir(CSV_DIR):
    prov_path = os.path.join(CSV_DIR, prov_folder)
    if not os.path.isdir(prov_path): continue
    for dist_folder in os.listdir(prov_path):
        ne_dist_folders.add(dist_folder)

print(f"  {len(ne_dist_folders)} Nepali district folders found")

# Load the English-to-Nepali mapping from constituency JSONs (station municipality names show district)
# But we need a direct English->Nepali district mapping. Let me build one from RSP Excel or hardcode known.
# Actually, let's attempt to match by checking constituency count per district.

# Build a map: count constituencies per English district (from JSONs)
eng_const_counts = defaultdict(int)
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    d = json.load(open(fp, encoding='utf-8'))
    eng_const_counts[d.get('district', '')] += 1

# Count constituencies per Nepali district folder (from CSVs)
ne_const_counts = defaultdict(int)
for (dist_folder, const_num) in csv_data:
    ne_const_counts[dist_folder] += 1

# Known English -> Nepali district mapping (comprehensive)
EN_TO_NE_DIST = {
    'Achham': 'अछाम', 'Arghakhanchi': 'अर्घाखांची', 'Baglung': 'बागलुङ',
    'Baitadi': 'बैतडी', 'Bajhang': 'बझाङ', 'Bajura': 'बाजुरा',
    'Banke': 'बाँके', 'Bara': 'बारा', 'Bardiya': 'बर्दिया',
    'Bhaktapur': 'भक्तपुर', 'Bhojpur': 'भोजपुर', 'Chitawan': 'चितवन',
    'Dadeldhura': 'डडेलधुरा', 'Dailekh': 'दैलेख', 'Dang': 'दाङ',
    'Darchula': 'दार्चुला', 'Dhading': 'धादिङ', 'Dhankuta': 'धनकुटा',
    'Dhanusa': 'धनुषा', 'Dolakha': 'दोलखा', 'Dolpa': 'डोल्पा',
    'Doti': 'डोटी', 'Gorkha': 'गोरखा', 'Gulmi': 'गुल्मी',
    'Humla': 'हुम्ला', 'Ilam': 'इलाम', 'Jajarkot': 'जाजरकोट',
    'Jhapa': 'झापा', 'Jumla': 'जुम्ला', 'Kailali': 'कैलाली',
    'Kalikot': 'कालिकोट', 'Kanchanpur': 'कञ्चनपुर', 'Kapilbastu': 'कपिलवस्तु',
    'Kaski': 'कास्की', 'Kathmandu': 'काठमाडौँ', 'Kavrepalanchok': 'काभ्रेपलाञ्चोक',
    'Khotang': 'खोटाङ्ग', 'Lalitpur': 'ललितपुर', 'Lamjung': 'लमजुंग',
    'Mahottari': 'महोत्तरी', 'Makwanpur': 'मकवानपुर', 'Manang': 'मनाङ्ग',
    'Morang': 'मोरङ्ग', 'Mugu': 'मुगु', 'Mustang': 'मुस्तांग',
    'Myagdi': 'म्याग्दी', 'Nawalpur': 'नवलपरासी (बर्दघाट सुस्ता पूर्व)',
    'Nuwakot': 'नुवाकोट', 'Okhaldhunga': 'ओखलढुंगा', 'Palpa': 'पाल्पा',
    'Panchthar': 'पाँचथर', 'Parasi': 'नवलपरासी (बर्दघाट सुस्ता पश्चिम)',
    'Parbat': 'पर्वत', 'Parsa': 'पर्सा', 'Pyuthan': 'प्युठान',
    'Ramechhap': 'रामेछाप', 'Rasuwa': 'रसुवा', 'Rautahat': 'रौतहट',
    'Rolpa': 'रोल्पा', 'Rupandehi': 'रूपन्देही', 'Salyan': 'सल्यान',
    'Sankhuwasabha': 'संखुवासभा', 'Saptari': 'सप्तरी', 'Sarlahi': 'सर्लाही',
    'Sindhuli': 'सिन्धुली', 'Sindhupalchok': 'सिन्धुपाल्चोक',
    'Siraha': 'सिराहा', 'Solukhumbu': 'सोलुखुम्बु', 'Sunsari': 'सुनसरी',
    'Surkhet': 'सुर्खेत', 'Syangja': 'स्याङ्जा', 'Tanahun': 'तनहुँ',
    'Taplejung': 'ताप्लेजुंग', 'Terhathum': 'तेर्हथुम', 'Udayapur': 'उदयपुर',
    'Eastern Rukum': 'रुकुम पूर्व', 'Western Rukum': 'रुकुम पश्चिम',
}

# ── Cross-reference ──
print("\n" + "=" * 70)
print("CROSS-REFERENCING CONSTITUENCY DATA vs ORIGINAL CSVs")
print("=" * 70)

errors = []
fixes = {}  # bn -> dict of fixes to apply
matched = 0
unmatched = 0
rsp_party_names = set()

for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    d = json.load(open(fp, encoding='utf-8'))
    
    dist = d.get('district', '')
    const = str(d.get('constituency', ''))
    e79 = d.get('election_2079', {})
    
    ne_dist = EN_TO_NE_DIST.get(dist, '')
    csv_key = (ne_dist, const)
    csv_cands = csv_data.get(csv_key, [])
    
    if not csv_cands:
        unmatched += 1
        errors.append(f"NO CSV: {bn} (dist={dist}, ne_dist='{ne_dist}', const={const})")
        continue
    
    matched += 1
    
    # Sort CSV candidates by rank
    csv_cands_sorted = sorted(csv_cands, key=lambda x: x['rank'])
    winner = csv_cands_sorted[0]
    total_csv_votes = sum(c['votes'] for c in csv_cands_sorted)
    
    # Find RSP candidate
    rsp_cand = None
    for c in csv_cands_sorted:
        p = c['party']
        if 'स्वतन्त्र' in p or 'swatantra' in p.lower() or 'RSP' in p:
            rsp_cand = c
            rsp_party_names.add(p)
            break
    
    # Store fix data
    fix = {}
    
    # Check winner_party
    json_winner = e79.get('winner_party', '')
    if not json_winner and winner:
        fix['winner_party_ne'] = winner['party']
        errors.append(f"{bn}: Missing winner_party. CSV winner: {winner['party']} ({winner['name']}) with {winner['votes']:,} votes")
    
    # Add winner_votes and total_valid_votes (always — these are missing in all JSONs)
    fix['winner_votes'] = winner['votes']
    fix['winner_name'] = winner['name']
    fix['total_valid_votes'] = total_csv_votes
    fix['total_candidates'] = len(csv_cands_sorted)
    
    # Build candidates list
    fix['candidates'] = csv_cands_sorted
    
    # Check RSP data
    json_rsp_votes = e79.get('rsp_votes', 0) or 0
    if rsp_cand:
        csv_rsp_votes = rsp_cand['votes']
        csv_rsp_rank = rsp_cand['rank']
        csv_rsp_share = round(csv_rsp_votes / total_csv_votes * 100, 2) if total_csv_votes > 0 else 0
        
        # Verify RSP votes match
        if json_rsp_votes > 0 and abs(json_rsp_votes - csv_rsp_votes) > 5:
            errors.append(f"{bn}: RSP votes mismatch: JSON={json_rsp_votes:,} vs CSV={csv_rsp_votes:,}")
            fix['rsp_votes'] = csv_rsp_votes
            fix['rsp_vote_share'] = csv_rsp_share
            fix['rsp_rank'] = csv_rsp_rank
        elif json_rsp_votes == 0:
            fix['rsp_votes'] = csv_rsp_votes
            fix['rsp_vote_share'] = csv_rsp_share
            fix['rsp_rank'] = csv_rsp_rank
            fix['rsp_candidate_ne'] = rsp_cand['name']
        
        # Calculate correct gap
        gap = winner['votes'] - csv_rsp_votes
        json_gap = e79.get('gap_to_winner_abs', 0) or 0
        if csv_rsp_rank == 1:
            gap = 0  # RSP won!
        fix['gap_to_winner_abs'] = gap
        fix['gap_to_winner_pct'] = round(gap / total_csv_votes * 100, 2) if total_csv_votes > 0 else 0
        
        if json_gap > 0 and abs(json_gap - gap) > 10:
            errors.append(f"{bn}: Gap mismatch: JSON={json_gap:,} vs computed={gap:,}")
    
    # Check margin (winner - runner_up)
    if len(csv_cands_sorted) >= 2:
        margin = csv_cands_sorted[0]['votes'] - csv_cands_sorted[1]['votes']
        json_margin = e79.get('margin_absolute', 0) or 0
        if json_margin > 0 and abs(json_margin - margin) > 10:
            errors.append(f"{bn}: Margin mismatch: JSON={json_margin:,} vs CSV={margin:,}")
        fix['margin_absolute'] = margin
        fix['margin_pct'] = round(margin / total_csv_votes * 100, 2) if total_csv_votes > 0 else 0
        fix['runner_up_party_ne'] = csv_cands_sorted[1]['party']
        fix['runner_up_name'] = csv_cands_sorted[1]['name']
    
    fixes[bn] = fix

print(f"\n  Matched: {matched}/165")
print(f"  Unmatched: {unmatched}/165")
print(f"\n  RSP party names found in CSV: {rsp_party_names}")
print(f"\n  Errors/discrepancies: {len(errors)}")
for e in sorted(errors):
    print(f"    ❌ {e}")

# ── Report summary stats ──
print(f"\n{'='*70}")
print("FIELDS TO ADD/FIX (from CSVs):")
print(f"{'='*70}")
will_add_winner_votes = sum(1 for f in fixes.values() if 'winner_votes' in f)
will_add_candidates = sum(1 for f in fixes.values() if 'candidates' in f)
will_fix_rsp = sum(1 for f in fixes.values() if 'rsp_votes' in f)
will_fix_gap = sum(1 for f in fixes.values() if 'gap_to_winner_abs' in f)
print(f"  winner_votes (add): {will_add_winner_votes}")
print(f"  candidates list (add): {will_add_candidates}")
print(f"  total_valid_votes (add): {will_add_winner_votes}")
print(f"  RSP data (fix/add): {will_fix_rsp}")
print(f"  gap_to_winner (fix/add): {will_fix_gap}")

# Save fixes for next step
with open(os.path.join(SCRIPT_DIR, 'election_fixes.json'), 'w', encoding='utf-8') as f:
    json.dump(fixes, f, ensure_ascii=False, indent=2, default=str)
print(f"\nFixes saved to election_fixes.json ({len(fixes)} constituencies)")
