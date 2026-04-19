"""Check capture rate consistency for Rautahat_4."""
import json, os

fp = r'c:\Users\Man In Black\Downloads\folder\Swing-Voter-Analysis\website\data\constituencies\Rautahat_4.json'
d = json.load(open(fp, encoding='utf-8'))

ptv = d.get('path_to_victory', {})
print("=== Path to Victory (JSON) ===")
for k, v in ptv.items():
    print(f"  {k}: {v}")

total = d.get('total_voters', 0)
swing = sum(s.get('swing_voters', 0) for s in d.get('polling_stations', []) if isinstance(s, dict))
first_time = sum(s.get('first_time', 0) for s in d.get('polling_stations', []) if isinstance(s, dict))
rsp_members = d.get('rsp_members', {})
if isinstance(rsp_members, dict) and 'total' in rsp_members:
    rsp_total = rsp_members['total']
else:
    rsp_total = sum(v for v in rsp_members.values() if isinstance(v, (int, float))) if rsp_members else 0

print(f"\ntotal_voters: {total}")
print(f"swing_voters (station sum): {swing}")
print(f"first_time (station sum): {first_time}")
print(f"rsp_members: {rsp_total}")

# What the JS slider computes at 65% turnout
turnout_pct = 65
enp = ptv.get('effective_candidates', 0) or 4
rsp_base = ptv.get('rsp_base', 0)
swing_pool = swing + first_time

est_turnout = round(total * turnout_pct / 100)
win_target = round(est_turnout / (enp + 1))
needed = max(0, win_target - rsp_base)
cap_rate_slider = round(needed / swing_pool * 100, 1) if swing_pool > 0 else 0

print(f"\n=== Slider @ 65% turnout ===")
print(f"  ENP: {enp}")
print(f"  est_turnout: {est_turnout}")
print(f"  win_target: {win_target}")
print(f"  rsp_base: {rsp_base}")
print(f"  swing_pool: {swing_pool}")
print(f"  needed: {needed}")
print(f"  capture_rate (slider): {cap_rate_slider}%")

# What the header badge shows
print(f"\n=== Header badge ===")
print(f"  capture_rate (JSON): {ptv.get('required_capture_rate', 0)}%")
print(f"  difficulty: {ptv.get('difficulty', '')}")
