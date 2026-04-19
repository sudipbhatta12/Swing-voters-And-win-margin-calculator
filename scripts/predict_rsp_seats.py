#!/usr/bin/env python3
"""
RSP 2082 Seat Prediction Analysis
==================================
Factors in:
  1. Gen Z revolution — first-time/young voters (18-25) skewing RSP
  2. UML downfall — disillusioned UML voters switching
  3. Rise of Rabi Lamichhane & Balen Shah — anti-establishment wave

Uses actual 2079 data as base, does NOT modify any files.
"""
import json, glob, os, sys
from collections import defaultdict

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR  = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')

# ── Province seat distribution for PR ──────────────────────────────────
# Total PR seats = 110 (Nepal)
PROVINCE_PR_SEATS = {
    'Koshi Province': 17,
    'Madhesh Province': 22,
    'Bagmati Province': 22,
    'Gandaki Province': 10,
    'Lumbini Province': 17,
    'Karnali Province': 7,
    'Sudurpashchim Province': 15,
}

# ── UML identifiers ───────────────────────────────────────────────────
UML_ABBREVS = {'UML', 'CPN-UML', 'CPN(UML)', 'CPNUML'}
UML_KEYWORDS = ['एमाले', 'UML']
NC_ABBREVS = {'NC', 'INC'}
NC_KEYWORDS = ['काँग्रेस', 'कांग्रेस', 'Congress']
MAOIST_ABBREVS = {'CPN-MC', 'CPNMC', 'CPN(MC)', 'CPN-M', 'CPMM'}
MAOIST_KEYWORDS = ['माओवादी', 'Maoist']
RSP_ABBREVS = {'RSP'}

# Urban districts (Rabi/Balen effect stronger)
URBAN_DISTRICTS = {
    'Kathmandu', 'Lalitpur', 'Bhaktapur',
    'Kaski', 'Chitawan', 'Morang', 'Sunsari',
    'Jhapa', 'Rupandehi', 'Parsa', 'Makwanpur',
    'Bara', 'Banke', 'Kailali',
}


def is_party(candidate, abbrevs, keywords):
    """Check if candidate belongs to a party group."""
    pa = (candidate.get('party_abbrev', '') or '').upper().strip()
    pn = candidate.get('party', '') or ''
    if pa in {a.upper() for a in abbrevs}:
        return True
    for kw in keywords:
        if kw in pn:
            return True
    return False


def load_all():
    """Load all constituency JSONs."""
    files = sorted(glob.glob(os.path.join(CONST_DIR, '*.json')))
    data = []
    for fp in files:
        bn = os.path.splitext(os.path.basename(fp))[0]
        if bn == 'index':
            continue
        with open(fp, encoding='utf-8') as f:
            d = json.load(f)
        d['_filename'] = bn
        data.append(d)
    return data


