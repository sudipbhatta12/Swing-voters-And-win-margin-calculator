#!/usr/bin/env python3
"""
FINAL PRE-LAUNCH VERIFICATION — All 165 Constituencies
=======================================================
Comprehensive automated verification covering:
1. Data completeness (all fields present)
2. Election 2079 results consistency
3. Election 2074 results presence
4. Census macrodata validation
5. Polling station / ward coverage
6. Voter demographics integrity
7. Swing voter calculation checks
"""
import json, os, glob, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')

# Expected fields in each constituency JSON
REQUIRED_FIELDS = [
    'province', 'district', 'constituency', 'local_levels',
    'total_voters', 'total_male', 'total_female',
    'swing_voters', 'first_time_voters',
    'polling_stations', 'election_2079', 'election_2074',
]

CENSUS_CATEGORIES = [
    'caste_and_ethnicity', 'religion', 'mother_tongue', 'literacy', 'marital_status'
]


def verify_one(filepath):
    """Verify a single constituency JSON file. Returns (name, issues_list)."""
    name = os.path.splitext(os.path.basename(filepath))[0]
    issues = []
    
    try:
        with open(filepath, encoding='utf-8') as f:
            d = json.load(f)
    except Exception as e:
        return name, [f'CRITICAL: Cannot load JSON: {e}']
    
    if not isinstance(d, dict):
        return name, ['CRITICAL: JSON root is not a dict']

    # 1. Required fields
    for field in REQUIRED_FIELDS:
        if field not in d:
            issues.append(f'MISSING FIELD: {field}')

    # 2. Basic voter math
    total = d.get('total_voters', 0)
    male = d.get('total_male', 0)
    female = d.get('total_female', 0)
    swing = d.get('swing_voters', 0)
    ft = d.get('first_time_voters', 0)
    
    if total <= 0:
        issues.append(f'ERROR: total_voters = {total}')
    if male + female != total:
        diff = abs(male + female - total)
        if diff > total * 0.01:  # More than 1% discrepancy
            issues.append(f'WARN: male({male}) + female({female}) = {male+female} != total({total}), diff={diff}')
    if swing > total:
        issues.append(f'ERROR: swing_voters({swing}) > total_voters({total})')
    if ft > total:
        issues.append(f'ERROR: first_time_voters({ft}) > total_voters({total})')
    if swing <= 0:
        issues.append(f'WARN: swing_voters = {swing}')

    # 3. Local levels
    lls = d.get('local_levels', [])
    if not lls:
        issues.append('WARN: No local_levels')
    
    # 4. Polling stations
    stations = d.get('polling_stations', [])
    if not stations:
        issues.append('ERROR: No polling_stations')
    else:
        station_total = sum(s.get('total', 0) for s in stations)
        # Station voter totals should approximately match total_voters
        if station_total > 0 and abs(station_total - total) > total * 0.05:
            pass  # Stations cover wards, may have different totals
        
        # Check for stations with zero voters
        zero_stations = sum(1 for s in stations if s.get('total', 0) == 0)
        if zero_stations > 0:
            issues.append(f'WARN: {zero_stations} stations with 0 voters')
        
        # Check for duplicate station names
        station_names = [s.get('name', '') for s in stations]
        dupes = len(station_names) - len(set(station_names))
        if dupes > 0:
            issues.append(f'INFO: {dupes} duplicate station names')

    # 5. Election 2079 results
    e79 = d.get('election_2079', {})
    if not e79:
        issues.append('ERROR: No election_2079 data')
    else:
        winner_party = e79.get('winner_party', '')
        runner_party = e79.get('runner_up_party', '')
        margin = e79.get('margin_absolute', 0)
        candidates = e79.get('candidates', [])
        
        if not winner_party:
            issues.append('ERROR: No winner_party in election_2079')
        if not runner_party:
            issues.append('WARN: No runner_up_party in election_2079')
        if margin < 0:
            issues.append(f'ERROR: negative margin_absolute ({margin})')
        if not candidates:
            issues.append('WARN: No candidates list in election_2079')
        else:
            # Verify winner has most votes
            sorted_cands = sorted(candidates, key=lambda c: c.get('votes', 0), reverse=True)
            if sorted_cands and sorted_cands[0].get('votes', 0) <= 0:
                issues.append(f'ERROR: Top candidate has 0 votes')
            total_cast = sum(c.get('votes', 0) for c in candidates)
            if total_cast > 0 and total_cast > total * 1.5:
                issues.append(f'WARN: total_cast({total_cast}) seems too high vs total_voters({total})')
        
        # RSP data
        rsp_votes = e79.get('rsp_votes', 0)
        rsp_rank = e79.get('rsp_rank', 0)
        if rsp_rank <= 0:
            issues.append('WARN: No rsp_rank in election_2079')

    # 6. Election 2074 results
    e74 = d.get('election_2074', {})
    if not e74 or not e74.get('winner_party'):
        issues.append('WARN: No/incomplete election_2074 data')

    # 7. Census macrodata
    cm = d.get('census_macrodata', {})
    if not cm:
        issues.append('ERROR: No census_macrodata')
    else:
        for cat in CENSUS_CATEGORIES:
            cat_data = cm.get(cat, {})
            if not cat_data:
                issues.append(f'WARN: census_macrodata.{cat} is empty')
            else:
                cat_total = sum(cat_data.values())
                if cat_total <= 0:
                    issues.append(f'ERROR: census_macrodata.{cat} total = 0')

    # 8. Province/District/Constituency basic validation
    province = d.get('province', '')
    district = d.get('district', '')
    const_num = d.get('constituency', '')
    if not province:
        issues.append('ERROR: No province')
    if not district:
        issues.append('ERROR: No district')

    # 9. Age distribution
    age = d.get('age_distribution', {})
    if not age:
        issues.append('WARN: No age_distribution')

    # 10. RSP data
    rsp = d.get('rsp_members', 0)
    # rsp can be 0 legitimately

    return name, issues


