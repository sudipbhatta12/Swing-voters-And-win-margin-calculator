"""Check statistics.json for election result fields."""
import json, os

# Check Kathmandu statistics.json
sf = r'c:\Users\Man In Black\Downloads\folder\data\Province_3\काठमाडौ‌\statistics.json'
d = json.load(open(sf, encoding='utf-8'))

# Print top-level keys
print(f"Top-level keys: {list(d.keys())}")

# Check for election-related fields
for k in d.keys():
    v = d[k]
    if isinstance(v, dict):
        print(f"\n{k} (dict): {list(v.keys())[:10]}")
    elif isinstance(v, list):
        print(f"\n{k} (list): {len(v)} items")
        if v and isinstance(v[0], dict):
            print(f"  First item keys: {list(v[0].keys())[:10]}")
            # Check for election data
            if any(ek in str(v[0]) for ek in ['winner', 'rsp', 'vote', 'margin', 'party']):
                print(f"  Sample: {v[0]}")
    else:
        print(f"\n{k}: {str(v)[:100]}")
