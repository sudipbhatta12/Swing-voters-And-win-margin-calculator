"""Compare state-election vs central-election RSP votes for Kaski-1."""
import csv, os, glob

base = r'c:\Users\Man In Black\Downloads\folder\election-nepal-data\results'

# Central election Kaski-1
central = os.path.join(base, 'central-election', 'गण्डकी प्रदेश', 'कास्की', '1.csv')
print("=== CENTRAL ELECTION (Kaski-1) ===")
if os.path.exists(central):
    with open(central, encoding='utf-8') as f:
        for row in csv.DictReader(f):
            print(f"  Rank {row['Rank']}: {row['PoliticalPartyName'][:40]} - {row['TotalVotesReceived']}")

# State election Kaski-1
# Need to find the file with Nepali numeral folder
state_dir = os.path.join(base, 'state-election', 'गण्डकी प्रदेश', 'कास्की')
print(f"\n=== STATE ELECTION (Kaski) ===")
if os.path.isdir(state_dir):
    for const_folder in sorted(os.listdir(state_dir)):
        const_path = os.path.join(state_dir, const_folder)
        if not os.path.isdir(const_path): continue
        csv_files = glob.glob(os.path.join(const_path, '*.csv'))
        print(f"\n  Constituency: {const_folder}")
        for cf in csv_files:
            print(f"  File: {os.path.basename(cf)}")
            with open(cf, encoding='utf-8') as f:
                for row in csv.DictReader(f):
                    print(f"    Rank {row.get('Rank','?')}: {row.get('PoliticalPartyName','?')[:40]} - {row.get('TotalVotesReceived','?')}")
