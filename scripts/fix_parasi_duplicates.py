#!/usr/bin/env python3
import json
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')

def fix_duplicates(filename):
    filepath = os.path.join(CONST_DIR, filename)
    with open(filepath, 'r', encoding='utf-8') as f:
        d = json.load(f)

    # Dedup candidates
    e79 = d['election_2079']
    cands = e79['candidates']
    
    unique_names = set()
    new_cands = []
    
    for c in cands:
        name = c['name']
        if name not in unique_names:
            unique_names.add(name)
            new_cands.append(c)
            
    # Sort them by vote count descending
    new_cands.sort(key=lambda x: x.get('votes', 0), reverse=True)
    
    # Reassign ranks
    for i, c in enumerate(new_cands):
        c['rank'] = i + 1
        
    e79['candidates'] = new_cands
    e79['total_candidates'] = len(new_cands)
    
    # Recalculate valid votes
    e79['total_valid_votes'] = sum(c.get('votes', 0) for c in new_cands)
    
    # Reassign winner & runner-up
    if len(new_cands) >= 1:
        e79['winner_name'] = new_cands[0]['name']
        e79['winner_votes'] = new_cands[0]['votes']
        e79['winner_party'] = new_cands[0]['party_abbrev']
        e79['winner_party_np'] = new_cands[0]['party']
        
    if len(new_cands) >= 2:
        e79['runner_up_name'] = new_cands[1]['name']
        e79['runner_up_votes'] = new_cands[1]['votes']
        e79['runner_up_party'] = new_cands[1]['party_abbrev']
        e79['runner_up_party_np'] = new_cands[1]['party']
        
        diff = e79['winner_votes'] - e79['runner_up_votes']
        e79['margin_absolute'] = diff
        e79['margin_pct'] = round((diff / e79['total_valid_votes']) * 100, 2)
        
    # Find RSP
    rsp_cand = next((c for c in new_cands if c['party_abbrev'] == 'RSP'), None)
    if rsp_cand:
        e79['rsp_candidate'] = rsp_cand['name']
        e79['rsp_votes'] = rsp_cand['votes']
        e79['rsp_rank'] = rsp_cand['rank']
        e79['rsp_vote_share'] = round((rsp_cand['votes'] / e79['total_valid_votes']) * 100, 2)
        
        gap = e79['winner_votes'] - rsp_cand['votes']
        e79['gap_to_winner_abs'] = gap
        e79['gap_to_winner_pct'] = round((gap / e79['total_valid_votes']) * 100, 2)

    # Recalculate ENP
    shares = [c['votes']/e79['total_valid_votes'] for c in new_cands if c['votes']>0]
    enp = round(1 / sum([s**2 for s in shares]), 1)
    
    # Fixed Path to Victory
    ptv = d['path_to_victory']
    turnout_rate = round(e79['total_valid_votes'] / d['total_voters'], 2)
    estimated_turnout = int(d['total_voters'] * 0.65) # Use 65% as standard baseline
    win_target = int(estimated_turnout / (enp + 1))
    
    # Floor to 85% of previous winner
    prev_winner_floor = int(e79['winner_votes'] * 0.85)
    win_target = max(win_target, prev_winner_floor)
    
    ptv['enp'] = enp
    ptv['turnout_rate'] = turnout_rate
    ptv['estimated_turnout'] = estimated_turnout
    ptv['win_target'] = win_target
    ptv['votes_needed'] = max(0, win_target - ptv['rsp_base_votes'])
    
    if ptv['swing_pool'] > 0:
        cr = (ptv['votes_needed'] / ptv['swing_pool']) * 100
        ptv['required_capture_rate'] = round(cr, 1)

    print(f"Fixed {filename}. New ENP: {enp}, Valid Votes: {e79['total_valid_votes']}, True Turnout: {turnout_rate*100}%")
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(d, f, indent=2, ensure_ascii=False)

fix_duplicates('Parasi_1.json')
fix_duplicates('Parasi_2.json')
