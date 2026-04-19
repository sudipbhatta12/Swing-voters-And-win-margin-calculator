import json
from pathlib import Path

f_path = Path('c:/Users/Man In Black/Downloads/folder/Swing-Voter-Analysis/website/data/nepal_additional_macrodata.json')
with open(f_path, 'r', encoding='utf-8') as f:
    data = json.load(f)
    print(f"Total Districts downloaded: {len(data['districts'])}")
    ktm = data['districts'].get('Kathmandu', {})
    if ktm:
        first_mun = list(ktm.keys())[0]
        print(f"\nSample data for Kathmandu -> {first_mun}:")
        print(json.dumps(ktm[first_mun], indent=2)[:500])
