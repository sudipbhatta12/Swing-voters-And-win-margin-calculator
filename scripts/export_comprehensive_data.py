#!/usr/bin/env python3
"""
Export ALL constituency data into a single comprehensive JSON file.
Designed to be the most detailed possible data dump for AI model consumption.
Includes: raw data, computed metrics, predictions, methodology, and metadata.
"""
import json, glob, os, sys
from collections import defaultdict
from datetime import datetime

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.join(SCRIPT_DIR, '..')
CONST_DIR = os.path.join(PROJECT_DIR, 'website', 'data', 'constituencies')
OUTPUT_FILE = os.path.join(PROJECT_DIR, 'RSP_Complete_Analysis_DeepMind.json')

# ── Party identifiers ──
UML_ABBREVS = {'UML', 'CPN-UML', 'CPN(UML)', 'CPNUML'}
UML_KEYWORDS = ['एमाले', 'UML']
NC_ABBREVS = {'NC', 'INC'}
NC_KEYWORDS = ['काँग्रेस', 'कांग्रेस', 'Congress']
MAOIST_ABBREVS = {'CPN-MC', 'CPNMC', 'CPN(MC)', 'CPN-M', 'CPMM'}
MAOIST_KEYWORDS = ['माओवादी', 'Maoist']
RSP_ABBREVS = {'RSP'}
RSP_KEYWORDS = ['स्वतन्त्र पार्टी', 'RSP', 'राष्ट्रिय स्वतन्त्र पार्टी']
JSP_ABBREVS = {'JSP', 'JSPN'}
JSP_KEYWORDS = ['जसपा', 'जनता समाजवादी']
RPP_ABBREVS = {'RPP', 'RPPN'}
RPP_KEYWORDS = ['राप्रपा', 'राष्ट्रिय प्रजातन्त्र']

URBAN_DISTRICTS = {
    'Kathmandu', 'Lalitpur', 'Bhaktapur', 'Kaski', 'Chitawan',
    'Morang', 'Sunsari', 'Jhapa', 'Rupandehi', 'Parsa',
    'Makwanpur', 'Bara', 'Banke', 'Kailali',
}

PROVINCE_NP = {
    'Koshi Province': 'कोशी प्रदेश',
    'Madhesh Province': 'मधेश प्रदेश',
    'Bagmati Province': 'बागमती प्रदेश',
    'Gandaki Province': 'गण्डकी प्रदेश',
    'Lumbini Province': 'लुम्बिनी प्रदेश',
    'Karnali Province': 'कर्णाली प्रदेश',
    'Sudurpashchim Province': 'सुदूरपश्चिम प्रदेश',
}

PROVINCE_PR_SEATS = {
    'Koshi Province': 17,
    'Madhesh Province': 22,
    'Bagmati Province': 22,
    'Gandaki Province': 10,
    'Lumbini Province': 17,
    'Karnali Province': 7,
    'Sudurpashchim Province': 15,
}

PROVINCE_FPTP_SEATS = {
    'Koshi Province': 28,
    'Madhesh Province': 32,
    'Bagmati Province': 32,
    'Gandaki Province': 18,
    'Lumbini Province': 24,
    'Karnali Province': 12,
    'Sudurpashchim Province': 19,
}


def is_party(candidate, abbrevs, keywords):
    pa = (candidate.get('party_abbrev', '') or '').upper().strip()
    pn = candidate.get('party', '') or ''
    if pa in {a.upper() for a in abbrevs}:
        return True
    for kw in keywords:
        if kw in pn:
            return True
    return False


def classify_party(candidate):
    """Classify a candidate into a major party group."""
    if is_party(candidate, RSP_ABBREVS, RSP_KEYWORDS): return 'RSP'
    if is_party(candidate, UML_ABBREVS, UML_KEYWORDS): return 'UML'
    if is_party(candidate, NC_ABBREVS, NC_KEYWORDS): return 'NC'
    if is_party(candidate, MAOIST_ABBREVS, MAOIST_KEYWORDS): return 'Maoist'
    if is_party(candidate, JSP_ABBREVS, JSP_KEYWORDS): return 'JSP'
    if is_party(candidate, RPP_ABBREVS, RPP_KEYWORDS): return 'RPP'
    pa = (candidate.get('party_abbrev', '') or '').strip()
    if pa.upper() == 'IND' or 'स्वतन्त्र' in (candidate.get('party', '') or ''):
        return 'Independent'
    return 'Other'