def predict_fptp(constituencies):
    """
    Predict FPTP outcomes with political adjustments.
    
    Model:
    ------
    RSP_projected = RSP_2079_base
                  + (Gen Z capture: 65% of first-time voters)
                  + (UML bleed: 30% of UML 2079 votes switch to RSP)
                  + (Anti-establishment wave: 12% of NC + Maoist votes)
                  + (Balen/Rabi urban boost: extra 8% in urban areas)
    
    Win condition: RSP_projected > all other adjusted competitors
    """
    results = []
    
    for d in constituencies:
        bn = d['_filename']
        district = d.get('district', '')
        const_num = d.get('constituency', '')
        province = d.get('province', '')
        name = f"{district}-{const_num}"
        
        e79 = d.get('election_2079', {})
        ptv = d.get('path_to_victory', {})
        candidates = e79.get('candidates', [])
        total_voters = d.get('total_voters', 0)
        first_time = d.get('first_time_voters', 0)
        swing = d.get('swing_voters', 0)
        total_valid = e79.get('total_valid_votes', 0)
        
        is_urban = district in URBAN_DISTRICTS
        
        # ── Extract 2079 party votes ──
        rsp_votes_2079 = 0
        uml_votes_2079 = 0
        nc_votes_2079 = 0
        maoist_votes_2079 = 0
        winner_votes_2079 = 0
        winner_party = e79.get('winner_party', '')
        other_votes_2079 = 0
        
        party_votes = {}  # party_abbrev -> votes
        
        for c in candidates:
            votes = c.get('votes', 0) or 0
            pa = (c.get('party_abbrev', '') or '').strip()
            
            if is_party(c, RSP_ABBREVS, ['स्वतन्त्र पार्टी', 'RSP']):
                rsp_votes_2079 += votes
            elif is_party(c, UML_ABBREVS, UML_KEYWORDS):
                uml_votes_2079 += votes
            elif is_party(c, NC_ABBREVS, NC_KEYWORDS):
                nc_votes_2079 += votes
            elif is_party(c, MAOIST_ABBREVS, MAOIST_KEYWORDS):
                maoist_votes_2079 += votes
            else:
                other_votes_2079 += votes
            
            if pa:
                party_votes[pa] = party_votes.get(pa, 0) + votes
        
        winner_votes_2079 = e79.get('winner_votes', 0) or 0
        
        # ── Estimated turnout for 2082 ──
        # Higher turnout expected due to excitement
        turnout_2082 = round(total_voters * 0.72)  # ~72% turnout (up from ~65%)
        turnout_boost = turnout_2082 - total_valid if total_valid > 0 else 0
        
        # ── ADJUSTMENT 1: Gen Z Revolution ──
        # 65% of first-time voters go RSP (young, anti-establishment)
        gen_z_rsp = round(first_time * 0.65)
        
        # ── ADJUSTMENT 2: UML Collapse ──
        # UML loses ~30% of its 2079 voters → RSP captures them
        uml_bleed_to_rsp = round(uml_votes_2079 * 0.30)
        uml_remaining = uml_votes_2079 - round(uml_votes_2079 * 0.45)  # UML loses 45% total
        
        # ── ADJUSTMENT 3: Anti-establishment wave ──
        # NC loses ~12% of voters to RSP, Maoists lose ~15%
        nc_bleed_to_rsp = round(nc_votes_2079 * 0.12)
        maoist_bleed_to_rsp = round(maoist_votes_2079 * 0.15)
        nc_remaining = nc_votes_2079 - round(nc_votes_2079 * 0.15)
        maoist_remaining = maoist_votes_2079 - round(maoist_votes_2079 * 0.20)
        
        # ── ADJUSTMENT 4: Urban Rabi/Balen boost ──
        urban_boost = 0
        if is_urban:
            # Extra 8% of total valid votes swing RSP in urban areas
            urban_boost = round(total_valid * 0.08) if total_valid > 0 else 0
        
        # ── ADJUSTMENT 5: New voter turnout boost ──
        # Extra turnout mostly benefits RSP (enthusiasm)
        turnout_rsp_share = round(max(0, turnout_boost) * 0.55)
        
        # ── Calculate RSP projected ──
        rsp_projected = (
            rsp_votes_2079
            + gen_z_rsp
            + uml_bleed_to_rsp
            + nc_bleed_to_rsp
            + maoist_bleed_to_rsp
            + urban_boost
            + turnout_rsp_share
        )
        
        # ── Calculate competitors projected ──
        # NC projected
        nc_projected = nc_remaining + round(max(0, turnout_boost) * 0.15)
        
        # UML projected
        uml_projected = uml_remaining + round(max(0, turnout_boost) * 0.10)
        
        # Maoist projected
        maoist_projected = maoist_remaining + round(max(0, turnout_boost) * 0.08)
        
        # Others projected (independent + small parties)
        others_projected = other_votes_2079 + round(max(0, turnout_boost) * 0.12)
        
        # ── Determine winner ──
        all_projected = {
            'RSP': rsp_projected,
            'NC': nc_projected,
            'UML': uml_projected,
            'Maoist': maoist_projected,
            'Others': others_projected,
        }
        
        projected_winner = max(all_projected, key=all_projected.get)
        projected_winner_votes = all_projected[projected_winner]
        sorted_parties = sorted(all_projected.items(), key=lambda x: x[1], reverse=True)
        runner_up = sorted_parties[1] if len(sorted_parties) > 1 else ('—', 0)
        margin = projected_winner_votes - runner_up[1]
        
        rsp_win = projected_winner == 'RSP'
        
        # Confidence level
        if rsp_win:
            margin_pct = round(margin / turnout_2082 * 100, 1) if turnout_2082 > 0 else 0
            if margin_pct > 10:
                confidence = 'STRONG'
            elif margin_pct > 5:
                confidence = 'LIKELY'
            elif margin_pct > 2:
                confidence = 'LEAN'
            else:
                confidence = 'TOSS-UP'
        else:
            margin_pct = round((rsp_projected - projected_winner_votes) / turnout_2082 * 100, 1) if turnout_2082 > 0 else 0
            confidence = '—'
        
        results.append({
            'name': name,
            'filename': bn,
            'province': province,
            'district': district,
            'is_urban': is_urban,
            'total_voters': total_voters,
            'turnout_2082': turnout_2082,
            'rsp_2079': rsp_votes_2079,
            'uml_2079': uml_votes_2079,
            'nc_2079': nc_votes_2079,
            'maoist_2079': maoist_votes_2079,
            'first_time': first_time,
            'gen_z_rsp': gen_z_rsp,
            'uml_bleed': uml_bleed_to_rsp,
            'nc_bleed': nc_bleed_to_rsp,
            'maoist_bleed': maoist_bleed_to_rsp,
            'urban_boost': urban_boost,
            'rsp_projected': rsp_projected,
            'nc_projected': nc_projected,
            'uml_projected': uml_projected,
            'maoist_projected': maoist_projected,
            'others_projected': others_projected,
            'projected_winner': projected_winner,
            'projected_winner_votes': projected_winner_votes,
            'runner_up': runner_up[0],
            'runner_up_votes': runner_up[1],
            'margin': margin,
            'margin_pct': abs(margin_pct),
            'rsp_win': rsp_win,
            'confidence': confidence,
            'winner_2079': e79.get('winner_party', '—'),
            'rsp_share_2079': e79.get('rsp_vote_share', 0),
        })
    
    return results


