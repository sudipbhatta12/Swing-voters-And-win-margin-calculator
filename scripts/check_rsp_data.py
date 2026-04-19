"""Check RSP_Constituency_Data.json for election 2079 result fields."""
import json

d = json.load(open(r'c:\Users\Man In Black\Downloads\folder\RSP_Constituency_Data.json', encoding='utf-8'))

if isinstance(d, dict):
    print(f"Type: dict, keys: {list(d.keys())[:10]}")
    # Check first entry
    for k, v in list(d.items())[:1]:
        print(f"\nKey: {k}")
        if isinstance(v, dict):
            for k2, v2 in v.items():
                if isinstance(v2, (dict, list)):
                    print(f"  {k2}: {type(v2).__name__} ({len(v2)})")
                    if isinstance(v2, dict):
                        print(f"    keys: {list(v2.keys())[:10]}")
                else:
                    print(f"  {k2}: {v2}")
elif isinstance(d, list):
    print(f"Type: list, length: {len(d)}")
    if d:
        item = d[0]
        print(f"\nFirst item keys: {list(item.keys())}")
        for k, v in item.items():
            if k == 'election_2079':
                print(f"\n  election_2079:")
                for k2, v2 in v.items():
                    if isinstance(v2, list):
                        print(f"    {k2}: list ({len(v2)})")
                        if v2:
                            print(f"      sample: {v2[0]}")
                    else:
                        print(f"    {k2}: {v2}")
            elif k == 'election_2074':
                print(f"\n  election_2074:")
                for k2, v2 in v.items():
                    if isinstance(v2, list):
                        print(f"    {k2}: list ({len(v2)})")
                    else:
                        print(f"    {k2}: {v2}")
            elif isinstance(v, (dict, list)):
                pass  # skip
            else:
                print(f"  {k}: {v}")
