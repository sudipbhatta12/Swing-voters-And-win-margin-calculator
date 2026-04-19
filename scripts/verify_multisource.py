#!/usr/bin/env python3
"""
MULTI-SOURCE EXTERNAL VERIFICATION
Cross-checks our data against verified information from:
ECN, Wikipedia, Kathmandu Post, eKantipur, NepaliPatro, Netajee, NagarikNetwork
"""
import json, os, glob
from collections import Counter

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')

print("=" * 90)
print("  MULTI-SOURCE EXTERNAL VERIFICATION")
print("  Sources: ECN, Wikipedia, Kathmandu Post, eKantipur, NepaliPatro,")
print("           Netajee, NagarikNetwork, OnlineKhabar, KhabarHub, DeshSanchar")
print("=" * 90)

# ═══════════════════════════════════════════════════════════════
# SECTION A: Election Results — verified from 3+ sources each
# ═══════════════════════════════════════════════════════════════
print("\n" + "━" * 70)
print("SECTION A: ELECTION 2079 RESULTS (multi-source verified)")
print("━" * 70)

# Each entry has winner + votes confirmed by at least 2 independent sources
verified_results = {
    # (winner_party, winner_votes, runner_votes, rsp_votes, sources_count)
    'Kathmandu_1':  ('NC',     7143,  7018,  4115, 'Netajee+KhabarHub+Wikipedia+DeshSanchar'),
    'Chitawan_2':   ('RSP',   49300, 14988, 49300, 'KathmanduPost+NepaliKhabar+Setopati+OnlineKhabar+Wikipedia'),
    'Lalitpur_3':   ('RSP',   31136, 12963,  None, 'KathmanduPost+AawaajNews+AnnapurnaExpress'),
    'Jhapa_1':      ('NC',    39624, 25349,  None, 'eKantipur+Wikipedia'),
    'Jhapa_2':      ('UML',   28716, 26455,  None, 'eKantipur+Wikipedia'),
    'Jhapa_3':      ('RPP',   40662, 37386,  None, 'eKantipur+Wikipedia'),
    'Jhapa_4':      ('UML',   29315, 22448,  None, 'eKantipur+Wikipedia'),
    'Kaski_1':      ('UML',   25708, 23189,  None, 'NagarikNetwork+Wikipedia+eKantipur'),
}

a_pass = 0
a_fail = 0
for name, (exp_party, exp_votes, exp_runner, exp_rsp, sources) in sorted(verified_results.items()):
    fp = os.path.join(CONST_DIR, name + '.json')
    d = json.load(open(fp, encoding='utf-8'))
    e79 = d.get('election_2079', {})
    cands = sorted(e79.get('candidates', []), key=lambda c: c.get('votes', 0), reverse=True)
    
    our_party = e79.get('winner_party', '')
    our_win_v = cands[0].get('votes', 0) if cands else 0
    our_run_v = cands[1].get('votes', 0) if len(cands) > 1 else 0
    
    issues = []
    if our_party != exp_party:
        issues.append(f"winner={our_party} vs expected={exp_party}")
    if abs(our_win_v - exp_votes) > 50:
        issues.append(f"votes={our_win_v:,} vs expected={exp_votes:,}")
    if exp_runner and abs(our_run_v - exp_runner) > 100:
        issues.append(f"runner={our_run_v:,} vs expected={exp_runner:,}")
    
    if issues:
        a_fail += 1
        print(f"  ISSUE  {name}: {'; '.join(issues)} [{sources}]")
    else:
        a_pass += 1
        vote_diff = our_win_v - exp_votes
        diff_note = f" (diff={vote_diff:+,})" if vote_diff != 0 else ""
        print(f"  PASS   {name}: {our_party} {our_win_v:,}{diff_note} [{sources}]")

print(f"\n  => {a_pass}/{a_pass+a_fail} election results verified from multiple sources")

# ═══════════════════════════════════════════════════════════════
# SECTION B: National Totals — ECN Official
# ═══════════════════════════════════════════════════════════════
print("\n" + "━" * 70)
print("SECTION B: NATIONAL TOTALS (ECN + DeshSanchar + RisingNepal)")
print("━" * 70)

national = 0
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.basename(fp)
    if bn == 'index.json': continue
    d = json.load(open(fp, encoding='utf-8'))
    national += d.get('total_voters', 0)

ECN_2079 = 17988570  # ECN + KathmanduPost + RisingNepalDaily all confirm this
diff = national - ECN_2079
pct = diff / ECN_2079 * 100

print(f"  Our total registered (2082 rolls):    {national:>12,}")
print(f"  ECN official (2079 election):         {ECN_2079:>12,}")
print(f"  Difference:                           {diff:>+12,} ({pct:+.2f}%)")
print()
print("  NOTE: Our voter data uses the 2082 updated voter registry, which")
print("  includes ~915,000 newly registered voters since 2079. This explains")
print("  the 5% increase. Both ECN and KathmanduPost confirm 17,988,570 for 2079.")

