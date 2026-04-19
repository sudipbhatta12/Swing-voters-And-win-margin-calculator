#!/usr/bin/env python3
"""
Fix station-to-constituency assignment across all 165 constituencies.

Strategy:
1. The authoritative mapping tells us which Nepali LLs belong to each constituency
2. Each constituency JSON has polling_stations with English municipality names
3. We build a correct Nepali→English mapping using transliteration matching
4. Then filter stations to only keep those whose municipality belongs to this constituency
"""
import json, os, glob, re, unicodedata
from collections import defaultdict

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')
MAPPING_FILE = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituency_local_level_mapping.json')

# Common Devanagari → Latin transliteration pairs for matching
TRANSLIT = {
    'ा': 'a', 'ि': 'i', 'ी': 'i', 'ु': 'u', 'ू': 'u',
    'े': 'e', 'ै': 'ai', 'ो': 'o', 'ौ': 'au',
    'क': 'k', 'ख': 'kh', 'ग': 'g', 'घ': 'gh', 'ङ': 'ng',
    'च': 'ch', 'छ': 'chh', 'ज': 'j', 'झ': 'jh', 'ञ': 'n',
    'ट': 't', 'ठ': 'th', 'ड': 'd', 'ढ': 'dh', 'ण': 'n',
    'त': 't', 'थ': 'th', 'द': 'd', 'ध': 'dh', 'न': 'n',
    'प': 'p', 'फ': 'ph', 'ब': 'b', 'भ': 'bh', 'म': 'm',
    'य': 'y', 'र': 'r', 'ल': 'l', 'व': 'w', 'श': 'sh',
    'ष': 'sh', 'स': 's', 'ह': 'h', 'ं': 'n', 'ँ': 'n',
    '्': '', 'अ': 'a', 'आ': 'a', 'इ': 'i', 'ई': 'i',
    'उ': 'u', 'ऊ': 'u', 'ए': 'e', 'ऐ': 'ai', 'ओ': 'o',
    'औ': 'au', 'ृ': 'ri',
}

def rough_translit(nepali_text):
    """Rough transliteration of Nepali to Latin for fuzzy matching."""
    # Remove suffixes
    for suffix in ['महानगरपालिका', 'उपमहानगरपालिका', 'नगरपालिका', 'गाउँपालिका']:
        nepali_text = nepali_text.replace(suffix, '')
    nepali_text = nepali_text.strip()
    
    result = []
    for ch in nepali_text:
        if ch in TRANSLIT:
            result.append(TRANSLIT[ch])
        elif ch == ' ':
            result.append(' ')
        # Skip virama and other marks
    
    text = ''.join(result)
    # Add implicit 'a' after consonants (rough rule)
    return text.lower().replace(' ', '')

def normalize_eng(name):
    """Normalize English municipality name for matching."""
    return name.lower().replace(' ', '').replace('-', '').replace('.', '')

def similarity_score(s1, s2):
    """Simple character-level similarity."""
    if not s1 or not s2:
        return 0
    # Longest common substring ratio
    m = len(s1)
    n = len(s2)
    dp = [[0]*(n+1) for _ in range(m+1)]
    mx = 0
    for i in range(1, m+1):
        for j in range(1, n+1):
            if s1[i-1] == s2[j-1]:
                dp[i][j] = dp[i-1][j-1] + 1
                mx = max(mx, dp[i][j])
    return mx / max(m, n)

# Load authoritative mapping
with open(MAPPING_FILE, encoding='utf-8') as f:
    ll_mapping = json.load(f)

# Load all constituency data
all_const = {}
for filepath in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    basename = os.path.splitext(os.path.basename(filepath))[0]
    if basename == 'index':
        continue
    with open(filepath, encoding='utf-8') as f:
        d = json.load(f)
    if isinstance(d, dict):
        all_const[basename] = d

