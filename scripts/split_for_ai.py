#!/usr/bin/env python3
"""
Split the comprehensive RSP analysis into smaller AI-friendly files.
Each file is self-contained with enough context to be useful alone.
"""
import json, os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(SCRIPT_DIR, '..', 'RSP_Complete_Analysis_DeepMind.json')
OUT_DIR = os.path.join(SCRIPT_DIR, '..', 'ai_chunks')
os.makedirs(OUT_DIR, exist_ok=True)

with open(SRC, encoding='utf-8') as f:
    data = json.load(f)

constituencies = data['constituencies']
methodology = data['methodology']
national = data['national_summary']
prediction = data['prediction_summary_2082']
provinces_summary = data['province_summaries']

def save(name, obj):
    path = os.path.join(OUT_DIR, name)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    size = os.path.getsize(path) / 1024
    print(f'  {name:<55} {size:>7.0f} KB')


def condense(c):
    """Strip bulky fields from a constituency record, keep all metrics."""
    r = {}
    r['id'] = c['id']
    r['name'] = c['name']
    r['district'] = c['district']
    r['constituency_number'] = c['constituency_number']
    r['province'] = c['province']
    r['local_levels'] = c.get('local_levels', [])
    r['is_urban'] = c.get('is_urban', False)
    r['voter_demographics'] = c.get('voter_demographics', {})
    r['age_distribution'] = c.get('age_distribution', {})

    # Top communities — keep only top 10
    tc = c.get('top_communities', {})
    if tc:
        comms = tc.get('communities', [])[:10]
        r['top_communities'] = {
            'total_ethnic_groups': tc.get('total_ethnic_groups', 0),
            'dominant_community': tc.get('dominant_community', ''),
            'dominant_community_share': tc.get('dominant_community_share', 0),
            'diversity_index': tc.get('diversity_index', 0),
            'top_10': [{'name': x['name'], 'count': x['voter_count'], 'pct': x['percentage']} for x in comms],
        }

    # Election 2079 FPTP — keep summary, drop full candidate list
    e = c.get('election_2079_fptp', {})
    r['election_2079_fptp'] = {
        'total_valid_votes': e.get('total_valid_votes', 0),
        'total_candidates': e.get('total_candidates', 0),
        'turnout_rate': e.get('turnout_rate', 0),
        'winner': e.get('winner', {}),
        'runner_up': e.get('runner_up', {}),
        'margin_absolute': e.get('margin_absolute', 0),
        'margin_pct': e.get('margin_pct', 0),
        'rsp_performance': e.get('rsp_performance', {}),
        'effective_number_of_parties': e.get('effective_number_of_parties', 0),
        'competitiveness': e.get('competitiveness', ''),
        'party_group_summary': e.get('party_group_summary', {}),
        # Top 5 candidates only
        'top_5_candidates': e.get('all_candidates', [])[:5],
    }

    # Election 2079 PR — keep only top 5 parties
    pr = c.get('election_2079_pr', {})
    if pr:
        r['election_2079_pr'] = {
            'total_valid_votes': pr.get('total_valid_votes', 0),
            'total_parties': pr.get('total_parties', 0),
            'winner_party': pr.get('winner_party', ''),
            'top_5_parties': pr.get('party_results', [])[:5],
        }

    r['path_to_victory'] = c.get('path_to_victory', {})

    # Census — keep but compact
    census = c.get('census_2078', {})
    if census:
        r['census_2078'] = {
            'population': census.get('population', 0),
            'male': census.get('male', 0),
            'female': census.get('female', 0),
            'literacy': census.get('literacy', {}),
            # Top 5 castes only
            'top_5_castes': dict(sorted(census.get('caste_ethnicity', {}).items(), key=lambda x: x[1], reverse=True)[:5]),
            'top_3_religions': dict(sorted(census.get('religion', {}).items(), key=lambda x: x[1], reverse=True)[:3]),
            'top_3_languages': dict(sorted(census.get('mother_tongue', {}).items(), key=lambda x: x[1], reverse=True)[:3]),
        }

    r['rsp_organization'] = c.get('rsp_organization', {})
    r['polling_stations_summary'] = c.get('polling_stations_summary', {})
    r['prediction_2082'] = c.get('prediction_2082', {})

    return r


print('Generating AI-friendly data chunks...\n')

# ════════════════════════════════════════════════════════════════════
# FILE 1: Overview + Methodology + All 165 condensed (should be <500KB)
# ════════════════════════════════════════════════════════════════════
condensed = [condense(c) for c in constituencies]

save('01_FULL_CONDENSED.json', {
    '_instructions': 'This file contains ALL 165 constituencies in condensed form (top candidates/communities only). Use this as the primary data source.',
    'national_summary': national,
    'prediction_summary_2082': prediction,
    'methodology': methodology,
    'province_summaries': provinces_summary,
    'constituencies': condensed,
})