def predict_pr(constituencies):
    """
    Predict PR seat allocation per province.
    
    RSP 2079 PR national share was ~10.5%.
    With adjustments:
      - Gen Z boost: +5-6%
      - UML collapse: +3-4%
      - Rabi/Balen wave: +2-3%
    Projected 2082 PR share: ~21-23%
    """
    province_pr_votes = defaultdict(lambda: defaultdict(int))
    province_total_pr = defaultdict(int)
    
    for d in constituencies:
        province = d.get('province', '')
        pr = d.get('election_2079_pr', {})
        pr_results = pr.get('party_results', [])
        
        for p in pr_results:
            pa = (p.get('party_abbrev', '') or '').strip()
            party_name = p.get('party', '') or p.get('party_np', '')
            votes = p.get('votes', 0) or 0
            
            # Categorize
            if pa.upper() in {a.upper() for a in RSP_ABBREVS} or 'RSP' in pa.upper():
                province_pr_votes[province]['RSP'] += votes
            elif pa.upper() in {a.upper() for a in UML_ABBREVS} or any(k in party_name for k in UML_KEYWORDS):
                province_pr_votes[province]['UML'] += votes
            elif pa.upper() in {a.upper() for a in NC_ABBREVS} or any(k in party_name for k in NC_KEYWORDS):
                province_pr_votes[province]['NC'] += votes
            elif pa.upper() in {a.upper() for a in MAOIST_ABBREVS} or any(k in party_name for k in MAOIST_KEYWORDS):
                province_pr_votes[province]['Maoist'] += votes
            else:
                province_pr_votes[province]['Others'] += votes
            
            province_total_pr[province] += votes
    
    pr_predictions = {}
    
    for province, seats in PROVINCE_PR_SEATS.items():
        votes = province_pr_votes.get(province, {})
        total = province_total_pr.get(province, 1)
        
        # 2079 shares
        rsp_2079_share = votes.get('RSP', 0) / total * 100 if total > 0 else 0
        uml_2079_share = votes.get('UML', 0) / total * 100 if total > 0 else 0
        nc_2079_share = votes.get('NC', 0) / total * 100 if total > 0 else 0
        maoist_2079_share = votes.get('Maoist', 0) / total * 100 if total > 0 else 0
        
        # 2082 projected shares with adjustments
        # Gen Z + Rabi/Balen wave adds ~10-12% to RSP
        # UML loses ~12-15% share, NC loses ~4%, Maoist loses ~3%
        rsp_adj = rsp_2079_share + 11.0  # Gen Z + wave
        uml_adj = max(5, uml_2079_share - 13.0)  # UML collapse
        nc_adj = max(8, nc_2079_share - 4.0)  # NC slight drop
        maoist_adj = max(4, maoist_2079_share - 3.0)  # Maoist slight drop
        others_adj = max(3, 100 - rsp_adj - uml_adj - nc_adj - maoist_adj)
        
        # Normalize to 100%
        total_adj = rsp_adj + uml_adj + nc_adj + maoist_adj + others_adj
        rsp_final = rsp_adj / total_adj * 100
        uml_final = uml_adj / total_adj * 100
        nc_final = nc_adj / total_adj * 100
        maoist_final = maoist_adj / total_adj * 100
        others_final = others_adj / total_adj * 100
        
        # Allocate seats (simplified proportional)
        rsp_seats = round(rsp_final / 100 * seats)
        uml_seats = round(uml_final / 100 * seats)
        nc_seats = round(nc_final / 100 * seats)
        maoist_seats = round(maoist_final / 100 * seats)
        others_seats = seats - rsp_seats - uml_seats - nc_seats - maoist_seats
        
        pr_predictions[province] = {
            'total_seats': seats,
            'rsp_2079_share': round(rsp_2079_share, 1),
            'rsp_2082_share': round(rsp_final, 1),
            'rsp_seats': rsp_seats,
            'nc_seats': nc_seats,
            'uml_seats': uml_seats,
            'maoist_seats': maoist_seats,
            'others_seats': others_seats,
        }
    
    return pr_predictions