def compute_enp(candidates):
    """Compute Effective Number of Parties from candidate list."""
    total = sum(c.get('votes', 0) or 0 for c in candidates)
    if total == 0:
        return 0
    hhi = sum(((c.get('votes', 0) or 0) / total) ** 2 for c in candidates if (c.get('votes', 0) or 0) > 0)
    return round(1 / hhi, 2) if hhi > 0 else 0


def compute_predictions(d):
    """Compute 2082 predictions for a single constituency."""
    e79 = d.get('election_2079', {})
    candidates = e79.get('candidates', [])
    total_voters = d.get('total_voters', 0)
    first_time = d.get('first_time_voters', 0)
    total_valid = e79.get('total_valid_votes', 0)
    district = d.get('district', '')
    is_urban = district in URBAN_DISTRICTS

    # Extract 2079 party votes
    party_votes_2079 = defaultdict(int)
    for c in candidates:
        v = c.get('votes', 0) or 0
        group = classify_party(c)
        party_votes_2079[group] += v

    rsp_2079 = party_votes_2079.get('RSP', 0)
    uml_2079 = party_votes_2079.get('UML', 0)
    nc_2079 = party_votes_2079.get('NC', 0)
    maoist_2079 = party_votes_2079.get('Maoist', 0)
    other_2079 = sum(v for k, v in party_votes_2079.items() if k not in ('RSP', 'UML', 'NC', 'Maoist'))

    turnout_2082 = round(total_voters * 0.72)
    turnout_boost = max(0, turnout_2082 - total_valid) if total_valid > 0 else 0

    # Adjustments
    gen_z_rsp = round(first_time * 0.65)
    uml_bleed = round(uml_2079 * 0.30)
    nc_bleed = round(nc_2079 * 0.12)
    maoist_bleed = round(maoist_2079 * 0.15)
    urban_boost = round(total_valid * 0.08) if is_urban and total_valid > 0 else 0
    turnout_rsp = round(turnout_boost * 0.55)

    rsp_proj = rsp_2079 + gen_z_rsp + uml_bleed + nc_bleed + maoist_bleed + urban_boost + turnout_rsp
    nc_proj = (nc_2079 - round(nc_2079 * 0.15)) + round(turnout_boost * 0.15)
    uml_proj = (uml_2079 - round(uml_2079 * 0.45)) + round(turnout_boost * 0.10)
    maoist_proj = (maoist_2079 - round(maoist_2079 * 0.20)) + round(turnout_boost * 0.08)
    others_proj = other_2079 + round(turnout_boost * 0.12)

    projections = {
        'RSP': rsp_proj, 'NC': nc_proj, 'UML': uml_proj,
        'Maoist': maoist_proj, 'Others': others_proj,
    }
    sorted_p = sorted(projections.items(), key=lambda x: x[1], reverse=True)
    winner = sorted_p[0]
    runner = sorted_p[1] if len(sorted_p) > 1 else ('—', 0)
    margin = winner[1] - runner[1]
    rsp_win = winner[0] == 'RSP'

    margin_pct = round(margin / turnout_2082 * 100, 1) if turnout_2082 > 0 else 0
    if rsp_win:
        if margin_pct > 10: confidence = 'STRONG'
        elif margin_pct > 5: confidence = 'LIKELY'
        elif margin_pct > 2: confidence = 'LEAN'
        else: confidence = 'TOSS-UP'
    else:
        confidence = None

    return {
        'estimated_turnout_2082': turnout_2082,
        'turnout_rate_assumed': 0.72,
        'is_urban': is_urban,
        'party_votes_2079': dict(party_votes_2079),
        'adjustments': {
            'gen_z_rsp_capture': gen_z_rsp,
            'uml_bleed_to_rsp': uml_bleed,
            'nc_bleed_to_rsp': nc_bleed,
            'maoist_bleed_to_rsp': maoist_bleed,
            'urban_rabi_balen_boost': urban_boost,
            'turnout_boost_rsp': turnout_rsp,
        },
        'projected_votes_2082': projections,
        'projected_winner': winner[0],
        'projected_winner_votes': winner[1],
        'projected_runner_up': runner[0],
        'projected_runner_up_votes': runner[1],
        'projected_margin': margin,
        'projected_margin_pct': margin_pct,
        'rsp_projected_win': rsp_win,
        'rsp_win_confidence': confidence,
    }


