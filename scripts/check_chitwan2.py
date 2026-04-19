import json
d = json.load(open(r'..\website\data\constituencies\Chitwan_2.json', encoding='utf-8'))
e79 = d.get('election_2079', {})
ptv = d.get('path_to_victory', {})
cands = e79.get('candidates', [])
total_valid = e79.get('total_valid_votes', 0)

print(f"=== Chitwan-2 FPTP 2079 ===")
print(f"Total Valid Votes: {total_valid:,}")
print(f"Winner: {e79.get('winner_party','')} - {e79.get('winner_name','')} ({e79.get('winner_votes',0):,})")
print(f"Runner-Up: {e79.get('runner_up_party','')} ({e79.get('runner_up_votes',0):,})")
print(f"RSP: #{e79.get('rsp_rank',0)} ({e79.get('rsp_votes',0):,})")
print(f"ENP from JSON: {ptv.get('enp', 0)}")
print()

# Calculate ENP manually
print(f"=== ENP Calculation ===")
hhi = 0
for c in cands:
    votes = c.get('votes', 0)
    if votes > 0 and total_valid > 0:
        share = votes / total_valid
        hhi += share ** 2
        print(f"  {c.get('name',''):25s} {c.get('party_abbrev', c.get('party','')[:12]):10s} {votes:>8,}  share={share:.4f}  sq={share**2:.6f}")

print(f"\n  HHI = {hhi:.6f}")
if hhi > 0:
    enp = 1 / hhi
    print(f"  ENP = 1/HHI = {enp:.2f}")
    print(f"  ENP (rounded to 1dp) = {round(enp, 1)}")
