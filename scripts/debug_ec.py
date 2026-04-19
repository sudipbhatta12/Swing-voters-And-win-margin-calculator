"""Debug: print actual district names and CenterConstID from EC CSV."""
import csv

with open(r'c:\Users\Man In Black\Downloads\folder\ec\election_result_2079.csv', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    keys = set()
    dist_names = set()
    for row in reader:
        dist = row.get('DistrictName', '').strip()
        cid = row.get('CenterConstID', '').strip()
        sc = row.get('SCConstID', '').strip()
        dist_names.add(dist)
        keys.add((dist, cid))

print(f"Unique districts: {len(dist_names)}")
print(f"Unique (district, CenterConstID) pairs: {len(keys)}")

# Print all district names sorted
print("\nDistrict names in EC CSV:")
for d in sorted(dist_names):
    print(f"  '{d}'")

# Print first few keys  
print(f"\nSample keys:")
for k in sorted(keys)[:20]:
    print(f"  {k}")

# Check: is CenterConstID a global serial or per-district?
print(f"\nCenterConstID range:")
cids = [int(k[1]) for k in keys if k[1].isdigit()]
print(f"  Min: {min(cids)}, Max: {max(cids)}")
print(f"  Total unique: {len(set(cids))}")

# Actually - CenterConstID might be SCConstID  
# Let's check both
with open(r'c:\Users\Man In Black\Downloads\folder\ec\election_result_2079.csv', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    row1 = next(reader)
    # Print all columns for first row
    print(f"\nAll columns for first row:")
    for k2, v in row1.items():
        print(f"  {k2}: {repr(v)}")