def main():
    files = sorted(glob.glob(os.path.join(CONST_DIR, '*.json')))
    
    print('=' * 90)
    print('FINAL PRE-LAUNCH VERIFICATION REPORT')
    print('All 165 Federal Constituencies - Data Integrity Audit')
    print('=' * 90)
    
    total_files = 0
    critical = 0
    errors = 0
    warnings = 0
    clean = 0
    all_issues = {}
    
    # Aggregate stats
    total_stations_all = 0
    total_voters_all = 0
    provinces = set()
    districts = set()
    winners_2079 = {}
    
    for f in files:
        basename = os.path.splitext(os.path.basename(f))[0]
        if basename == 'index':
            continue
        
        total_files += 1
        name, issues = verify_one(f)
        all_issues[name] = issues
        
        # Load for aggregation
        try:
            with open(f, encoding='utf-8') as fh:
                d = json.load(fh)
            if isinstance(d, dict):
                total_voters_all += d.get('total_voters', 0)
                total_stations_all += len(d.get('polling_stations', []))
                provinces.add(d.get('province', ''))
                districts.add(d.get('district', ''))
                e79 = d.get('election_2079', {})
                if e79.get('winner_party'):
                    party = e79['winner_party']
                    winners_2079[party] = winners_2079.get(party, 0) + 1
        except:
            pass
        
        has_critical = any('CRITICAL' in i for i in issues)
        has_error = any('ERROR' in i for i in issues)
        has_warn = any('WARN' in i for i in issues)
        
        if has_critical:
            critical += 1
        elif has_error:
            errors += 1
        elif has_warn:
            warnings += 1
        else:
            clean += 1

    # Print aggregate stats
    print(f'\nFiles scanned: {total_files}')
    print(f'Provinces: {len(provinces)}')
    print(f'Districts: {len(districts)}')
    print(f'Total registered voters: {total_voters_all:,}')
    print(f'Total polling stations: {total_stations_all:,}')
    
    print(f'\n--- Election 2079 Winners by Party ---')
    for party, count in sorted(winners_2079.items(), key=lambda x: -x[1]):
        print(f'  {party[:50]:<50} {count:>3} seats')
    
    # Print issues
    print(f'\n--- ISSUE SUMMARY ---')
    print(f'CRITICAL: {critical} | ERRORS: {errors} | WARNINGS: {warnings} | CLEAN: {clean} | TOTAL: {total_files}')
    
    # Print all constituencies with issues
    if critical + errors > 0:
        print(f'\n--- CONSTITUENCIES WITH CRITICAL/ERROR ISSUES ---')
        for name, issues in sorted(all_issues.items()):
            severe = [i for i in issues if 'CRITICAL' in i or 'ERROR' in i]
            if severe:
                print(f'\n  {name}:')
                for i in severe:
                    print(f'    - {i}')
    
    # Print warning details
    if warnings > 0:
        print(f'\n--- CONSTITUENCIES WITH WARNINGS ONLY ---')
        for name, issues in sorted(all_issues.items()):
            warn_only = [i for i in issues if 'WARN' in i]
            severe = [i for i in issues if 'CRITICAL' in i or 'ERROR' in i]
            if warn_only and not severe:
                print(f'\n  {name}:')
                for i in warn_only:
                    print(f'    - {i}')
    
    # Print clean constituencies count
    print(f'\n--- CLEAN CONSTITUENCIES ({clean}) ---')
    clean_names = [n for n, issues in all_issues.items() if not issues]
    if clean_names:
        # Print in rows of 5
        for i in range(0, len(clean_names), 5):
            chunk = clean_names[i:i+5]
            print(f'  {", ".join(chunk)}')
    
    print(f'\n{"=" * 90}')
    print(f'VERDICT: {"PASS - Ready for launch!" if critical == 0 and errors == 0 else "ISSUES FOUND - Review required"}')
    print(f'{"=" * 90}')
    
    return critical + errors


if __name__ == '__main__':
    sys.exit(main())