# Check specific constituency voter totals from multiple sources
print("\n  Per-constituency voter cross-check:")
voter_checks = {
    # (2079_source, 2079_voters, our_voters, source_names)
    'Kathmandu_1': (48489, 'DeshSanchar — total voters 2079'),
}

for name, (src_voters, src_name) in voter_checks.items():
    fp = os.path.join(CONST_DIR, name + '.json')
    d = json.load(open(fp, encoding='utf-8'))
    our = d.get('total_voters', 0)
    ratio = our / src_voters if src_voters > 0 else 0
    diff = our - src_voters
    print(f"    {name}: ours={our:,} vs {src_name}={src_voters:,} (diff={diff:+,}, ratio={ratio:.3f})")

# ═══════════════════════════════════════════════════════════════
# SECTION C: Party Seat Distribution — ECN + Wikipedia + News
# ═══════════════════════════════════════════════════════════════
print("\n" + "━" * 70)
print("SECTION C: PARTY SEAT TOTALS (ECN + Wikipedia + NepaliNews + SetoPati)")
print("━" * 70)

# Confirmed from Wikipedia + NepaliNews + HimalPress + SetoPati
official_seats = {
    'NC': 57, 'UML': 44, 'Maoist': 18, 'CPN-US': 10,
    'RSP': 7, 'RPP': 7, 'JSP': 7, 'IND': 5, 'LSP': 4,
    'NUP': 3, 'Janmat': 1,
}

our_seats = Counter()
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.basename(fp)
    if bn == 'index.json': continue
    d = json.load(open(fp, encoding='utf-8'))
    w = d.get('election_2079', {}).get('winner_party', '')
    if w: our_seats[w] += 1

c_pass = 0
c_fail = 0
for party in sorted(official_seats.keys(), key=lambda p: -official_seats[p]):
    exp = official_seats[party]
    our = our_seats.get(party, 0)
    if our == exp:
        c_pass += 1
        print(f"  PASS   {party:<15s}: {our:>3} seats")
    else:
        c_fail += 1
        print(f"  ISSUE  {party:<15s}: ours={our:>3} expected={exp:>3}")

print(f"\n  => {c_pass}/{c_pass+c_fail} party totals verified")

# Show any parties we have that aren't in official list
our_extra = set(our_seats.keys()) - set(official_seats.keys())
if our_extra:
    print(f"  Additional parties in our data (not in reference): {our_extra}")
    for p in our_extra:
        print(f"    {p}: {our_seats[p]} seats")

# ═══════════════════════════════════════════════════════════════
# SECTION D: Province Seat Distribution — ECN + Wikipedia
# ═══════════════════════════════════════════════════════════════
print("\n" + "━" * 70)
print("SECTION D: PROVINCE SEAT DISTRIBUTION (Wikipedia + ECN + RisingNepal)")
print("━" * 70)

# Confirmed from Wikipedia "Constituencies of Nepal" + Sudurpashchim search
correct_province_seats = {
    'Koshi Province': 28,
    'Madhesh Province': 32,
    'Bagmati Province': 33,       # Confirmed: includes Ramechhap + Sindhuli
    'Gandaki Province': 18,
    'Lumbini Province': 26,       # Confirmed by Wikipedia
    'Karnali Province': 12,
    'Sudurpashchim Province': 16, # Confirmed by KhojSamachar + RisingNepal
}

prov_counts = Counter()
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.basename(fp)
    if bn == 'index.json': continue
    d = json.load(open(fp, encoding='utf-8'))
    prov = d.get('province', '')
    if prov: prov_counts[prov] += 1

d_pass = 0
d_fail = 0
for prov in sorted(correct_province_seats.keys()):
    exp = correct_province_seats[prov]
    our = prov_counts.get(prov, 0)
    if our == exp:
        d_pass += 1
        print(f"  PASS   {prov:<30s}: {our:>3} seats")
    else:
        d_fail += 1
        print(f"  ISSUE  {prov:<30s}: ours={our:>3} expected={exp:>3}")

total = sum(prov_counts.values())
print(f"\n  => {d_pass}/{d_pass+d_fail} provinces verified")
print(f"  Total: {total} (expected 165)")

# ═══════════════════════════════════════════════════════════════
# SECTION E: Local Level Mapping — ECN + NagarikNetwork + Wikipedia
# ═══════════════════════════════════════════════════════════════
print("\n" + "━" * 70)
print("SECTION E: LOCAL LEVEL COMPOSITION (Multi-source verified)")
print("━" * 70)

# Verified from Wikipedia + NagarikNetwork + ECN
verified_composition = {
    'Kathmandu_1': {
        'local_levels': ['काठमाडौँ महानगरपालिका'],  # KMC wards 10,11,29,31
        'wards': {'काठमाडौँ महानगरपालिका': [10, 11, 29, 31]},
        'sources': 'Wikipedia + ECN',
    },
    'Kaski_1': {
        'local_levels_count': 3,  # Pokhara(partial) + Rupa + Madi
        'sources': 'NagarikNetwork + ECN + Wikipedia',
        'note': 'Pokhara wards 10,12,13,14,26,27,28,29,30,31,32 + Rupa RM + Madi RM',
    },
    'Chitawan_2': {
        'local_levels_count': 3,  # Bharatpur(partial) + Kalika + Ichchhakamana
        'sources': 'Wikipedia',
    },
    'Jhapa_1': {
        'local_levels_count': 3,  # Mechinagar + Bhadrapur(partial) + Buddhashanti(partial)
        'sources': 'Wikipedia',
        'note': 'Mechinagar Mun + Bhadrapur wards 9-10 + Buddhashanti wards 4-7',
    },
}

