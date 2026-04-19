"""Add census_population to census_macrodata from NSO district data."""
import json, os, glob

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')
NSO_FILE = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'nso_census_data.json')

nso = json.load(open(NSO_FILE, encoding='utf-8'))
dd = nso.get('district_data', {})

# Build lookup (lowercase)
dist_lookup = {}
for name, data in dd.items():
    dist_lookup[name.lower()] = data

DIST_MAP = {
    'Eastern Rukum': 'Rukum (East)', 'Western Rukum': 'Rukum (West)',
    'Parasi': 'Nawalparasi (West)', 'Nawalpur': 'Nawalparasi (East)',
    'Tanahun': 'Tanahu', 'Dhanusa': 'Dhanusha',
}

updated = 0
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    d = json.load(open(fp, encoding='utf-8'))
    dist = d.get('district', '')
    
    nso_key = DIST_MAP.get(dist, dist)
    nso_dist = dist_lookup.get(nso_key.lower(), {})
    pop = nso_dist.get('population', {})
    
    cm = d.get('census_macrodata', {})
    if pop:
        cm['census_population'] = pop.get('total', 0)
        cm['census_pop_male'] = pop.get('male', 0)
        cm['census_pop_female'] = pop.get('female', 0)
        d['census_macrodata'] = cm
        with open(fp, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
        updated += 1
    else:
        print(f'  No pop for {bn} (dist={dist}, key={nso_key})')

print(f'Updated: {updated}/165')

# Sample
d = json.load(open(os.path.join(CONST_DIR, 'Kathmandu_1.json'), encoding='utf-8'))
cm = d.get('census_macrodata', {})
print(f'KTM-1: census_pop={cm.get("census_population", 0):,}')
