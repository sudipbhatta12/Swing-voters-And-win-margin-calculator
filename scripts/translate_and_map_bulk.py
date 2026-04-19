import json
from googletrans import Translator
from fuzzywuzzy import process
import concurrent.futures

MAPPING_FILE = 'c:/Users/Man In Black/Downloads/folder/Swing-Voter-Analysis/website/data/constituency_local_level_mapping.json'
CENSUS_CASTE = 'c:/Users/Man In Black/Downloads/folder/Swing-Voter-Analysis/website/data/nepal_caste_ethnicity_macrodata.json'
OUTPUT_MAP = 'nepali_to_english_muni_map.json'

def translate_batch(translator, texts):
    res = {}
    for t in texts:
        try:
            res[t] = translator.translate(t, src='ne', dest='en').text
        except:
            res[t] = t
    return res

def main():
    print("Loading datasets...")
    with open(MAPPING_FILE, 'r', encoding='utf-8') as f:
        mapping = json.load(f)

    with open(CENSUS_CASTE, 'r', encoding='utf-8') as f:
        census_data = json.load(f)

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

    # 1. Collect all unique Nepali names to translate
    unique_nepali_names = set()
    for district, dist_data in mapping.items():
        for const_obj in dist_data.values():
            for ll_nepali in const_obj.get('local_levels', []):
                unique_nepali_names.add(ll_nepali)
                
    unique_nepali_list = list(unique_nepali_names)
    print(f"Total unique municipalities to map: {len(unique_nepali_list)}")

    # 2. Bulk Translate Concurrent
    print("Starting translation...")
    translator = Translator()
    translations = {}
    
    # Split into chunks of 50
    chunks = [unique_nepali_list[i:i+50] for i in range(0, len(unique_nepali_list), 50)]
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(translate_batch, Translator(), chunk) for chunk in chunks]
        for idx, future in enumerate(concurrent.futures.as_completed(futures)):
            translations.update(future.result())
            print(f"Translated chunk {idx+1}/{len(chunks)}")

    # 3. Match
    nepali_to_english = {}
    
    for district, dist_data in mapping.items():
        census_dist = district_aliases.get(district, district)
        if census_dist not in census_munis_by_district:
            continue
            
        available_english_munis = census_munis_by_district[census_dist]
        
        for const_obj in dist_data.values():
            for ll_nepali in const_obj.get('local_levels', []):
                translated = translations.get(ll_nepali, ll_nepali)
                
                cleaned = translated.replace(" Municipality", "").replace(" Rural Municipality", "")
                cleaned = cleaned.replace(" Metropolitan City", "").replace(" Sub-Metropolitan City", "")
                cleaned = cleaned.replace(" Gaunpalika", "").replace(" Nagarpalika", "")
                
                cleaned_nepali = ll_nepali.replace(" नगरपालिका", "").replace(" गाउँपालिका", "")
                cleaned_nepali = cleaned_nepali.replace(" महानगरपालिका", "").replace(" उपमहानगरपालिका", "")
                
                best_match = None
                best_score = 0
                
                if available_english_munis:
                    match, score = process.extractOne(cleaned, available_english_munis)
                    if score > 70:
                        best_match = match
                        best_score = score
                    else:
                        try:
                            # Direct translated base
                            res2 = translator.translate(cleaned_nepali, src='ne', dest='en').text
                            match2, score2 = process.extractOne(res2, available_english_munis)
                            if score2 > score:
                                best_match = match2
                                best_score = score2
                            else:
                                best_match = match
                                best_score = score
                        except:
                            best_match = match
                            best_score = score
                
                if best_match:
                    nepali_to_english[ll_nepali] = best_match

    print("Saving map...")
    with open(OUTPUT_MAP, 'w', encoding='utf-8') as f:
        json.dump(nepali_to_english, f, ensure_ascii=False, indent=2)
    print("Map saved successfully!")

if __name__ == "__main__":
    main()