def build_constituency_record(filepath):
    """Build a comprehensive record for one constituency."""
    with open(filepath, encoding='utf-8') as f:
        data = json.load(f)

    bn = os.path.splitext(os.path.basename(filepath))[0]
    district = data.get('district', '')
    const_num = data.get('constituency', '')
    province = data.get('province', '')

    # ── Basic Info ──
    record = {
        'id': bn,
        'name': f'{district}-{const_num}',
        'district': district,
        'constituency_number': const_num,
        'province': province,
        'province_nepali': PROVINCE_NP.get(province, ''),
        'local_levels': data.get('local_levels', []),
        'is_urban': district in URBAN_DISTRICTS,
    }

    # ── Voter Demographics ──
    total_voters = data.get('total_voters', 0)
    total_male = data.get('total_male', 0)
    total_female = data.get('total_female', 0)
    swing = data.get('swing_voters', 0)
    first_time = data.get('first_time_voters', 0)

    record['voter_demographics'] = {
        'total_registered_voters': total_voters,
        'male_voters': total_male,
        'female_voters': total_female,
        'female_ratio_pct': data.get('female_ratio', 0),
        'average_age': data.get('average_age', 0),
        'swing_voters': swing,
        'swing_voter_pct': round(swing / total_voters * 100, 1) if total_voters > 0 else 0,
        'first_time_voters': first_time,
        'first_time_voter_pct': round(first_time / total_voters * 100, 1) if total_voters > 0 else 0,
        'polling_station_count': len(data.get('polling_stations', [])),
    }

    # ── Age Distribution ──
    age_dist = data.get('age_distribution', {})
    if age_dist:
        total_age = sum(age_dist.values())
        record['age_distribution'] = {
            'raw': age_dist,
            'percentages': {k: round(v / total_age * 100, 1) if total_age > 0 else 0 for k, v in age_dist.items()},
            'youth_ratio_18_35': round(
                (age_dist.get('18-25', 0) + age_dist.get('26-35', 0)) / total_age * 100, 1
            ) if total_age > 0 else 0,
            'senior_ratio_65_plus': round(
                age_dist.get('65+', 0) / total_age * 100, 1
            ) if total_age > 0 else 0,
        }

    # ── Top Communities ──
    communities = data.get('top_communities', {})
    if communities:
        if isinstance(communities, dict):
            sorted_comms = sorted(communities.items(), key=lambda x: x[1], reverse=True)
        else:
            sorted_comms = [(c.get('name', ''), c.get('count', 0)) for c in communities]

        record['top_communities'] = {
            'total_ethnic_groups': len(sorted_comms),
            'communities': [
                {
                    'name': name,
                    'voter_count': count,
                    'percentage': round(count / total_voters * 100, 2) if total_voters > 0 else 0,
                }
                for name, count in sorted_comms
            ],
            'dominant_community': sorted_comms[0][0] if sorted_comms else None,
            'dominant_community_share': round(sorted_comms[0][1] / total_voters * 100, 1) if sorted_comms and total_voters > 0 else 0,
            'diversity_index': round(
                1 - sum((c / total_voters) ** 2 for _, c in sorted_comms), 3
            ) if total_voters > 0 else 0,
        }

    # ── Election 2079 FPTP ──
    e79 = data.get('election_2079', {})
    candidates = e79.get('candidates', [])

    # Enrich candidates with party group
    enriched_candidates = []
    for c in candidates:
        ec = dict(c)
        ec['party_group'] = classify_party(c)
        ec['vote_share_pct'] = round((c.get('votes', 0) or 0) / e79.get('total_valid_votes', 1) * 100, 2) if e79.get('total_valid_votes', 0) > 0 else 0
        enriched_candidates.append(ec)

    # Party group aggregation
    party_groups = defaultdict(lambda: {'votes': 0, 'candidates': 0})
    for c in enriched_candidates:
        g = c['party_group']
        party_groups[g]['votes'] += c.get('votes', 0) or 0
        party_groups[g]['candidates'] += 1
    
    total_valid = e79.get('total_valid_votes', 0) or 0
    party_summary = {}
    for g, info in party_groups.items():
        party_summary[g] = {
            'votes': info['votes'],
            'candidates': info['candidates'],
            'vote_share_pct': round(info['votes'] / total_valid * 100, 2) if total_valid > 0 else 0,
        }

    record['election_2079_fptp'] = {
        'total_valid_votes': total_valid,
        'total_candidates': e79.get('total_candidates', len(candidates)),
        'turnout_rate': round(total_valid / total_voters * 100, 1) if total_voters > 0 else 0,
        'winner': {
            'name': e79.get('winner_name', ''),
            'party': e79.get('winner_party', ''),
            'party_nepali': e79.get('winner_party_np', ''),
            'votes': e79.get('winner_votes', 0),
        },
        'runner_up': {
            'name': e79.get('runner_up_name', ''),
            'party': e79.get('runner_up_party', ''),
            'party_nepali': e79.get('runner_up_party_np', ''),
            'votes': e79.get('runner_up_votes', 0),
        },
        'margin_absolute': e79.get('margin_absolute', 0),
        'margin_pct': e79.get('margin_pct', 0),
        'rsp_performance': {
            'candidate': e79.get('rsp_candidate', ''),
            'votes': e79.get('rsp_votes', 0),
            'vote_share': e79.get('rsp_vote_share', 0),
            'rank': e79.get('rsp_rank', 0),
            'gap_to_winner_abs': e79.get('gap_to_winner_abs', 0),
            'gap_to_winner_pct': e79.get('gap_to_winner_pct', 0),
        },
        'effective_number_of_parties': compute_enp(candidates),
        'party_group_summary': party_summary,
        'all_candidates': enriched_candidates,
        'competitiveness': 'High' if compute_enp(candidates) >= 4 else ('Medium' if compute_enp(candidates) >= 3 else 'Low'),
    }

    # ── Election 2079 PR ──
    pr = data.get('election_2079_pr', {})
    if pr:
        pr_results = pr.get('party_results', [])
        enriched_pr = []
        for p in pr_results:
            ep = dict(p)
            ep['party_group'] = classify_party(p)
            enriched_pr.append(ep)

        record['election_2079_pr'] = {
            'total_valid_votes': pr.get('total_valid_votes', 0),
            'total_parties': pr.get('total_parties', 0),
            'winner_party': pr.get('winner_party', ''),
            'winner_party_nepali': pr.get('winner_party_np', ''),
            'winner_votes': pr.get('winner_votes', 0),
            'winner_share': pr.get('winner_share', 0),
            'party_results': enriched_pr,
        }

    # ── Path to Victory (existing calculations) ──
    ptv = data.get('path_to_victory', {})
    if ptv:
        record['path_to_victory'] = {
            'total_voters': ptv.get('total_voters', 0),
            'estimated_turnout': ptv.get('estimated_turnout', 0),
            'turnout_rate': ptv.get('turnout_rate', 0),
            'win_target': ptv.get('win_target', 0),
            'rsp_base_votes': ptv.get('rsp_base_votes', 0),
            'swing_pool': ptv.get('swing_pool', 0),
            'votes_needed': ptv.get('votes_needed', 0),
            'required_capture_rate_pct': ptv.get('required_capture_rate', 0),
            'difficulty': ptv.get('difficulty', ''),
            'enp': ptv.get('enp', 0),
            'rsp_2079_votes': ptv.get('rsp_2079_votes', 0),
            'rsp_2079_share': ptv.get('rsp_2079_share', 0),
            'explanation': {
                'win_target_formula': 'max(winner_2079_votes * 85% * (turnout_adj), estimated_turnout / ENP)',
                'capture_rate_formula': '(votes_needed / swing_pool) * 100',
                'difficulty_thresholds': {
                    'leaning_rsp': '0-15%',
                    'competitive': '15-25%',
                    'challenging': '25-40%',
                    'uphill': '40%+',
                },
            },
        }

    # ── Census Macrodata ──
    census = data.get('census_macrodata', {})
    if census:
        record['census_2078'] = {
            'population': census.get('census_population', 0),
            'male': census.get('census_pop_male', 0),
            'female': census.get('census_pop_female', 0),
            'total_ethnic_groups': census.get('total_ethnic_groups', 0),
            'caste_ethnicity': census.get('caste_ethnicity', {}),
            'religion': census.get('religion', {}),
            'mother_tongue': census.get('mother_tongue', {}),
            'literacy': census.get('literacy', {}),
        }

    # ── RSP Members ──
    rsp = data.get('rsp_members', {})
    if rsp:
        record['rsp_organization'] = {
            'total_members': rsp.get('total', 0),
            'members_per_1000_voters': round(rsp.get('total', 0) / total_voters * 1000, 1) if total_voters > 0 else 0,
        }

    # ── Polling Stations (summary, not full detail) ──
    stations = data.get('polling_stations', [])
    if stations:
        total_station_voters = sum(s.get('total', 0) for s in stations)
        stations_with_swing = sum(1 for s in stations if s.get('swing_voters', 0) > 0)
        
        record['polling_stations_summary'] = {
            'count': len(stations),
            'total_voters_across_stations': total_station_voters,
            'stations_with_swing_data': stations_with_swing,
            'avg_voters_per_station': round(total_station_voters / len(stations)) if stations else 0,
            'largest_station': max((s.get('total', 0) for s in stations), default=0),
            'smallest_station': min((s.get('total', 0) for s in stations), default=0),
        }

    # ── 2082 Predictions ──
    record['prediction_2082'] = compute_predictions(data)

    return record


