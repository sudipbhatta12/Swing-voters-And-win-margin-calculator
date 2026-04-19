import json
from googletrans import Translator
from fuzzywuzzy import process
import time

MAPPING_FILE = 'c:/Users/Man In Black/Downloads/folder/Swing-Voter-Analysis/website/data/constituency_local_level_mapping.json'
CENSUS_CASTE = 'c:/Users/Man In Black/Downloads/folder/Swing-Voter-Analysis/website/data/nepal_caste_ethnicity_macrodata.json'
OUTPUT_MAP = 'nepali_to_english_muni_map.json'

def main():
    print("Loading datasets...")
    with open(MAPPING_FILE, 'r', encoding='utf-8') as f:
        mapping = json.load(f)

    with open(CENSUS_CASTE, 'r', encoding='utf-8') as f:
        census_data = json.load(f)

    # 1. Collect all Nepali Local Levels and Census English Local Levels per District
    district_aliases = {
        "Eastern Rukum": "Rukum (East)",
        "Western Rukum": "Rukum (West)",
        "Parasi": "Nawalparasi (West)",
        "Nawalpur": "Nawalparasi (East)",
        "Chitwan": "Chitawan"
    }

    census_munis_by_district = {}
    for dist, munis in census_data['districts'].items():
        census_munis_by_district[dist] = list(munis.keys())

    nepali_to_english = {}
    translator = Translator()

    total = sum(len(const.get('local_levels', [])) for dist in mapping.values() for const in dist.values())
    count = 0

    print(f"Total local levels to map: {total}")

    for district, dist_data in mapping.items():
        census_dist = district_aliases.get(district, district)
        if census_dist not in census_munis_by_district:
            print(f"WARNING: District {census_dist} not found in Census data.")
            continue
            
        available_english_munis = census_munis_by_district[census_dist]
        
        for const_id, const_obj in dist_data.items():
            for ll_nepali in const_obj.get('local_levels', []):
                count += 1
                
                # Check if we already mapped it (some constituencies might share local levels, though rare)
                if ll_nepali in nepali_to_english:
                    continue

                # Translate Nepali to English
                translated = ""
                try:
                    res = translator.translate(ll_nepali, src='ne', dest='en')
                    translated = res.text
                except Exception as e:
                    print(f"Translation error for {ll_nepali}: {e}")
                    translated = ll_nepali # fallback
                
                # Clean up translations to improve matching
                cleaned = translated.replace(" Municipality", "").replace(" Rural Municipality", "")
                cleaned = cleaned.replace(" Metropolitan City", "").replace(" Sub-Metropolitan City", "")
                cleaned = cleaned.replace(" Nagar Palika", "").replace(" Gaunpalika", "")
                cleaned = cleaned.replace(" Nagarpalika", "")
                
                # Strip Nepali suffixes if translator failed
                cleaned_nepali = ll_nepali.replace(" नगरपालिका", "").replace(" गाउँपालिका", "")
                cleaned_nepali = cleaned_nepali.replace(" महानगरपालिका", "").replace(" उपमहानगरपालिका", "")
                
                # Fuzzy match against available english munis in that district
                best_match = None
                best_score = 0
                
                if available_english_munis:
                    match, score = process.extractOne(cleaned, available_english_munis)
                    if score > 75:
                        best_match = match
                        best_score = score
                    else:
                        # Try translating just the name part before the suffix
                        try:
                            res2 = translator.translate(cleaned_nepali, src='ne', dest='en')
                            match2, score2 = process.extractOne(res2.text, available_english_munis)
                            if score2 > score:
                                best_match = match2
                                best_score = score2
                        except:
                            pass
                
                if best_match:
                    nepali_to_english[ll_nepali] = best_match
                    if count % 50 == 0:
                        print(f"[{count}/{total}] {ll_nepali} -> {translated} -> Matched: {best_match} ({best_score}%)")
                else:
                    print(f"[{count}/{total}] FAILED MATCH: {ll_nepali} -> {translated}")
                    # Assign the closest one anyway if score > 50
                    if available_english_munis:
                        m, s = process.extractOne(cleaned, available_english_munis)
                        if s > 50:
                            nepali_to_english[ll_nepali] = m
                        else:
                            nepali_to_english[ll_nepali] = "NOT_FOUND"

    print("Saving map...")
    with open(OUTPUT_MAP, 'w', encoding='utf-8') as f:
        json.dump(nepali_to_english, f, ensure_ascii=False, indent=2)
    print("Done!")

if __name__ == "__main__":
    main()
