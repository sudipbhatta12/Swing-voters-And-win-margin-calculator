#!/usr/bin/env python3
"""
Export all constituency data as human-readable TXT files for AI consumption.
Plain text format — no JSON, just clean readable data.
"""
import json, glob, os, sys
from collections import defaultdict

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')
OUT_DIR = os.path.join(SCRIPT_DIR, '..', 'ai_data')
os.makedirs(OUT_DIR, exist_ok=True)

# Party classifiers
UML_ABBREVS = {'UML', 'CPN-UML', 'CPN(UML)', 'CPNUML'}
UML_KW = ['एमाले', 'UML']
NC_ABBREVS = {'NC', 'INC'}
NC_KW = ['काँग्रेस', 'कांग्रेस', 'Congress']
MAOIST_ABBREVS = {'CPN-MC', 'CPNMC', 'CPN(MC)', 'CPN-M', 'CPMM'}
MAOIST_KW = ['माओवादी', 'Maoist']
RSP_ABBREVS = {'RSP'}
RSP_KW = ['स्वतन्त्र पार्टी', 'RSP', 'राष्ट्रिय स्वतन्त्र पार्टी']

URBAN = {'Kathmandu','Lalitpur','Bhaktapur','Kaski','Chitawan','Morang','Sunsari','Jhapa','Rupandehi','Parsa','Makwanpur','Bara','Banke','Kailali'}

PROVINCE_NP = {
    'Koshi Province': 'कोशी प्रदेश', 'Madhesh Province': 'मधेश प्रदेश',
    'Bagmati Province': 'बागमती प्रदेश', 'Gandaki Province': 'गण्डकी प्रदेश',
    'Lumbini Province': 'लुम्बिनी प्रदेश', 'Karnali Province': 'कर्णाली प्रदेश',
    'Sudurpashchim Province': 'सुदूरपश्चिम प्रदेश',
}

def is_party(c, abbrevs, kws):
    pa = (c.get('party_abbrev','') or '').upper().strip()
    pn = c.get('party','') or ''
    if pa in {a.upper() for a in abbrevs}: return True
    return any(k in pn for k in kws)

def classify(c):
    if is_party(c, RSP_ABBREVS, RSP_KW): return 'RSP'
    if is_party(c, UML_ABBREVS, UML_KW): return 'UML'
    if is_party(c, NC_ABBREVS, NC_KW): return 'NC'
    if is_party(c, MAOIST_ABBREVS, MAOIST_KW): return 'Maoist'
    return 'Other'

def fc(n):
    if n is None: return '—'
    if isinstance(n, float): return f'{n:,.1f}'
    return f'{int(n):,}'

def pct(n):
    if n is None: return '—'
    return f'{n}%'

def load_all():
    files = sorted(glob.glob(os.path.join(CONST_DIR, '*.json')))
    data = []
    for fp in files:
        bn = os.path.splitext(os.path.basename(fp))[0]
        if bn == 'index': continue
        with open(fp, encoding='utf-8') as f:
            d = json.load(f)
        d['_bn'] = bn
        data.append(d)
    return data

def compute_prediction(d):
    e79 = d.get('election_2079', {})
    cands = e79.get('candidates', [])
    tv = d.get('total_voters', 0)
    ft = d.get('first_time_voters', 0)
    total_valid = e79.get('total_valid_votes', 0)
    dist = d.get('district', '')
    urban = dist in URBAN

    pv = defaultdict(int)
    for c in cands:
        v = c.get('votes', 0) or 0
        pv[classify(c)] += v

    turnout = round(tv * 0.72)
    boost = max(0, turnout - total_valid) if total_valid > 0 else 0
    gen_z = round(ft * 0.65)
    uml_b = round(pv['UML'] * 0.30)
    nc_b = round(pv['NC'] * 0.12)
    mao_b = round(pv['Maoist'] * 0.15)
    urb = round(total_valid * 0.08) if urban and total_valid > 0 else 0
    turn_rsp = round(boost * 0.55)

    rsp = pv['RSP'] + gen_z + uml_b + nc_b + mao_b + urb + turn_rsp
    nc = (pv['NC'] - round(pv['NC']*0.15)) + round(boost*0.15)
    uml = (pv['UML'] - round(pv['UML']*0.45)) + round(boost*0.10)
    mao = (pv['Maoist'] - round(pv['Maoist']*0.20)) + round(boost*0.08)
    oth = pv['Other'] + round(boost*0.12)

    proj = {'RSP': rsp, 'NC': nc, 'UML': uml, 'Maoist': mao, 'Others': oth}
    sp = sorted(proj.items(), key=lambda x: x[1], reverse=True)
    winner = sp[0]
    runner = sp[1]
    margin = winner[1] - runner[1]
    rsp_win = winner[0] == 'RSP'
    mp = round(margin / turnout * 100, 1) if turnout > 0 else 0

    if rsp_win:
        if mp > 10: conf = 'STRONG'
        elif mp > 5: conf = 'LIKELY'
        elif mp > 2: conf = 'LEAN'
        else: conf = 'TOSS-UP'
    else:
        conf = None

    return {
        'rsp_win': rsp_win, 'confidence': conf, 'proj': proj,
        'winner': winner[0], 'winner_votes': winner[1],
        'runner': runner[0], 'runner_votes': runner[1],
        'margin': margin, 'margin_pct': mp,
        'gen_z': gen_z, 'uml_bleed': uml_b, 'nc_bleed': nc_b,
        'maoist_bleed': mao_b, 'urban_boost': urb, 'turnout_boost': turn_rsp,
        'party_2079': dict(pv), 'is_urban': urban,
    }