# ════════════════════════════════════════════════════════════════════
# FILE 2: RSP Wins Only — detailed (the 77 projected wins)
# ════════════════════════════════════════════════════════════════════
rsp_wins = [c for c in constituencies if c.get('prediction_2082', {}).get('rsp_projected_win')]
rsp_wins.sort(key=lambda c: c['prediction_2082']['projected_margin'], reverse=True)

save('02_RSP_WINS_77_DETAILED.json', {
    '_instructions': 'These are the 77 constituencies where RSP is projected to win FPTP in 2082. Full detail included for strategy analysis.',
    'total_wins': len(rsp_wins),
    'by_confidence': {
        'STRONG': len([c for c in rsp_wins if c['prediction_2082']['rsp_win_confidence'] == 'STRONG']),
        'LIKELY': len([c for c in rsp_wins if c['prediction_2082']['rsp_win_confidence'] == 'LIKELY']),
        'LEAN': len([c for c in rsp_wins if c['prediction_2082']['rsp_win_confidence'] == 'LEAN']),
        'TOSS-UP': len([c for c in rsp_wins if c['prediction_2082']['rsp_win_confidence'] == 'TOSS-UP']),
    },
    'constituencies': [condense(c) for c in rsp_wins],
})

# ════════════════════════════════════════════════════════════════════
# FILE 3: Closest Misses — flippable seats
# ════════════════════════════════════════════════════════════════════
losses = [c for c in constituencies if not c.get('prediction_2082', {}).get('rsp_projected_win')]
losses.sort(key=lambda c: c['prediction_2082']['projected_votes_2082']['RSP'] - c['prediction_2082']['projected_winner_votes'], reverse=True)
closest = losses[:25]

save('03_CLOSEST_MISSES_25.json', {
    '_instructions': 'These 25 seats are the closest losses — RSP almost wins. Extra campaign effort here could flip them. Full detail for strategy.',
    'total_misses': len(closest),
    'constituencies': [condense(c) for c in closest],
})

# ════════════════════════════════════════════════════════════════════
# FILE 4-10: Per Province (7 files)
# ════════════════════════════════════════════════════════════════════
province_map = {}
for c in constituencies:
    prov = c.get('province', 'Unknown')
    if prov not in province_map:
        province_map[prov] = []
    province_map[prov].append(c)

province_names_short = {
    'Koshi Province': 'Koshi',
    'Madhesh Province': 'Madhesh',
    'Bagmati Province': 'Bagmati',
    'Gandaki Province': 'Gandaki',
    'Lumbini Province': 'Lumbini',
    'Karnali Province': 'Karnali',
    'Sudurpashchim Province': 'Sudurpashchim',
}

i = 4
for prov in sorted(province_map.keys()):
    short = province_names_short.get(prov, prov.replace(' Province', ''))
    prov_constits = province_map[prov]
    prov_wins = [c for c in prov_constits if c.get('prediction_2082', {}).get('rsp_projected_win')]
    
    save(f'{i:02d}_PROVINCE_{short.upper()}.json', {
        '_instructions': f'All {len(prov_constits)} constituencies in {prov}. Full detail for province-level strategy.',
        'province': prov,
        'total_constituencies': len(prov_constits),
        'rsp_projected_wins': len(prov_wins),
        'province_summary': provinces_summary.get(prov, {}),
        'constituencies': [condense(c) for c in prov_constits],
    })
    i += 1

# ════════════════════════════════════════════════════════════════════
# FILE 11: Methodology + Prompt (text-friendly)
# ════════════════════════════════════════════════════════════════════
save('11_METHODOLOGY_AND_CONTEXT.json', {
    '_instructions': 'Read this file FIRST. It contains the methodology, political context, and national summary. Then load the constituency data files.',
    'national_summary': national,
    'prediction_summary_2082': prediction,
    'methodology': methodology,
    'province_summaries': provinces_summary,
    'political_context_2082': {
        'gen_z_revolution': 'Nepal youth (18-25) are overwhelmingly anti-establishment. TikTok/YouTube political awakening. First-time voters heavily favor RSP.',
        'uml_downfall': 'CPN-UML under KP Oli in crisis. Corruption, authoritarianism, party splits. Voter base hemorrhaging to RSP.',
        'rabi_lamichhane_rise': 'RSP leader is most popular political figure. Media background, anti-corruption. Represents "new Nepal."',
        'balen_shah_effect': 'Kathmandu Mayor proved new-politics candidates can govern. Ripple effect across urban areas.',
        'nc_maoist_fatigue': 'Ruling coalition (NC + Maoist) failed to deliver. Anti-incumbency strong. Prachanda deeply unpopular.',
    },
})

print(f'\nDone! {i - 4 + 4} files saved to: {os.path.abspath(OUT_DIR)}')
print('\nRECOMMENDED ORDER:')
print('  1. Upload 11_METHODOLOGY_AND_CONTEXT.json first (with the prompt)')
print('  2. Then upload 01_FULL_CONDENSED.json for all 165 seats')
print('  3. Or use 02_RSP_WINS + 03_CLOSEST_MISSES for focused analysis')
print('  4. Use province files (04-10) for regional deep dives')
