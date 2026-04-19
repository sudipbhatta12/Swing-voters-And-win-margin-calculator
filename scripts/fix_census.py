#!/usr/bin/env python3
"""Populate census_macrodata from caste/ethnicity + additional macrodata files.
Caste file uses SAME district names as constituency JSONs.
Additional file uses SAME district names as constituency JSONs.
Only Nawalpur/Parasi need mapping."""
import json, os, glob

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')
DATA_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data')

caste_data = json.load(open(os.path.join(DATA_DIR, 'nepal_caste_ethnicity_macrodata.json'), encoding='utf-8'))
addl_data = json.load(open(os.path.join(DATA_DIR, 'nepal_additional_macrodata.json'), encoding='utf-8'))

caste_dists = caste_data.get('districts', {})
addl_dists = addl_data.get('districts', {})

# The macrodata files use the SAME district names as our JSONs, EXCEPT:
DIST_MAP = {
    'Nawalpur': 'Nawalparasi (Bardaghat Susta East)',
    'Parasi': 'Nawalparasi (Bardaghat Susta West)',
    'Eastern Rukum': 'Rukum (East)',
    'Western Rukum': 'Rukum (West)',
    'Tanahun': 'Tanahu',
}

def normalize_muni(name):
    n = name.strip()
    for s in [' गाउँपालिका', ' नगरपालिका', ' महानगरपालिका', ' उपमहानगरपालिका',
              ' Gaunpalika', ' Nagarpalika', ' Metropolitan City', ' Sub-Metropolitan City',
              ' Rural Municipality', ' Municipality']:
        n = n.replace(s, '')
    return n.strip().lower()

populated = 0
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    d = json.load(open(fp, encoding='utf-8'))
    dist = d.get('district', '')
    macro_dist = DIST_MAP.get(dist, dist)
    
    # --- CASTE ---
    dist_caste = caste_dists.get(macro_dist, {})
    agg_caste = {}
    for muni_name, muni_data in dist_caste.items():
        if isinstance(muni_data, dict):
            for k, v in muni_data.items():
                if isinstance(v, (int, float)):
                    agg_caste[k] = agg_caste.get(k, 0) + int(v)
    
    # --- ADDITIONAL ---
    dist_addl = addl_dists.get(macro_dist, {})
    agg_religion = {}
    agg_language = {}
    agg_marital = {}
    agg_literacy = {}
    
    for muni_name, muni_data in dist_addl.items():
        if not isinstance(muni_data, dict): continue
        for group, count in muni_data.get('religion', {}).items():
            if isinstance(count, (int, float)):
                agg_religion[group] = agg_religion.get(group, 0) + int(count)
        for group, count in muni_data.get('mother_tongue', {}).items():
            if isinstance(count, (int, float)):
                agg_language[group] = agg_language.get(group, 0) + int(count)
        for group, count in muni_data.get('marital_status', {}).items():
            if isinstance(count, (int, float)):
                agg_marital[group] = agg_marital.get(group, 0) + int(count)
        for group, count in muni_data.get('literacy', {}).items():
            if isinstance(count, (int, float)):
                agg_literacy[group] = agg_literacy.get(group, 0) + int(count)
    
    cm = {}
    if agg_caste:
        cm['caste_ethnicity'] = dict(sorted(agg_caste.items(), key=lambda x: -x[1]))
    if agg_religion:
        cm['religion'] = dict(sorted(agg_religion.items(), key=lambda x: -x[1]))
    if agg_language:
        cm['mother_tongue'] = dict(sorted(agg_language.items(), key=lambda x: -x[1]))
    if agg_literacy:
        cm['literacy'] = agg_literacy
    if agg_marital:
        cm['marital_status'] = agg_marital
    cm['total_ethnic_groups'] = len(agg_caste)
    
    if agg_caste or agg_religion or agg_language:
        d['census_macrodata'] = cm
        with open(fp, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
        populated += 1
    else:
        print(f"  ⚠ No data for {bn} (district={dist}, tried={macro_dist})")

print(f"\nPopulated: {populated}/165")

# Coverage
has_ce = has_rel = has_lang = has_lit = 0
for fp in glob.glob(os.path.join(CONST_DIR, '*.json')):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    d2 = json.load(open(fp, encoding='utf-8'))
    cm2 = d2.get('census_macrodata', {})
    if cm2.get('caste_ethnicity'): has_ce += 1
    if cm2.get('religion'): has_rel += 1
    if cm2.get('mother_tongue'): has_lang += 1
    if cm2.get('literacy'): has_lit += 1
print(f"\nCoverage:")
print(f"  caste_ethnicity: {has_ce}/165")
print(f"  religion: {has_rel}/165")
print(f"  mother_tongue: {has_lang}/165")
print(f"  literacy: {has_lit}/165")

# Sample
d = json.load(open(os.path.join(CONST_DIR, 'Kathmandu_1.json'), encoding='utf-8'))
cm = d.get('census_macrodata', {})
print(f"\nKTM-1: ethnic_groups={cm.get('total_ethnic_groups', 0)}")
ce = cm.get('caste_ethnicity', {})
print(f"  castes: {dict(list(ce.items())[:5])}")