def write_constituency_txt(d, pred, f):
    """Write one constituency's full data as readable text."""
    bn = d['_bn']
    dist = d.get('district', '')
    cn = d.get('constituency', '')
    prov = d.get('province', '')
    name = f'{dist}-{cn}'

    f.write(f'{"="*80}\n')
    f.write(f'{name}\n')
    f.write(f'{"="*80}\n\n')

    f.write(f'Province: {prov} ({PROVINCE_NP.get(prov, "")})\n')
    f.write(f'District: {dist}\n')
    f.write(f'Constituency Number: {cn}\n')
    f.write(f'Urban: {"Yes" if pred["is_urban"] else "No"}\n')

    lls = d.get('local_levels', [])
    if lls:
        f.write(f'Local Levels: {", ".join(lls)}\n')
    f.write('\n')

    # Voter Demographics
    tv = d.get('total_voters', 0)
    tm = d.get('total_male', 0)
    tf = d.get('total_female', 0)
    sw = d.get('swing_voters', 0)
    ft = d.get('first_time_voters', 0)
    fr = d.get('female_ratio', 0)
    aa = d.get('average_age', 0)
    stations = d.get('polling_stations', [])

    f.write(f'--- VOTER DEMOGRAPHICS ---\n')
    f.write(f'Total Registered Voters: {fc(tv)}\n')
    f.write(f'Male Voters: {fc(tm)}\n')
    f.write(f'Female Voters: {fc(tf)}\n')
    f.write(f'Female Ratio: {pct(fr)}\n')
    f.write(f'Average Age: {aa}\n')
    f.write(f'Polling Stations: {len(stations)}\n')
    f.write(f'Swing Voters: {fc(sw)} ({round(sw/tv*100,1) if tv>0 else 0}% of total)\n')
    f.write(f'First-Time Voters: {fc(ft)} ({round(ft/tv*100,1) if tv>0 else 0}% of total)\n')
    f.write('\n')

    # Age Distribution
    age = d.get('age_distribution', {})
    if age:
        f.write(f'--- AGE DISTRIBUTION ---\n')
        total_a = sum(age.values()) or 1
        for k in ['18-25', '26-35', '36-50', '51-65', '65+']:
            v = age.get(k, 0)
            f.write(f'{k}: {fc(v)} ({round(v/total_a*100,1)}%)\n')
        youth = age.get('18-25', 0) + age.get('26-35', 0)
        f.write(f'Youth (18-35): {round(youth/total_a*100,1)}%\n')
        f.write('\n')

    # Top Communities
    comms = d.get('top_communities', {})
    if comms:
        f.write(f'--- TOP COMMUNITIES ---\n')
        if isinstance(comms, dict):
            items = sorted(comms.items(), key=lambda x: x[1], reverse=True)[:15]
        else:
            items = [(c.get('name',''), c.get('count',0)) for c in comms[:15]]
        for name_c, count in items:
            f.write(f'{name_c}: {fc(count)} ({round(count/tv*100,1) if tv>0 else 0}%)\n')
        f.write('\n')

    # Election 2079 FPTP
    e79 = d.get('election_2079', {})
    cands = e79.get('candidates', [])
    f.write(f'--- ELECTION 2079 (FPTP) ---\n')
    f.write(f'Total Valid Votes: {fc(e79.get("total_valid_votes", 0))}\n')
    f.write(f'Turnout: {round(e79.get("total_valid_votes",0)/tv*100,1) if tv>0 else 0}%\n')
    f.write(f'Total Candidates: {e79.get("total_candidates", len(cands))}\n')
    f.write(f'Winner: {e79.get("winner_name","")} ({e79.get("winner_party","")}) — {fc(e79.get("winner_votes",0))} votes\n')
    f.write(f'Runner-Up: {e79.get("runner_up_name","")} ({e79.get("runner_up_party","")}) — {fc(e79.get("runner_up_votes",0))} votes\n')
    f.write(f'Margin: {fc(e79.get("margin_absolute",0))} votes ({e79.get("margin_pct",0)}%)\n')
    f.write(f'\nRSP Candidate: {e79.get("rsp_candidate","—")}\n')
    f.write(f'RSP Votes: {fc(e79.get("rsp_votes",0))}\n')
    f.write(f'RSP Vote Share: {pct(e79.get("rsp_vote_share",0))}\n')
    f.write(f'RSP Rank: {e79.get("rsp_rank","—")}\n')
    f.write(f'Gap to Winner: {fc(e79.get("gap_to_winner_abs",0))} votes\n\n')

    # All candidates
    if cands:
        f.write(f'All Candidates:\n')
        for i, c in enumerate(cands[:20], 1):
            cn_ = c.get('name', '')
            cp = c.get('party', c.get('party_abbrev', ''))
            cv = c.get('votes', 0)
            f.write(f'  {i}. {cn_} ({cp}) — {fc(cv)} votes\n')
        if len(cands) > 20:
            f.write(f'  ... and {len(cands)-20} more candidates\n')
        f.write('\n')

    # Party group summary
    f.write(f'Party Group Votes (2079):\n')
    for party, votes in sorted(pred['party_2079'].items(), key=lambda x: x[1], reverse=True):
        share = round(votes / e79.get('total_valid_votes', 1) * 100, 1) if e79.get('total_valid_votes', 0) > 0 else 0
        f.write(f'  {party}: {fc(votes)} ({share}%)\n')
    f.write('\n')

    # Election 2079 PR
    pr = d.get('election_2079_pr', {})
    if pr and pr.get('party_results'):
        f.write(f'--- ELECTION 2079 (PR) ---\n')
        f.write(f'Total Valid Votes: {fc(pr.get("total_valid_votes", 0))}\n')
        f.write(f'Total Parties: {pr.get("total_parties", 0)}\n')
        for p in pr.get('party_results', [])[:10]:
            pn = p.get('party_np', p.get('party', ''))
            pv_ = p.get('votes', 0)
            ps = p.get('vote_share', 0)
            f.write(f'  {pn}: {fc(pv_)} ({pct(ps)})\n')
        f.write('\n')

    # Path to Victory
    ptv = d.get('path_to_victory', {})
    if ptv:
        f.write(f'--- PATH TO VICTORY ---\n')
        f.write(f'Win Target: {fc(ptv.get("win_target",0))}\n')
        f.write(f'RSP Base Votes: {fc(ptv.get("rsp_base_votes",0))}\n')
        f.write(f'Votes Still Needed: {fc(ptv.get("votes_needed",0))}\n')
        f.write(f'Swing Pool: {fc(ptv.get("swing_pool",0))}\n')
        f.write(f'Capture Rate: {pct(ptv.get("required_capture_rate",0))}\n')
        f.write(f'Difficulty: {ptv.get("difficulty","")}\n')
        f.write(f'ENP: {ptv.get("enp",0)}\n')
        f.write('\n')

    # Census
    census = d.get('census_macrodata', {})
    if census:
        f.write(f'--- CENSUS 2078 ---\n')
        f.write(f'Population: {fc(census.get("census_population",0))}\n')
        lit = census.get('literacy', {})
        if lit:
            f.write(f'Literacy: Total {pct(lit.get("total",0))}, Male {pct(lit.get("male",0))}, Female {pct(lit.get("female",0))}\n')

        ce = census.get('caste_ethnicity', {})
        if ce:
            f.write(f'Top Castes: ')
            top5 = sorted(ce.items(), key=lambda x: x[1], reverse=True)[:5]
            f.write(', '.join(f'{n} ({fc(v)})' for n, v in top5) + '\n')

        rel = census.get('religion', {})
        if rel:
            f.write(f'Religion: ')
            top3 = sorted(rel.items(), key=lambda x: x[1], reverse=True)[:3]
            f.write(', '.join(f'{n} ({fc(v)})' for n, v in top3) + '\n')

        lang = census.get('mother_tongue', {})
        if lang:
            f.write(f'Languages: ')
            top3 = sorted(lang.items(), key=lambda x: x[1], reverse=True)[:3]
            f.write(', '.join(f'{n} ({fc(v)})' for n, v in top3) + '\n')
        f.write('\n')

    # RSP Members
    rsp_m = d.get('rsp_members', {})
    if rsp_m and rsp_m.get('total', 0) > 0:
        f.write(f'RSP Members: {fc(rsp_m.get("total",0))}\n\n')

    # 2082 Prediction
    f.write(f'--- 2082 PREDICTION ---\n')
    f.write(f'Projected Winner: {pred["winner"]} ({fc(pred["winner_votes"])} votes)\n')
    f.write(f'Runner-Up: {pred["runner"]} ({fc(pred["runner_votes"])} votes)\n')
    f.write(f'Margin: {fc(pred["margin"])} votes ({pred["margin_pct"]}%)\n')
    f.write(f'RSP Wins: {"YES" if pred["rsp_win"] else "NO"}\n')
    if pred['confidence']:
        f.write(f'Confidence: {pred["confidence"]}\n')

    f.write(f'\nProjected Votes by Party:\n')
    for party, votes in sorted(pred['proj'].items(), key=lambda x: x[1], reverse=True):
        f.write(f'  {party}: {fc(votes)}\n')

    f.write(f'\nAdjustment Breakdown:\n')
    f.write(f'  Gen Z Capture (65% first-time): +{fc(pred["gen_z"])}\n')
    f.write(f'  UML Bleed (30% of UML): +{fc(pred["uml_bleed"])}\n')
    f.write(f'  NC Bleed (12% of NC): +{fc(pred["nc_bleed"])}\n')
    f.write(f'  Maoist Bleed (15% of Maoist): +{fc(pred["maoist_bleed"])}\n')
    f.write(f'  Urban Boost (Rabi/Balen): +{fc(pred["urban_boost"])}\n')
    f.write(f'  Turnout Boost (55% of extra): +{fc(pred["turnout_boost"])}\n')
    f.write('\n\n')


