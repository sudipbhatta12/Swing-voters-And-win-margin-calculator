#!/usr/bin/env python3
"""
Verify our voter data against known ECN numbers from web searches.
"""
import json, os, glob

CONST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'website', 'data', 'constituencies')

# Known ECN numbers from web searches and user-provided data
ecn_data = {
    # Mahottari (user-provided screenshot)
    'Mahottari_1': 105456,
    'Mahottari_2': 107411,
    'Mahottari_3': 110247,
    'Mahottari_4': 107606,
    # Jhapa (nepalipatro.com.np)
    'Jhapa_1': 131067,
    'Jhapa_2': 147522,
    'Jhapa_3': 110857,
    'Jhapa_4': 130712,
    'Jhapa_5': 163379,
    # Chitwan
    'Chitwan_3': 144282,
    # Lalitpur
    'Lalitpur_2': 41130,
}

print(f"{'Constituency':<25} {'Ours':>10} {'ECN':>10} {'Diff':>8} {'%':>7}")
print("-" * 65)

total_ours = 0
total_ecn = 0
matched = 0
close = 0  # within 5%

for name in sorted(ecn_data.keys()):
    ecn_val = ecn_data[name]
    path = os.path.join(CONST_DIR, f'{name}.json')
    if not os.path.exists(path):
        print(f"{name:<25} {'MISSING':>10} {ecn_val:>10,}")
        continue
    
    d = json.load(open(path, encoding='utf-8'))
    our_val = d.get('total_voters', 0)
    diff = our_val - ecn_val
    pct = (diff / ecn_val * 100) if ecn_val else 0
    
    status = "OK" if abs(pct) < 5 else "CHECK"
    if abs(pct) < 1:
        status = "EXACT"
        matched += 1
    elif abs(pct) < 5:
        close += 1
    
    print(f"{name:<25} {our_val:>10,} {ecn_val:>10,} {diff:>+8,} {pct:>+6.1f}% {status}")
    total_ours += our_val
    total_ecn += ecn_val

print("-" * 65)
diff = total_ours - total_ecn
pct = (diff / total_ecn * 100) if total_ecn else 0
print(f"{'TOTAL (sample)':<25} {total_ours:>10,} {total_ecn:>10,} {diff:>+8,} {pct:>+6.1f}%")
print()
print(f"Exact match (<1%): {matched}/{len(ecn_data)}")
print(f"Close match (<5%): {close}/{len(ecn_data)}")
print(f"Need review:       {len(ecn_data) - matched - close}/{len(ecn_data)}")

# Also check national total
print()
nat = 0
for f in glob.glob(os.path.join(CONST_DIR, '*.json')):
    bn = os.path.splitext(os.path.basename(f))[0]
    if bn == 'index': continue
    d = json.load(open(f, encoding='utf-8'))
    if isinstance(d, dict):
        nat += d.get('total_voters', 0)

ecn_national = 17988570
diff = nat - ecn_national
print(f"National: Ours={nat:,}  ECN={ecn_national:,}  Diff={diff:+,} ({diff/ecn_national*100:+.1f}%)")
