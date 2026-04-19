import json, os
consts = ['Kathmandu_1', 'Chitawan_1', 'Kaski_1', 'Jhapa_1', 'Rupandehi_1']
base = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'website', 'data', 'constituencies')
for c in consts:
    d = json.load(open(os.path.join(base, c + '.json'), encoding='utf-8'))
    e = d.get('election_2079', {})
    pr = d.get('election_2079_pr', {})
    print('=== ' + c + ' ===')
    print('  FPTP Winner: ' + str(e.get('winner_party','')) + ' votes=' + str(e.get('winner_votes',0)))
    print('  FPTP Runner: ' + str(e.get('runner_up_party','')) + ' votes=' + str(e.get('runner_up_votes',0)))
    print('  FPTP Margin: ' + str(e.get('margin_absolute',0)))
    print('  FPTP RSP: votes=' + str(e.get('rsp_votes',0)) + ' rank=' + str(e.get('rsp_rank',0)))
    print('  FPTP Total: ' + str(e.get('total_valid_votes',0)) + ' candidates=' + str(e.get('total_candidates',0)))
    top3 = e.get('candidates', [])[:3]
    for t in top3:
        print('    #' + str(t['rank']) + ' ' + str(t['party_abbrev']) + ': ' + str(t['votes']))
    print('  PR Winner: ' + str(pr.get('winner_party','')) + ' votes=' + str(pr.get('winner_votes',0)))
    print('  PR RSP: votes=' + str(pr.get('rsp_votes',0)) + ' rank=' + str(pr.get('rsp_rank',0)))
    pr_top3 = pr.get('top_parties', [])[:3]
    for t in pr_top3:
        print('    #' + str(t['rank']) + ' ' + str(t['party_abbrev']) + ': ' + str(t['votes']))
    print()
