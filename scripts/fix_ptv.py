"""Recalculate PTV using ENP-adjusted formula to match slider, and include first_time in swing_pool."""
import json, os, glob

CONST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'website', 'data', 'constituencies')

updated = 0
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    d = json.load(open(fp, encoding='utf-8'))
    
    tv = d.get('total_voters', 0)
    if tv == 0: continue
    
    # Sum swing & first_time from stations
    stations = d.get('polling_stations', [])
    swing = sum(s.get('swing_voters', 0) for s in stations if isinstance(s, dict))
    first_time = sum(s.get('first_time', 0) for s in stations if isinstance(s, dict))
    
    e79 = d.get('election_2079', {})
    rsp_votes = e79.get('rsp_votes', 0) or 0
    rsp_share = e79.get('rsp_vote_share', 0) or 0
    total_candidates = e79.get('total_candidates', 5)
    
    # Effective Number of Parties (ENP) from 2079 results
    # Use winner_votes / total_valid to estimate
    total_valid = e79.get('total_valid_votes', 0) or 0
    if total_valid > 0 and e79.get('candidates'):
        # Calculate HHI from candidate vote shares
        cands = e79.get('candidates', [])
        shares = [(c.get('votes', 0) / total_valid) for c in cands if c.get('votes', 0) > 0]
        hhi = sum(s**2 for s in shares)
        enp = round(1 / hhi, 4) if hhi > 0 else total_candidates
    else:
        enp = max(3, total_candidates or 5)
    
    # UNIFIED formula (same as slider)
    turnout_rate = 0.65
    estimated_turnout = round(tv * turnout_rate)
    win_target = round(estimated_turnout / (enp + 1))
    rsp_base = rsp_votes
    swing_pool = swing + first_time  # include first_time
    if swing_pool == 0:
        swing_pool = max(1, tv - rsp_base)
    
    votes_needed = max(0, win_target - rsp_base)
    capture_rate = round(votes_needed / swing_pool * 100, 1) if swing_pool > 0 else 0
    
    if capture_rate <= 15:
        difficulty = 'leaning_rsp'
    elif capture_rate <= 25:
        difficulty = 'competitive'
    elif capture_rate <= 40:
        difficulty = 'challenging'
    else:
        difficulty = 'uphill'
    
    d['path_to_victory'] = {
        'total_voters': tv,
        'estimated_turnout': estimated_turnout,
        'turnout_rate': turnout_rate,
        'win_target': win_target,
        'rsp_base_votes': rsp_base,
        'swing_pool': swing_pool,
        'votes_needed': votes_needed,
        'required_capture_rate': capture_rate,
        'difficulty': difficulty,
        'enp': enp,
        'rsp_2079_votes': rsp_votes,
        'rsp_2079_share': rsp_share,
    }
    
    with open(fp, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    updated += 1

print(f"Updated: {updated}/165")

# Show sample
for fn in ['Rautahat_4.json', 'Kathmandu_1.json']:
    fp = os.path.join(CONST_DIR, fn)
    if not os.path.exists(fp): continue
    d = json.load(open(fp, encoding='utf-8'))
    ptv = d['path_to_victory']
    print(f"\n{fn}:")
    print(f"  total={ptv['total_voters']:,}, turnout={ptv['estimated_turnout']:,}")
    print(f"  ENP={ptv['enp']:.2f}, win_target={ptv['win_target']:,}")
    print(f"  rsp_base={ptv['rsp_base_votes']:,}, swing_pool={ptv['swing_pool']:,}")
    print(f"  needed={ptv['votes_needed']:,}, capture_rate={ptv['required_capture_rate']}%")
    print(f"  difficulty={ptv['difficulty']}")