# ══════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════
if __name__ == '__main__':
    import io
    OUTPUT_FILE = os.path.join(SCRIPT_DIR, '..', 'rsp_prediction_report.txt')
    _out = io.open(OUTPUT_FILE, 'w', encoding='utf-8')
    _real_print = print
    def print(*args, **kwargs):
        kwargs['file'] = _out
        _real_print(*args, **kwargs)
    
    constituencies = load_all()
    print(f'Loaded {len(constituencies)} constituencies\n')
    
    # ── FPTP Predictions ──
    fptp_results = predict_fptp(constituencies)
    
    rsp_wins = [r for r in fptp_results if r['rsp_win']]
    rsp_wins.sort(key=lambda r: r['margin'], reverse=True)
    
    print('=' * 100)
    print(f'  RSP FPTP SEAT PREDICTIONS — 2082')
    print(f'  Projected RSP FPTP wins: {len(rsp_wins)} / 165 seats')
    print('=' * 100)
    
    # By confidence
    strong = [r for r in rsp_wins if r['confidence'] == 'STRONG']
    likely = [r for r in rsp_wins if r['confidence'] == 'LIKELY']
    lean = [r for r in rsp_wins if r['confidence'] == 'LEAN']
    tossup = [r for r in rsp_wins if r['confidence'] == 'TOSS-UP']
    
    print(f'\n  STRONG ({len(strong)}) | LIKELY ({len(likely)}) | LEAN ({len(lean)}) | TOSS-UP ({len(tossup)})')
    print('-' * 100)
    
    for category, label in [(strong, 'STRONG WIN'), (likely, 'LIKELY WIN'), (lean, 'LEAN RSP'), (tossup, 'TOSS-UP')]:
        if not category:
            continue
        print(f'\n  ▏ {label} ({len(category)} seats)')
        print(f'  {"Constituency":<25} {"Province":<25} {"RSP 2079":>10} {"RSP 2082":>10} {"Margin":>10} {"2079 Winner":>12}')
        print(f'  {"-"*25} {"-"*25} {"-"*10} {"-"*10} {"-"*10} {"-"*12}')
        for r in category:
            print(f'  {r["name"]:<25} {r["province"]:<25} {r["rsp_2079"]:>10,} {r["rsp_projected"]:>10,} {r["margin"]:>+10,} {r["winner_2079"]:>12}')
    
    # Province breakdown
    print(f'\n\n{"=" * 80}')
    print('  FPTP WINS BY PROVINCE')
    print(f'{"=" * 80}')
    prov_wins = defaultdict(list)
    for r in rsp_wins:
        prov_wins[r['province']].append(r['name'])
    for prov in sorted(PROVINCE_PR_SEATS.keys()):
        wins = prov_wins.get(prov, [])
        print(f'  {prov:<30}: {len(wins)} seats')
        for w in wins:
            print(f'    • {w}')
    
    # ── PR Predictions ──
    pr_results = predict_pr(constituencies)
    
    total_pr_seats_rsp = sum(v['rsp_seats'] for v in pr_results.values())
    
    print(f'\n\n{"=" * 80}')
    print(f'  RSP PR SEAT PREDICTIONS — 2082')
    print(f'  Projected RSP PR seats: {total_pr_seats_rsp} / 110 seats')
    print(f'{"=" * 80}')
    print(f'\n  {"Province":<30} {"Seats":>6} {"RSP 079":>10} {"RSP 082":>10} {"RSP Seats":>10} {"NC":>5} {"UML":>5} {"MCP":>5} {"Oth":>5}')
    print(f'  {"-"*30} {"-"*6} {"-"*10} {"-"*10} {"-"*10} {"-"*5} {"-"*5} {"-"*5} {"-"*5}')
    for prov in sorted(PROVINCE_PR_SEATS.keys()):
        p = pr_results.get(prov, {})
        print(f'  {prov:<30} {p.get("total_seats",0):>6} '
              f'{p.get("rsp_2079_share",0):>9.1f}% '
              f'{p.get("rsp_2082_share",0):>9.1f}% '
              f'{p.get("rsp_seats",0):>10} '
              f'{p.get("nc_seats",0):>5} '
              f'{p.get("uml_seats",0):>5} '
              f'{p.get("maoist_seats",0):>5} '
              f'{p.get("others_seats",0):>5}')
    
    # ── GRAND TOTAL ──
    total_fptp = len(rsp_wins)
    total_pr = total_pr_seats_rsp
    total_seats = total_fptp + total_pr
    
    print(f'\n\n{"=" * 80}')
    print(f'  GRAND TOTAL: RSP PROJECTED SEATS — 2082')
    print(f'{"=" * 80}')
    print(f'  FPTP seats:  {total_fptp:>4} / 165')
    print(f'  PR seats:    {total_pr:>4} / 110')
    print(f'  ─────────────────────')
    print(f'  TOTAL:       {total_seats:>4} / 275')
    print(f'{"=" * 80}')
    
    # ── Top competitive losses (close but no win) ──
    rsp_losses = [r for r in fptp_results if not r['rsp_win']]
    rsp_losses.sort(key=lambda r: r['rsp_projected'] - r['projected_winner_votes'], reverse=True)
    close_losses = [r for r in rsp_losses if r['rsp_projected'] > r['projected_winner_votes'] * 0.85][:15]
    
    if close_losses:
        print(f'\n\n{"=" * 80}')
        print(f'  CLOSEST MISSES — RSP could flip with extra effort')
        print(f'{"=" * 80}')
        print(f'  {"Constituency":<25} {"RSP 2082":>10} {"Winner":>8} {"W.Votes":>10} {"Gap":>10}')
        print(f'  {"-"*25} {"-"*10} {"-"*8} {"-"*10} {"-"*10}')
        for r in close_losses:
            gap = r['rsp_projected'] - r['projected_winner_votes']
            print(f'  {r["name"]:<25} {r["rsp_projected"]:>10,} {r["projected_winner"]:>8} {r["projected_winner_votes"]:>10,} {gap:>+10,}')
    
    # ── Adjustment methodology ──
    print(f'\n\n{"=" * 80}')
    print('  METHODOLOGY & ASSUMPTIONS')
    print(f'{"=" * 80}')
    print("""
  Base: 2079 actual election results (unchanged)
  
  ADJUSTMENT FACTORS:
  
  1. GEN Z REVOLUTION
     - 65% of first-time voters (18-25) vote RSP
     - Higher turnout expected (72% vs ~65% in 2079)
     - 55% of extra turnout goes to RSP
  
  2. UML DOWNFALL
     - UML loses 45% of its 2079 voters total
     - 30% of UML 2079 voters switch directly to RSP
     - Remaining losses go to NC, Maoist, others
  
  3. RABI & BALEN WAVE
     - Anti-establishment sentiment in urban areas
     - Extra 8% vote swing to RSP in urban districts
     - Urban districts: Kathmandu, Lalitpur, Bhaktapur, Kaski,
       Chitawan, Morang, Sunsari, Jhapa, Rupandehi, etc.
  
  4. NC & MAOIST EROSION
     - NC loses 12% of voters to RSP (anti-incumbency)
     - Maoist Centre loses 15% to RSP (ideological shift)
  
  PR METHODOLOGY:
     - RSP PR share projected to gain ~11% nationally
     - UML PR share drops ~13%
     - Seats allocated proportionally per province
""")
    _out.close()
    import sys
    sys.stderr.write(f'Report written to {os.path.abspath(OUTPUT_FILE)}\n')
    sys.stderr.write(f'FPTP wins: {total_fptp}, PR seats: {total_pr}, TOTAL: {total_seats}/275\n')