# ════════════════════════════════════════════════════════════════════════
# MAIN
# ════════════════════════════════════════════════════════════════════════
print('Loading data...')
all_data = load_all()
predictions = {}
for d in all_data:
    predictions[d['_bn']] = compute_prediction(d)

rsp_wins = [(d, predictions[d['_bn']]) for d in all_data if predictions[d['_bn']]['rsp_win']]
rsp_wins.sort(key=lambda x: x[1]['margin'], reverse=True)
rsp_losses = [(d, predictions[d['_bn']]) for d in all_data if not predictions[d['_bn']]['rsp_win']]
rsp_losses.sort(key=lambda x: x[1]['proj']['RSP'] - x[1]['winner_votes'], reverse=True)

print(f'Generating TXT files...\n')

# ── FILE 1: Methodology + National Summary ────────────────────────────
with open(os.path.join(OUT_DIR, '01_CONTEXT_AND_METHODOLOGY.txt'), 'w', encoding='utf-8') as f:
    f.write('RSP 2082 ELECTION ANALYSIS — CONTEXT AND METHODOLOGY\n')
    f.write('='*60 + '\n\n')
    
    f.write('ABOUT THIS DATA\n')
    f.write('-'*40 + '\n')
    f.write('This dataset covers all 165 federal constituencies in Nepal.\n')
    f.write('It contains voter demographics, 2079 election results, census data,\n')
    f.write('and 2082 projections for Rastriya Swatantra Party (RSP).\n\n')
    
    f.write('NATIONAL SUMMARY\n')
    f.write('-'*40 + '\n')
    total_v = sum(d.get('total_voters',0) for d in all_data)
    total_sw = sum(d.get('swing_voters',0) for d in all_data)
    total_ft = sum(d.get('first_time_voters',0) for d in all_data)
    total_rsp = sum(d.get('election_2079',{}).get('rsp_votes',0) or 0 for d in all_data)
    total_valid = sum(d.get('election_2079',{}).get('total_valid_votes',0) or 0 for d in all_data)
    
    f.write(f'Total Constituencies: 165 FPTP + 110 PR = 275 parliamentary seats\n')
    f.write(f'Total Registered Voters: {fc(total_v)}\n')
    f.write(f'Total Swing Voters: {fc(total_sw)} ({round(total_sw/total_v*100,1)}%)\n')
    f.write(f'Total First-Time Voters: {fc(total_ft)} ({round(total_ft/total_v*100,1)}%)\n')
    f.write(f'RSP Total FPTP Votes (2079): {fc(total_rsp)} ({round(total_rsp/total_valid*100,2) if total_valid > 0 else 0}%)\n\n')
    
    f.write(f'2082 PREDICTION SUMMARY\n')
    f.write('-'*40 + '\n')
    f.write(f'Projected RSP FPTP Wins: {len(rsp_wins)} / 165\n')
    f.write(f'Projected RSP PR Seats: 12 / 110\n')
    f.write(f'TOTAL PROJECTED RSP SEATS: {len(rsp_wins) + 12} / 275\n\n')
    
    strong = [x for x in rsp_wins if x[1]['confidence'] == 'STRONG']
    likely = [x for x in rsp_wins if x[1]['confidence'] == 'LIKELY']
    lean = [x for x in rsp_wins if x[1]['confidence'] == 'LEAN']
    tossup = [x for x in rsp_wins if x[1]['confidence'] == 'TOSS-UP']
    
    f.write(f'Confidence Breakdown:\n')
    f.write(f'  STRONG (margin >10%): {len(strong)} seats\n')
    f.write(f'  LIKELY (margin 5-10%): {len(likely)} seats\n')
    f.write(f'  LEAN (margin 2-5%): {len(lean)} seats\n')
    f.write(f'  TOSS-UP (margin <2%): {len(tossup)} seats\n\n')
    
    # Province breakdown
    prov_wins = defaultdict(int)
    prov_total = defaultdict(int)
    for d in all_data:
        prov = d.get('province', '')
        prov_total[prov] += 1
        if predictions[d['_bn']]['rsp_win']:
            prov_wins[prov] += 1
    
    f.write(f'Wins by Province:\n')
    for prov in sorted(prov_total.keys()):
        f.write(f'  {prov}: {prov_wins.get(prov,0)} / {prov_total[prov]} seats\n')
    
    f.write(f'\n\nPOLITICAL CONTEXT FOR 2082\n')
    f.write('='*40 + '\n\n')
    
    f.write('''1. GEN Z REVOLUTION
Nepal's youth (18-25) are overwhelmingly anti-establishment. TikTok and YouTube
have created massive political awareness. First-time voters heavily favor RSP.
Model assumes 65% of first-time voters choose RSP.

2. UML DOWNFALL
CPN-UML under KP Sharma Oli is in crisis — corruption scandals, authoritarian
tendencies, party splits, loss of credibility. Model assumes UML loses 45% of
its 2079 voters, with 30% switching directly to RSP.

3. RISE OF RABI LAMICHHANE
RSP's leader is Nepal's most popular political figure. Media background,
anti-corruption stance, "common man" appeal. He IS the RSP brand.

4. BALEN SHAH EFFECT
Kathmandu Mayor Balen Shah proved new-politics candidates can govern effectively.
This ripple effect legitimizes RSP across all urban areas.
Model adds 8% vote swing to RSP in urban districts.

5. NC & MAOIST FATIGUE
Ruling coalition (NC + Maoist Centre) failed to deliver. Prachanda deeply
unpopular. Deuba-era NC exhausted. Model: NC loses 12% to RSP, Maoist loses 15%.

ADJUSTMENT MODEL
  RSP_projected = RSP_2079_base
    + 65% of first-time voters
    + 30% of UML 2079 votes
    + 12% of NC 2079 votes
    + 15% of Maoist 2079 votes
    + 8% urban boost (Rabi/Balen effect)
    + 55% of increased turnout (72% vs 65%)
''')

