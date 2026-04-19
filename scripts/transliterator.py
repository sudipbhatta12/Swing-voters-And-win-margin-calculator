import json
import re
from fuzzywuzzy import process

MAPPING_FILE = 'c:/Users/Man In Black/Downloads/folder/Swing-Voter-Analysis/website/data/constituency_local_level_mapping.json'
CENSUS_CASTE = 'c:/Users/Man In Black/Downloads/folder/Swing-Voter-Analysis/website/data/nepal_caste_ethnicity_macrodata.json'
OUTPUT_MAP = 'nepali_to_english_muni_map.json'

# Basic Nepali to English transliteration map
NEPALI_CHARS = {
    'क': 'ka', 'ख': 'kha', 'ग': 'ga', 'घ': 'gha', 'ङ': 'nga',
    'च': 'cha', 'छ': 'chha', 'ज': 'ja', 'झ': 'jha', 'ञ': 'nya',
    'ट': 'ta', 'ठ': 'tha', 'ड': 'da', 'ढ': 'dha', 'ण': 'na',
    'त': 'ta', 'थ': 'tha', 'द': 'da', 'ध': 'dha', 'न': 'na',
    'प': 'pa', 'फ': 'pha', 'ब': 'ba', 'भ': 'bha', 'म': 'ma',
    'य': 'ya', 'र': 'ra', 'ल': 'la', 'व': 'wa', 'श': 'sha',
    'ष': 'sha', 'स': 'sa', 'ह': 'ha', 'क्ष': 'ksha', 'त्र': 'tra', 'ज्ञ': 'gya',
    'ा': 'a', 'ि': 'i', 'ी': 'i', 'ु': 'u', 'ू': 'u', 'ृ': 'ri',
    'े': 'e', 'ै': 'ai', 'ो': 'o', 'ौ': 'au', 'ं': 'n', 'ँ': 'n',
    '्': '', 'अ': 'a', 'आ': 'a', 'इ': 'i', 'ई': 'i', 'उ': 'u', 'ऊ': 'u',
    'ए': 'e', 'ऐ': 'ai', 'ओ': 'o', 'औ': 'au', 'ऋ': 'ri'
}

def romanize(text):
    result = ""
    for char in text:
        result += NEPALI_CHARS.get(char, char)
    return result.title()

def main():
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

    nepali_to_english = {}
    
    unique_matches = 0
    total_unique = 0
    
    for district, dist_data in mapping.items():
        census_dist = district_aliases.get(district, district)
        if census_dist not in census_munis_by_district:
            continue
            
        available_english_munis = census_munis_by_district[census_dist]
        
        for const_obj in dist_data.values():
            for ll_nepali in const_obj.get('local_levels', []):
                if ll_nepali in nepali_to_english: continue
                
                total_unique += 1
                
                # Romanize and clean suffixes normally attached
                roman_name = romanize(ll_nepali)
                roman_name = roman_name.replace(" Nagarpalik", "").replace(" Nagarpalika", "")
                roman_name = roman_name.replace(" Gaunpalik", "").replace(" Gaunpalika", "")
                roman_name = roman_name.replace(" Mahanagarpalika", "").replace(" Upamahanagarpalika", "")
                
                # Strip municipality tags from English targets for matching
                eng_options = {}
                for muni in available_english_munis:
                    eng_clean = muni.replace(" Municipality", "").replace(" Rural Municipality", "")
                    eng_clean = eng_clean.replace(" Metropolitan City", "").replace(" Sub-Metropolitan City", "")
                    eng_options[eng_clean] = muni
                
                best_match = None
                best_score = 0
                
                if eng_options:
                    match_key, score = process.extractOne(roman_name.lower(), [k.lower() for k in eng_options.keys()])
                    
                    # Also try matching using first word
                    first_word = roman_name.split(' ')[0]
                    match_first, score_first = process.extractOne(first_word.lower(), [k.lower() for k in eng_options.keys()])
                    
                    if score_first > score:
                        match_key = match_first
                        score = score_first
                        
                    if score > 50:
                        # Reverse lookup the original english muni name
                        for k, v in eng_options.items():
                            if k.lower() == match_key:
                                best_match = v
                                break
                                
                if best_match:
                    nepali_to_english[ll_nepali] = best_match
                    unique_matches += 1
                else:
                    nepali_to_english[ll_nepali] = "NOT_FOUND"

    with open(OUTPUT_MAP, 'w', encoding='utf-8') as f:
        json.dump(nepali_to_english, f, ensure_ascii=False, indent=2)
    print(f"Done! Mapped {unique_matches}/{total_unique} municipalities offline.")

if __name__ == "__main__":
    main()
