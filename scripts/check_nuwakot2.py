import json
d = json.load(open(r'website\data\constituencies\Nuwakot_2.json', encoding='utf-8'))
ptv = d.get('path_to_victory', {})
e79 = d.get('election_2079', {})

print(f"=== Nuwakot-2 ===")
print(f"Total Voters:    {d.get('total_voters',0):,}")
print(f"Swing Voters:    {d.get('swing_voters',0):,}")
print(f"First-Time:      {d.get('first_time_voters',0):,}")
print()
print(f"=== FPTP 2079 ===")
print(f"Winner:          {e79.get('winner_party','')} - {e79.get('winner_name','')} ({e79.get('winner_votes',0):,})")
print(f"Runner-Up:       {e79.get('runner_up_party','')} - {e79.get('runner_up_name','')} ({e79.get('runner_up_votes',0):,})")
print(f"RSP:             {e79.get('rsp_candidate','')} #{e79.get('rsp_rank',0)} ({e79.get('rsp_votes',0):,})")
print(f"Total Valid:     {e79.get('total_valid_votes',0):,}")
print(f"Candidates:      {e79.get('total_candidates',0)}")

# Show all candidates
for c in e79.get('candidates', [])[:8]:
    print(f"  {c.get('name',''):25s} {c.get('party_abbrev', c.get('party','')[:12]):12s} {c.get('votes',0):>8,}")

print()
print(f"=== Path to Victory ===")
print(f"Win Target:      {ptv.get('win_target',0):,}")
print(f"RSP Base:        {ptv.get('rsp_base_votes',0):,}")
print(f"Votes Needed:    {ptv.get('votes_needed',0):,}")
print(f"Capture Rate:    {ptv.get('required_capture_rate',0)}%")
print(f"Swing Pool:      {ptv.get('swing_pool',0):,}")
print(f"ENP:             {ptv.get('enp',0):.1f}")
print(f"Est Turnout:     {ptv.get('estimated_turnout',0):,}")
print(f"Turnout Rate:    {ptv.get('turnout_rate',0):.0%}")
print(f"Difficulty:      {ptv.get('difficulty','')}")
print()
print(f"=== Win Target Breakdown ===")
winner_v = e79.get('winner_votes', 0)
enp = ptv.get('enp', 3.0)
est_turnout = ptv.get('estimated_turnout', 0)
opt_a = round(winner_v * 0.85) if winner_v else 0
opt_b = round(est_turnout / (enp + 1)) if enp else 0
print(f"85% of winner ({winner_v:,}):  {opt_a:,}")
print(f"Turnout/ENP ({est_turnout:,}/{enp+1:.1f}): {opt_b:,}")
print(f"Win Target = max({opt_a:,}, {opt_b:,}) = {max(opt_a, opt_b):,}")
print()
if winner_v:
    pct_of_valid = winner_v / e79.get('total_valid_votes',1) * 100
    print(f"Winner got {pct_of_valid:.1f}% of valid votes")
    print(f"Win target is {ptv.get('win_target',0)/e79.get('total_valid_votes',1)*100:.1f}% of valid votes")