print(f'  01_CONTEXT_AND_METHODOLOGY.txt')

# ── FILE 2: RSP Wins ──────────────────────────────────────────────────
with open(os.path.join(OUT_DIR, '02_RSP_WINS_77.txt'), 'w', encoding='utf-8') as f:
    f.write(f'RSP PROJECTED FPTP WINS — {len(rsp_wins)} SEATS\n')
    f.write('='*60 + '\n\n')
    
    for d, pred in rsp_wins:
        write_constituency_txt(d, pred, f)

print(f'  02_RSP_WINS_77.txt')

# ── FILE 3: Closest Misses ────────────────────────────────────────────
closest = rsp_losses[:25]
with open(os.path.join(OUT_DIR, '03_CLOSEST_MISSES_25.txt'), 'w', encoding='utf-8') as f:
    f.write(f'RSP CLOSEST MISSES — 25 FLIPPABLE SEATS\n')
    f.write('='*60 + '\n')
    f.write('These seats RSP almost wins. Extra campaign effort could flip them.\n\n')
    
    for d, pred in closest:
        write_constituency_txt(d, pred, f)

print(f'  03_CLOSEST_MISSES_25.txt')

# ── FILES 4-10: Province files ────────────────────────────────────────
province_map = defaultdict(list)
for d in all_data:
    province_map[d.get('province', '')].append(d)

