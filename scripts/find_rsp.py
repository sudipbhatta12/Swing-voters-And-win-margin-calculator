"""Search for RSP party name across all CSVs in both central and state elections."""
import csv, os, glob

base = r'c:\Users\Man In Black\Downloads\folder\election-nepal-data\results'
rsp_keywords = ['रास्ट्रिय स्वतन्त्र', 'स्वतन्त्र', 'swatantra', 'RSP']

for election_type in ['central-election', 'state-election']:
    edir = os.path.join(base, election_type)
    if not os.path.isdir(edir): continue
    print(f"\n{'='*60}")
    print(f"  {election_type}")
    print(f"{'='*60}")
    
    found = 0
    total_csvs = 0
    for root, dirs, files in os.walk(edir):
        for f in files:
            if not f.endswith('.csv'): continue
            total_csvs += 1
            fp = os.path.join(root, f)
            try:
                with open(fp, encoding='utf-8') as fh:
                    reader = csv.DictReader(fh)
                    for row in reader:
                        party = row.get('PoliticalPartyName', '')
                        if any(kw in party for kw in rsp_keywords):
                            if found < 5:
                                rp = os.path.relpath(fp, edir)
                                print(f"  Found: {rp} -> {party} = {row.get('TotalVotesReceived','')} votes")
                            found += 1
            except: pass
    
    print(f"\n  Total CSVs: {total_csvs}, Files with RSP/Swatantra: {found}")

# Also check Friday19/Monday22 folders
print(f"\n{'='*60}")
print(f"  Monday22 (by party)")
print(f"{'='*60}")
swt_file = os.path.join(base, '..', 'Monday22', 'स्वतन्त्र.csv')
if os.path.exists(swt_file):
    with open(swt_file, encoding='utf-8') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        print(f"  Total rows: {len(rows)}")
        if rows:
            print(f"  Columns: {list(rows[0].keys())}")
            for r in rows[:3]:
                print(f"    {r}")