# ══════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════
if __name__ == '__main__':
    sys.stderr.write('Loading all constituency data...\n')
    
    files = sorted(glob.glob(os.path.join(CONST_DIR, '*.json')))
    files = [f for f in files if os.path.basename(f) != 'index.json']
    
    # Build all records
    constituencies = []
    province_stats = defaultdict(lambda: {
        'fptp_seats': 0, 'rsp_fptp_wins': 0, 'total_voters': 0,
        'total_swing': 0, 'total_first_time': 0,
        'rsp_2079_total_fptp_votes': 0, 'total_valid_fptp_votes': 0,
    })
    
    for i, fp in enumerate(files, 1):
        sys.stderr.write(f'\r  Processing {i}/{len(files)}...')
        record = build_constituency_record(fp)
        constituencies.append(record)
        
        # Aggregate province stats
        prov = record.get('province', '')
        ps = province_stats[prov]
        ps['fptp_seats'] += 1
        if record.get('prediction_2082', {}).get('rsp_projected_win'):
            ps['rsp_fptp_wins'] += 1
        ps['total_voters'] += record['voter_demographics']['total_registered_voters']
        ps['total_swing'] += record['voter_demographics']['swing_voters']
        ps['total_first_time'] += record['voter_demographics']['first_time_voters']
        ps['rsp_2079_total_fptp_votes'] += record['election_2079_fptp']['rsp_performance']['votes'] or 0
        ps['total_valid_fptp_votes'] += record['election_2079_fptp']['total_valid_votes'] or 0
    
    sys.stderr.write('\n')
    
    # ── National Summary ──
    total_voters = sum(c['voter_demographics']['total_registered_voters'] for c in constituencies)
    total_swing = sum(c['voter_demographics']['swing_voters'] for c in constituencies)
    total_first_time = sum(c['voter_demographics']['first_time_voters'] for c in constituencies)
    total_rsp_2079 = sum(c['election_2079_fptp']['rsp_performance']['votes'] or 0 for c in constituencies)
    total_valid = sum(c['election_2079_fptp']['total_valid_votes'] or 0 for c in constituencies)
    
    rsp_fptp_wins = [c for c in constituencies if c.get('prediction_2082', {}).get('rsp_projected_win')]
    strong = [c for c in rsp_fptp_wins if c['prediction_2082']['rsp_win_confidence'] == 'STRONG']
    likely = [c for c in rsp_fptp_wins if c['prediction_2082']['rsp_win_confidence'] == 'LIKELY']
    lean = [c for c in rsp_fptp_wins if c['prediction_2082']['rsp_win_confidence'] == 'LEAN']
    tossup = [c for c in rsp_fptp_wins if c['prediction_2082']['rsp_win_confidence'] == 'TOSS-UP']
    
    # Province summaries
    province_summaries = {}
    for prov in sorted(PROVINCE_PR_SEATS.keys()):
        ps = province_stats.get(prov, {})
        province_summaries[prov] = {
            'province_nepali': PROVINCE_NP.get(prov, ''),
            'fptp_seats': ps.get('fptp_seats', 0),
            'pr_seats': PROVINCE_PR_SEATS.get(prov, 0),
            'total_seats': ps.get('fptp_seats', 0) + PROVINCE_PR_SEATS.get(prov, 0),
            'total_voters': ps.get('total_voters', 0),
            'total_swing_voters': ps.get('total_swing', 0),
            'total_first_time_voters': ps.get('total_first_time', 0),
            'rsp_2079_fptp_votes': ps.get('rsp_2079_total_fptp_votes', 0),
            'rsp_2079_fptp_share': round(ps.get('rsp_2079_total_fptp_votes', 0) / ps.get('total_valid_fptp_votes', 1) * 100, 2) if ps.get('total_valid_fptp_votes', 0) > 0 else 0,
            'rsp_fptp_wins_predicted': ps.get('rsp_fptp_wins', 0),
            'rsp_pr_seats_predicted': 2,  # Approximate per province
        }
    
    # ── Build final export ──
    export = {
        '_metadata': {
            'title': 'RSP (Rastriya Swatantra Party) Complete Election Analysis — Nepal 2082',
            'description': 'Comprehensive dataset of all 165 federal constituencies with voter demographics, 2079 election results, census data, path to victory calculations, and 2082 election predictions.',
            'generated_at': datetime.now().isoformat(),
            'source': 'Election Commission of Nepal, Census 2078, RSP Membership Database',
            'generated_by': 'Swing Voter Analysis System',
            'total_constituencies': len(constituencies),
            'data_fields_per_constituency': [
                'id, name, district, province, local_levels',
                'voter_demographics (total, male, female, swing, first_time, age, polling_stations)',
                'age_distribution (raw counts + percentages + youth/senior ratios)',
                'top_communities (all ethnic groups with voter counts + diversity index)',
                'election_2079_fptp (all candidates, party groups, winner, RSP performance, ENP)',
                'election_2079_pr (all party results)',
                'path_to_victory (win_target, capture_rate, difficulty, swing_pool)',
                'census_2078 (caste, religion, language, literacy)',
                'rsp_organization (member count, density)',
                'polling_stations_summary (count, averages)',
                'prediction_2082 (projected votes with adjustment factors)',
            ],
        },
        
        'national_summary': {
            'total_constituencies': 165,
            'total_fptp_seats': 165,
            'total_pr_seats': 110,
            'total_parliamentary_seats': 275,
            'total_registered_voters': total_voters,
            'total_swing_voters': total_swing,
            'swing_voter_pct': round(total_swing / total_voters * 100, 1) if total_voters > 0 else 0,
            'total_first_time_voters': total_first_time,
            'first_time_voter_pct': round(total_first_time / total_voters * 100, 1) if total_voters > 0 else 0,
            'rsp_2079_total_fptp_votes': total_rsp_2079,
            'rsp_2079_national_fptp_share': round(total_rsp_2079 / total_valid * 100, 2) if total_valid > 0 else 0,
        },
        
        'prediction_summary_2082': {
            'rsp_fptp_wins': len(rsp_fptp_wins),
            'rsp_pr_seats': 12,
            'rsp_total_seats': len(rsp_fptp_wins) + 12,
            'confidence_breakdown': {
                'strong': len(strong),
                'likely': len(likely),
                'lean': len(lean),
                'toss_up': len(tossup),
            },
            'fptp_wins_by_province': {
                prov: ps.get('rsp_fptp_wins', 0)
                for prov, ps in province_stats.items()
            },
            'closest_misses': sorted(
                [
                    {
                        'constituency': c['name'],
                        'rsp_projected': c['prediction_2082']['projected_votes_2082']['RSP'],
                        'winner': c['prediction_2082']['projected_winner'],
                        'winner_votes': c['prediction_2082']['projected_winner_votes'],
                        'gap': c['prediction_2082']['projected_votes_2082']['RSP'] - c['prediction_2082']['projected_winner_votes'],
                    }
                    for c in constituencies
                    if not c['prediction_2082']['rsp_projected_win']
                ],
                key=lambda x: x['gap'],
                reverse=True,
            )[:20],
        },
        
        'methodology': {
            'data_sources': {
                'voter_rolls': 'Election Commission of Nepal voter registry — total voters, male/female, age data',
                'election_2079': 'Official EC results for FPTP and PR — all candidates, votes, parties',
                'census_2078': 'Central Bureau of Statistics — caste, religion, language, literacy',
                'swing_voters': 'Derived from voter roll analysis — voters not consistently aligned with one party',
                'first_time_voters': 'Voters aged 18-25 who were not registered in previous elections',
                'communities': 'Surname analysis from voter rolls to identify ethnic/caste composition',
                'rsp_members': 'RSP official membership database',
            },
            'path_to_victory_calculations': {
                'win_target': 'max(winner_2079_votes * 85% * turnout_adjustment, estimated_turnout / ENP)',
                'capture_rate': '(votes_still_needed / swing_pool) * 100',
                'swing_pool': 'Total non-RSP voters available for conversion',
                'enp': '1 / sum(vote_share_i^2) — measures effective competition',
                'difficulty_thresholds': {'leaning_rsp': '<=15%', 'competitive': '<=25%', 'challenging': '<=40%', 'uphill': '>40%'},
            },
            'prediction_2082_model': {
                'description': 'Political trend model factoring in Gen Z revolution, UML collapse, and Rabi/Balen wave',
                'factors': {
                    'gen_z_revolution': {
                        'description': '65% of first-time voters (18-25 age group) projected to vote RSP',
                        'rationale': 'RSP appeals strongly to young, educated, anti-establishment voters. Social media dominance. TikTok/YouTube political engagement. Balen Shah effect on urban youth.',
                        'parameter': 0.65,
                    },
                    'higher_turnout': {
                        'description': '72% turnout (up from ~65% in 2079), with 55% of new turnout going to RSP',
                        'rationale': 'Political excitement around RSP/new politics drives higher participation',
                        'parameter_turnout': 0.72,
                        'parameter_rsp_share_of_boost': 0.55,
                    },
                    'uml_downfall': {
                        'description': 'UML loses 45% of 2079 voters; 30% switch directly to RSP',
                        'rationale': 'Leadership crisis, anti-KP Oli sentiment, corruption scandals, party splits',
                        'parameter_total_loss': 0.45,
                        'parameter_to_rsp': 0.30,
                    },
                    'nc_erosion': {
                        'description': 'NC loses 12% of voters to RSP; total NC loss ~15%',
                        'rationale': 'Anti-incumbency as ruling coalition partner, Deuba fatigue, internal factions',
                        'parameter_to_rsp': 0.12,
                        'parameter_total_loss': 0.15,
                    },
                    'maoist_erosion': {
                        'description': 'Maoist Centre loses 15% to RSP; total loss ~20%',
                        'rationale': 'Prachanda unpopularity, ideological shift of younger cadre base',
                        'parameter_to_rsp': 0.15,
                        'parameter_total_loss': 0.20,
                    },
                    'rabi_balen_urban_wave': {
                        'description': 'Extra 8% of valid votes swing to RSP in urban districts',
                        'rationale': 'Rabi Lamichhane and Balen Shah represent new politics; strongest in cities',
                        'parameter': 0.08,
                        'urban_districts': sorted(list(URBAN_DISTRICTS)),
                    },
                },
            },
        },
        
        'province_summaries': province_summaries,
        
        'constituencies': constituencies,
    }
    
    # Write output
    sys.stderr.write(f'Writing to {OUTPUT_FILE}...\n')
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(export, f, ensure_ascii=False, indent=2)
    
    file_size = os.path.getsize(OUTPUT_FILE) / (1024 * 1024)
    sys.stderr.write(f'Done! File: {os.path.abspath(OUTPUT_FILE)}\n')
    sys.stderr.write(f'Size: {file_size:.1f} MB\n')
    sys.stderr.write(f'Constituencies: {len(constituencies)}\n')
    sys.stderr.write(f'RSP FPTP wins predicted: {len(rsp_fptp_wins)}\n')
    sys.stderr.write(f'RSP total seats: {len(rsp_fptp_wins) + 12}/275\n')