prov_short = {
    'Koshi Province': 'KOSHI', 'Madhesh Province': 'MADHESH',
    'Bagmati Province': 'BAGMATI', 'Gandaki Province': 'GANDAKI',
    'Lumbini Province': 'LUMBINI', 'Karnali Province': 'KARNALI',
    'Sudurpashchim Province': 'SUDURPASHCHIM',
}

idx = 4
for prov in sorted(province_map.keys()):
    short = prov_short.get(prov, prov.upper())
    constits = province_map[prov]
    wins = [d for d in constits if predictions[d['_bn']]['rsp_win']]
    fname = f'{idx:02d}_PROVINCE_{short}.txt'
    
    with open(os.path.join(OUT_DIR, fname), 'w', encoding='utf-8') as f:
        f.write(f'{prov.upper()} — ALL {len(constits)} CONSTITUENCIES\n')
        f.write(f'RSP Projected Wins: {len(wins)} / {len(constits)}\n')
        f.write('='*60 + '\n\n')
        
        for d in constits:
            write_constituency_txt(d, predictions[d['_bn']], f)
    
    print(f'  {fname}')
    idx += 1

# ── FILE 11: Quick reference table ───────────────────────────────────
with open(os.path.join(OUT_DIR, '11_QUICK_REFERENCE_ALL_165.txt'), 'w', encoding='utf-8') as f:
    f.write('QUICK REFERENCE — ALL 165 CONSTITUENCIES\n')
    f.write('='*120 + '\n\n')
    
    header = f'{"Constituency":<25} {"Province":<18} {"Voters":>8} {"Swing":>7} {"1st":>6} {"RSP079":>8} {"RSP082":>8} {"Winner":>7} {"Margin":>8} {"Conf":>8}'
    f.write(header + '\n')
    f.write('-'*120 + '\n')
    
    for d in all_data:
        pred = predictions[d['_bn']]
        name = f'{d.get("district","")}-{d.get("constituency","")}'
        prov = d.get('province', '').replace(' Province', '')[:16]
        tv = d.get('total_voters', 0)
        sw = d.get('swing_voters', 0)
        ft = d.get('first_time_voters', 0)
        rsp79 = d.get('election_2079', {}).get('rsp_votes', 0) or 0
        rsp82 = pred['proj']['RSP']
        winner = 'RSP' if pred['rsp_win'] else pred['winner']
        margin = pred['margin'] if pred['rsp_win'] else -(pred['winner_votes'] - pred['proj']['RSP'])
        conf = pred['confidence'] or '—'
        
        f.write(f'{name:<25} {prov:<18} {tv:>8,} {sw:>7,} {ft:>6,} {rsp79:>8,} {rsp82:>8,} {winner:>7} {margin:>+8,} {conf:>8}\n')

print(f'  11_QUICK_REFERENCE_ALL_165.txt')

# ── Print summary ────────────────────────────────────────────────────
print(f'\nDone! Files saved to: {os.path.abspath(OUT_DIR)}')
print(f'\nFile sizes:')
for fn in sorted(os.listdir(OUT_DIR)):
    fp = os.path.join(OUT_DIR, fn)
    sz = os.path.getsize(fp) / 1024
    print(f'  {fn:<50} {sz:>7.0f} KB')
