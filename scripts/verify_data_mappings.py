import json
import difflib

MAPPING_FILE = 'c:/Users/Man In Black/Downloads/folder/Swing-Voter-Analysis/website/data/constituency_local_level_mapping.json'
CENSUS_CASTE = 'c:/Users/Man In Black/Downloads/folder/Swing-Voter-Analysis/website/data/nepal_caste_ethnicity_macrodata.json'

with open(MAPPING_FILE, 'r', encoding='utf-8') as f:
    mapping = json.load(f)

with open(CENSUS_CASTE, 'r', encoding='utf-8') as f:
    census_data = json.load(f)

census_districts = list(census_data['districts'].keys())
census_munis_by_district = {}
for dist, munis in census_data['districts'].items():
    census_munis_by_district[dist] = list(munis.keys())

mismatches = []
district_aliases = {
    "Eastern Rukum": "Rukum (East)",
    "Western Rukum": "Rukum (West)",
    "Parasi": "Nawalparasi (West)",
    "Nawalpur": "Nawalparasi (East)",
    "Chitwan": "Chitawan"
}

total_ll_checked = 0
unmatched_ll = []

for district, dist_data in mapping.items():
    check_dist = district_aliases.get(district, district)
    if check_dist not in census_districts:
        unmatched_ll.append({"district": district, "local_level": "ALL", "error": "District NOT FOUND"})
        continue
    
    available_munis = census_munis_by_district[check_dist]
    
    # Iterate correctly over constituencies
    for const_id, const_obj in dist_data.items():
        for local_level in const_obj.get('local_levels', []):
            total_ll_checked += 1
            
            # Direct match
            if local_level in available_munis:
                continue
                
            # Try appending suffix
            suffixes = [' Municipality', ' Rural Municipality', ' Sub-Metropolitan City', ' Metropolitan City', ' Metropolitian City', ' Sub-Metropolitian City', ' Gaunpalika', ' Nagarpalika']
            found = False
            for suf in suffixes:
                if local_level + suf in available_munis:
                    found = True
                    break
            if found:
                continue
                
            # Naive transliteration replacement
            normalized_ll = local_level.replace(' नगरपालिका', ' Municipality').replace(' गाउँपालिका', ' Rural Municipality').replace(' महानगरपालिका', ' Metropolitan City').replace(' उपमहानगरपालिका', ' Sub-Metropolitan City')
            if normalized_ll in available_munis:
                continue
                
            # Fuzzy match
            close_matches = difflib.get_close_matches(local_level, available_munis, n=3, cutoff=0.3)
            unmatched_ll.append({
                "district": district,
                "local_level": local_level,
                "closest_matches": close_matches
            })

print(f"Total Local Levels Checked: {total_ll_checked}")
print(f"Total Local Levels Mismatched: {len(unmatched_ll)}")
if unmatched_ll:
    print("\nSample Mismatches:")
    for m in unmatched_ll[:15]:
        print(f"{m['district']} -> {m['local_level']} | Closest in Census: {m.get('closest_matches', m.get('error'))}")