# Build Nepali→English mapping per district using transliteration matching
ne_eng_map = {}
for dist, dist_map in ll_mapping.items():
    # Collect all Nepali LL names in this district
    all_ne_names = set()
    for const_data in dist_map.values():
        for ne_name in const_data.get('local_level_wards', {}):
            all_ne_names.add(ne_name)
    
    # Collect all English municipality names from station data in this district
    all_eng_names = set()
    for basename, d in all_const.items():
        if d.get('district', '') == dist:
            for s in d.get('polling_stations', []):
                m = s.get('municipality', '')
                if m:
                    all_eng_names.add(m)
    
    # Match using transliteration similarity
    ne_translit = {ne: rough_translit(ne) for ne in all_ne_names}
    eng_normalized = {eng: normalize_eng(eng) for eng in all_eng_names}
    
    # Build score matrix
    scores = []
    for ne_name in all_ne_names:
        for eng_name in all_eng_names:
            score = similarity_score(ne_translit[ne_name], eng_normalized[eng_name])
            scores.append((score, ne_name, eng_name))
    
    # Greedy one-to-one matching
    scores.sort(reverse=True)
    used_ne = set()
    used_eng = set()
    district_map = {}
    
    for score, ne_name, eng_name in scores:
        if ne_name in used_ne or eng_name in used_eng:
            continue
        if score > 0.3:  # Minimum similarity threshold
            district_map[ne_name] = eng_name
            used_ne.add(ne_name)
            used_eng.add(eng_name)
    
    ne_eng_map[dist] = district_map

# Save mapping
out_path = os.path.join(SCRIPT_DIR, 'ne_to_eng_mapping.json')
with open(out_path, 'w', encoding='utf-8') as f:
    json.dump(ne_eng_map, f, ensure_ascii=False, indent=2)

total = sum(len(v) for v in ne_eng_map.values())
unmatched = 0
for dist, dist_map in ll_mapping.items():
    for const_data in dist_map.values():
        for ne_name in const_data.get('local_level_wards', {}):
            if ne_name not in ne_eng_map.get(dist, {}):
                unmatched += 1

print(f"Built mapping: {total} matched, {unmatched} unmatched")

# Verify Mahottari
print(f"\n--- Mahottari mappings ---")
for ne, eng in sorted(ne_eng_map.get('Mahottari', {}).items()):
    print(f"  {ne} -> {eng}")

# Now identify which constituencies have WRONG stations
print(f"\n--- Constituencies with misassigned stations ---")
wrong_count = 0
for basename, d in sorted(all_const.items()):
    dist = d.get('district', '')
    const = str(d.get('constituency', ''))
    
    dist_map = ll_mapping.get(dist, {})
    const_map = dist_map.get(const, None)
    if not const_map:
        continue
    
    # Get authoritative English municipality names for this constituency
    auth_eng_munis = set()
    for ne_name in const_map.get('local_level_wards', {}):
        eng_name = ne_eng_map.get(dist, {}).get(ne_name)
        if eng_name:
            auth_eng_munis.add(eng_name)
    
    if not auth_eng_munis:
        continue
    
    # Check which stations have municipalities NOT in the authoritative list
    station_munis = set(s.get('municipality', '') for s in d.get('polling_stations', []))
    wrong_munis = station_munis - auth_eng_munis
    
    if wrong_munis:
        wrong_stations = sum(1 for s in d.get('polling_stations', []) if s.get('municipality', '') in wrong_munis)
        wrong_voters = sum(s.get('total', 0) for s in d.get('polling_stations', []) if s.get('municipality', '') in wrong_munis)
        print(f"  {basename}: has [{', '.join(sorted(wrong_munis))}] but should only have [{', '.join(sorted(auth_eng_munis))}]")
        print(f"    -> {wrong_stations} wrong stations, {wrong_voters:,} wrong voters")
        wrong_count += 1

print(f"\nTotal constituencies with wrong stations: {wrong_count}")