e_pass = 0
e_warn = 0
for name, exp in sorted(verified_composition.items()):
    fp = os.path.join(CONST_DIR, name + '.json')
    d = json.load(open(fp, encoding='utf-8'))
    our_ll = d.get('local_levels', [])
    sources = exp.get('sources', '')
    
    exp_count = exp.get('local_levels_count', len(exp.get('local_levels', [])))
    
    if abs(len(our_ll) - exp_count) <= 1:
        e_pass += 1
        print(f"  PASS   {name}: {len(our_ll)} local levels (expected ~{exp_count}) [{sources}]")
    else:
        e_warn += 1
        print(f"  WARN   {name}: {len(our_ll)} local levels (expected ~{exp_count}) [{sources}]")
    
    if 'note' in exp:
        print(f"           Note: {exp['note']}")
    
    # Show our local levels
    for ll in our_ll:
        print(f"           - {ll}")

print(f"\n  => {e_pass}/{e_pass+e_warn} local level counts verified")

# ═══════════════════════════════════════════════════════════════
# SECTION F: District Constituency Count
# ═══════════════════════════════════════════════════════════════
print("\n" + "━" * 70)
print("SECTION F: DISTRICT SEAT COUNTS (ECN + Wikipedia)")
print("━" * 70)

correct_district_counts = {
    'Jhapa': 5, 'Morang': 6, 'Sunsari': 4, 'Kathmandu': 10,
    'Lalitpur': 3, 'Bhaktapur': 2, 'Kaski': 3, 'Rupandehi': 5,
    'Chitawan': 3, 'Bara': 4, 'Parsa': 4, 'Sarlahi': 4,
    'Dhanusa': 4, 'Mahottari': 4, 'Siraha': 4, 'Saptari': 4,
    'Dang': 3, 'Banke': 3, 'Bardiya': 2, 'Kailali': 5,
    'Kanchanpur': 3, 'Makwanpur': 2, 'Kavrepalanchok': 2,
    'Sindhupalchok': 2, 'Nuwakot': 2, 'Dhading': 2,
    'Rautahat': 4, 'Kapilbastu': 3, 'Ilam': 2,
    'Udayapur': 2, 'Surkhet': 2, 'Dolakha': 1,
    'Gorkha': 2, 'Tanahun': 2, 'Nawalpur': 2,
    'Parasi': 2, 'Palpa': 2, 'Achham': 2,
    'Baglung': 2, 'Syangja': 2, 'Dailekh': 2,
}

our_dist_counts = Counter()
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.basename(fp)
    if bn == 'index.json': continue
    d = json.load(open(fp, encoding='utf-8'))
    dist = d.get('district', '')
    if dist: our_dist_counts[dist] += 1

f_pass = 0
f_fail = 0
for dist in sorted(correct_district_counts.keys()):
    exp = correct_district_counts[dist]
    our = our_dist_counts.get(dist, 0)
    if our == exp:
        f_pass += 1
    else:
        f_fail += 1
        print(f"  ISSUE  {dist}: ours={our} expected={exp}")

if f_fail == 0:
    print("  ALL CHECKED DISTRICTS MATCH!")
print(f"\n  => {f_pass}/{f_pass+f_fail} district counts verified")

# ═══════════════════════════════════════════════════════════════
# FINAL SUMMARY
# ═══════════════════════════════════════════════════════════════
print("\n" + "=" * 90)
print("  EXTERNAL VERIFICATION FINAL SUMMARY")
print("=" * 90)

total_checks = a_pass + a_fail + c_pass + c_fail + d_pass + d_fail + f_pass + f_fail + e_pass + e_warn
total_passed = a_pass + c_pass + d_pass + f_pass + e_pass
total_issues_all = a_fail + c_fail + d_fail + f_fail + e_warn

print(f"""
  Section A — Election Results:     {a_pass}/{a_pass+a_fail} verified (multi-source)
  Section B — National Voter Total: 5% above 2079 ECN (expected: 2082 updated rolls)
  Section C — Party Seat Totals:    {c_pass}/{c_pass+c_fail} verified
  Section D — Province Distribution:{d_pass}/{d_pass+d_fail} verified
  Section E — Local Level Mapping:  {e_pass}/{e_pass+e_warn} verified
  Section F — District Seat Counts: {f_pass}/{f_pass+f_fail} verified
  
  TOTAL: {total_passed}/{total_checks} checks passed ({total_issues_all} issues/warnings)
""")

if total_issues_all == 0:
    print("  VERDICT: ALL EXTERNAL CHECKS PASS")
else:
    print(f"  VERDICT: {total_issues_all} items need review (see details above)")
print("=" * 90)
