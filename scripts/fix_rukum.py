#!/usr/bin/env python3
"""Fix the empty winner_party fields for Eastern_Rukum_1 and Western_Rukum_1."""
import json, os

CONST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'website', 'data', 'constituencies')

fixes = {
    'Eastern_Rukum_1': {
        'winner_party': 'Maoist',
        'runner_up_party': 'NC',
    },
    'Western_Rukum_1': {
        'winner_party': 'Maoist',
        'runner_up_party': 'UML',
    },
}

for name, fix_data in fixes.items():
    filepath = os.path.join(CONST_DIR, f'{name}.json')
    with open(filepath, 'r', encoding='utf-8') as f:
        d = json.load(f)
    
    e79 = d.get('election_2079', {})
    for key, val in fix_data.items():
        old = e79.get(key, '')
        e79[key] = val
        print(f'{name}: {key} = "{old}" -> "{val}"')
    
    d['election_2079'] = e79
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    print(f'  Saved {name}.json')

print('\nDone!')
