"""Build Nepali-to-English local level mapping.
Strategy: For each district, get Nepali LLs from constituency data and 
English LLs from census CSV. They should match 1:1 alphabetically within district.
Use caste_ethnicity macrodata (which has english muni names per district) as bridge.
"""
import json, os, glob, csv, re

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')
CENSUS_DIR = os.path.join(SCRIPT_DIR, '..', '..', 'nepal-census-data')
DATA_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data')

# Get Nepali LLs per district from constituency JSONs (from station data)
ne_per_dist = {}
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    d = json.load(open(fp, encoding='utf-8'))
    dist = d.get('district', '')
    for s in d.get('polling_stations', []):
        if isinstance(s, dict) and s.get('municipality'):
            ne_per_dist.setdefault(dist, set()).add(s['municipality'])

# Get English LLs per district from caste macrodata
caste = json.load(open(os.path.join(DATA_DIR, 'nepal_caste_ethnicity_macrodata.json'), encoding='utf-8'))
en_per_dist = {}
DIST_MAP = {
    'Chitawan': 'Chitawan', 'Dhanusa': 'Dhanusa', 'Kapilbastu': 'Kapilbastu',
    'Eastern Rukum': 'Rukum (East)', 'Western Rukum': 'Rukum (West)',
    'Parasi': 'Nawalparasi (Bardaghat Susta West)', 'Nawalpur': 'Nawalparasi (Bardaghat Susta East)',
    'Tanahun': 'Tanahu',
}
for dist in ne_per_dist:
    macro_dist = DIST_MAP.get(dist, dist)
    munis = caste.get('districts', {}).get(macro_dist, {})
    en_per_dist[dist] = sorted(munis.keys())

# Build mapping
def strip_ne_suffix(name):
    for s in [' गाउँपालिका', ' नगरपालिका', ' महानगरपालिका', ' उपमहानगरपालिका']:
        name = name.replace(s, '')
    return name.strip()

def strip_en_suffix(name):
    for s in [' Gaunpalika', ' Nagarpalika', ' Metropolitan City', ' Sub-Metropolitan City',
              ' Rural Municipality', ' Municipality']:
        name = name.replace(s, '')
    return name.strip()

mapped = 0
unmapped = 0
ne_to_en = {}

for dist in sorted(ne_per_dist.keys()):
    ne_names = sorted(ne_per_dist[dist])
    en_names = en_per_dist.get(dist, [])
    
    ne_stripped = [strip_ne_suffix(n) for n in ne_names]
    en_stripped = [strip_en_suffix(n) for n in en_names]
    
    if len(ne_names) == len(en_names):
        # Same count — try 1:1 mapping by alphabetical order
        for ne, en in zip(ne_names, en_names):
            ne_to_en[ne] = strip_en_suffix(en)
            mapped += 1
    else:
        # Different count — need fuzzy matching
        # For each Nepali name, try to find best English match
        for ne in ne_names:
            ne_to_en[ne] = None
            unmapped += 1

print(f"Mapped: {mapped}, Unmapped: {unmapped}")
print(f"Districts with count mismatch:")
for dist in sorted(ne_per_dist.keys()):
    ne_n = len(ne_per_dist[dist])
    en_n = len(en_per_dist.get(dist, []))
    if ne_n != en_n:
        print(f"  {dist}: NE={ne_n}, EN={en_n}")

# Save mapping
output = os.path.join(DATA_DIR, 'nepali_to_english_ll.json')
with open(output, 'w', encoding='utf-8') as f:
    json.dump(ne_to_en, f, ensure_ascii=False, indent=2)
print(f"\nSaved to {output}")

# Verify sample
for ne, en in list(ne_to_en.items())[:5]:
    print(f"  '{ne}' -> '{en}'")
