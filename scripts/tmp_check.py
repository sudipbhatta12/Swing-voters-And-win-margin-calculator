import json
nso = json.load(open(r'c:\Users\Man In Black\Downloads\folder\Swing-Voter-Analysis\website\data\nso_census_data.json', encoding='utf-8'))
dd = nso.get('district_data', {})
for k in sorted(dd.keys()):
    if 'dhan' in k.lower() or 'terha' in k.lower():
        print(f"NSO: '{k}'")
