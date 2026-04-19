"""Debug: check actual column values for first rows from EC CSV."""
import csv

with open(r'c:\Users\Man In Black\Downloads\folder\ec\election_result_2079.csv', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    print(f"Columns: {reader.fieldnames}")
    print()
    
    # Print key fields for first 5 rows
    for i, row in enumerate(reader):
        if i >= 20: break
        print(f"Row {i+1}: Dist={row.get('DistrictName','')[:15]} DistCd={row.get('DistrictCd','')} " +
              f"SCConstID={row.get('SCConstID','')} CenterConstID={row.get('CenterConstID','')} " +
              f"SerialNo={row.get('SerialNo','')} Rank={row.get('Rank','')} " +
              f"Votes={row.get('TotalVoteReceived','')} State={row.get('State','')}")

# Also count: how many unique (DistrictName, SCConstID) with actual const > 0
print("\n\nUnique (DistrictCd, SCConstID) pairs:")
with open(r'c:\Users\Man In Black\Downloads\folder\ec\election_result_2079.csv', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    pairs = set()
    for row in reader:
        dist_cd = row.get('DistrictCd', '').strip()
        sc = row.get('SCConstID', '').strip()
        center = row.get('CenterConstID', '').strip()
        pairs.add((dist_cd, sc, center))
    
    print(f"  Total unique: {len(pairs)}")
    # Print sorted
    for p in sorted(pairs)[:20]:
        print(f"  DistCd={p[0]} SCConstID={p[1]} CenterConstID={p[2]}")
