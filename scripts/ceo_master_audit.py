#!/usr/bin/env python3
"""
═══════════════════════════════════════════════════════════════════════════
CEO MASTER AUDIT — Nepal Election Data System
═══════════════════════════════════════════════════════════════════════════
Zero-tolerance verification of ALL 165 constituencies.

Checks:
  LAYER 1 — File completeness (JSON + HTML exist for all 165)
  LAYER 2 — JSON schema validation (every required field present)
  LAYER 3 — Arithmetic integrity (voter math, age sums, station sums)
  LAYER 4 — Formula verification (PTV, ENP, win_target, capture_rate)
  LAYER 5 — Election data consistency (2079 + 2074)
  LAYER 6 — Census macrodata presence & sanity
  LAYER 7 — HTML↔JSON cross-check (numbers in HTML match source JSON)
  LAYER 8 — Index.json ↔ Individual JSON sync
  LAYER 9 — Local level mapping consistency
  LAYER 10 — Semantic sanity (difficulty tiers match capture rates)

Output: Per-constituency PASS/FAIL + summary report
"""

import json, os, glob, re, sys, math
from collections import Counter, defaultdict
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
PROJECT_DIR = SCRIPT_DIR.parent
CONST_DIR = PROJECT_DIR / 'website' / 'data' / 'constituencies'
BRIEFING_DIR = PROJECT_DIR / 'briefings'
INDEX_FILE = CONST_DIR / 'index.json'
MAPPING_FILE = PROJECT_DIR / 'website' / 'data' / 'constituency_local_level_mapping.json'

# ── EXPECTED CONSTANTS ──────────────────────────────────────────────
EXPECTED_CONSTITUENCIES = 165
REQUIRED_JSON_FIELDS = [
    'province', 'district', 'constituency', 'local_levels',
    'total_voters', 'total_male', 'total_female',
    'swing_voters', 'first_time_voters', 'average_age',
    'age_distribution', 'top_communities', 'polling_stations',
    'election_2079', 'path_to_victory',
]
ELECTION_2079_FIELDS = [
    'winner_party', 'runner_up_party', 'margin_absolute', 'margin_pct',
    'rsp_votes', 'rsp_vote_share', 'rsp_rank',
]
PTV_FIELDS = [
    'total_voters', 'win_target', 'rsp_base_votes', 'swing_pool',
    'required_capture_rate', 'difficulty', 'enp',
]
VALID_DIFFICULTIES = {'leaning_rsp', 'competitive', 'challenging', 'uphill'}
VALID_PROVINCES = {
    'Koshi Province', 'Madhesh Province', 'Bagmati Province',
    'Gandaki Province', 'Lumbini Province', 'Karnali Province',
    'Sudurpashchim Province',
}

# ── RESULTS COLLECTOR ──────────────────────────────────────────────
results = {}  # constituency_name -> {'errors': [], 'warnings': [], 'checks_passed': int}
global_errors = []
global_warnings = []


def add_error(const, msg):
    results.setdefault(const, {'errors': [], 'warnings': [], 'checks_passed': 0})
    results[const]['errors'].append(msg)

def add_warn(const, msg):
    results.setdefault(const, {'errors': [], 'warnings': [], 'checks_passed': 0})
    results[const]['warnings'].append(msg)

def add_pass(const):
    results.setdefault(const, {'errors': [], 'warnings': [], 'checks_passed': 0})
    results[const]['checks_passed'] += 1


def main():
    print("═" * 90)
    print("  CEO MASTER AUDIT — Nepal Election Data System")
    print("  Zero-Tolerance Verification of All 165 Constituencies")
    print("═" * 90)
    print()

    # ══════════════════════════════════════════════════════════════
    # LAYER 1: FILE COMPLETENESS
    # ══════════════════════════════════════════════════════════════
    print("━" * 70)
    print("LAYER 1: FILE COMPLETENESS")
    print("━" * 70)

    json_files = sorted(f for f in glob.glob(str(CONST_DIR / '*.json'))
                        if os.path.basename(f) != 'index.json')
    html_files = sorted(glob.glob(str(BRIEFING_DIR / '*.html')))

    json_names = {os.path.splitext(os.path.basename(f))[0] for f in json_files}
    html_names = {os.path.splitext(os.path.basename(f))[0].replace('_Briefing', '') for f in html_files}

    print(f"  JSON files found: {len(json_files)}")
    print(f"  HTML briefings found: {len(html_files)}")

    if len(json_files) != EXPECTED_CONSTITUENCIES:
        global_errors.append(f"Expected {EXPECTED_CONSTITUENCIES} JSON files, found {len(json_files)}")
        print(f"  ❌ EXPECTED {EXPECTED_CONSTITUENCIES} JSON FILES, FOUND {len(json_files)}")
    else:
        print(f"  ✅ {EXPECTED_CONSTITUENCIES} JSON files present")

    if len(html_files) != EXPECTED_CONSTITUENCIES:
        global_errors.append(f"Expected {EXPECTED_CONSTITUENCIES} HTML files, found {len(html_files)}")
        print(f"  ❌ EXPECTED {EXPECTED_CONSTITUENCIES} HTML FILES, FOUND {len(html_files)}")
    else:
        print(f"  ✅ {EXPECTED_CONSTITUENCIES} HTML briefings present")

    # JSON without HTML
    missing_html = json_names - html_names
    if missing_html:
        for m in sorted(missing_html):
            global_errors.append(f"JSON exists but no HTML briefing: {m}")
        print(f"  ❌ {len(missing_html)} JSONs without HTML briefing: {sorted(missing_html)[:5]}...")

    # HTML without JSON
    missing_json = html_names - json_names
    if missing_json:
        for m in sorted(missing_json):
            global_errors.append(f"HTML briefing exists but no JSON: {m}")
        print(f"  ❌ {len(missing_json)} HTMLs without JSON data: {sorted(missing_json)[:5]}...")

    # index.json
    if not INDEX_FILE.exists():
        global_errors.append("index.json missing")
        print("  ❌ index.json MISSING")
    else:
        print("  ✅ index.json present")

    print()

    # ══════════════════════════════════════════════════════════════
    # LAYER 2-10: PER-CONSTITUENCY CHECKS
    # ══════════════════════════════════════════════════════════════
    print("━" * 70)
    print("LAYERS 2-10: PER-CONSTITUENCY DEEP VERIFICATION")
    print("━" * 70)

    # Load index.json once
    index_data = {}
    if INDEX_FILE.exists():
        with open(INDEX_FILE, encoding='utf-8') as f:
            idx_list = json.load(f)
        for entry in idx_list:
            idx_id = entry.get('id', entry.get('file', '').replace('.json', ''))
            index_data[idx_id] = entry

    # Load mapping
    mapping = {}
    if MAPPING_FILE.exists():
        with open(MAPPING_FILE, encoding='utf-8') as f:
            mapping = json.load(f)

    total_voters_all = 0
    total_swing_all = 0
    total_stations_all = 0
    provinces_seen = set()
    districts_seen = set()
    winners_2079 = Counter()
    difficulty_dist = Counter()

    for fp in json_files:
        bn = os.path.splitext(os.path.basename(fp))[0]

        try:
            with open(fp, encoding='utf-8') as f:
                d = json.load(f)
        except Exception as e:
            add_error(bn, f"CRITICAL: Cannot parse JSON — {e}")
            continue

        if not isinstance(d, dict):
            add_error(bn, "CRITICAL: JSON root is not a dict")
            continue

        # ── LAYER 2: SCHEMA ──
        for field in REQUIRED_JSON_FIELDS:
            if field not in d:
                add_error(bn, f"MISSING FIELD: {field}")
            else:
                add_pass(bn)

        # Province validation
        province = d.get('province', '')
        if province and province not in VALID_PROVINCES:
            add_error(bn, f"Invalid province: '{province}'")
        elif province:
            add_pass(bn)
            provinces_seen.add(province)

        district = d.get('district', '')
        if district:
            districts_seen.add(district)
        else:
            add_error(bn, "Empty district")

        # ── LAYER 3: ARITHMETIC INTEGRITY ──
        total = d.get('total_voters', 0)
        male = d.get('total_male', 0)
        female = d.get('total_female', 0)
        swing = d.get('swing_voters', 0)
        ft = d.get('first_time_voters', 0)

        # 3a: Male + Female = Total
        if total > 0:
            if male + female != total:
                add_error(bn, f"VOTER MATH: male({male:,}) + female({female:,}) = {male+female:,} ≠ total({total:,})")
            else:
                add_pass(bn)
        else:
            add_error(bn, f"total_voters is {total}")

        # 3b: Swing ≤ Total
        if swing > total and total > 0:
            add_error(bn, f"swing_voters({swing:,}) > total_voters({total:,})")
        elif swing <= 0 and total > 0:
            add_warn(bn, f"swing_voters = {swing}")
        else:
            add_pass(bn)

        # 3c: First-time ≤ Total
        if ft > total and total > 0:
            add_error(bn, f"first_time_voters({ft:,}) > total_voters({total:,})")
        else:
            add_pass(bn)

        # 3d: Age distribution sum
        age = d.get('age_distribution', {})
        if age:
            age_sum = sum(age.values())
            if age_sum > 0 and total > 0:
                ratio = age_sum / total
                if abs(ratio - 1.0) > 0.02:  # 2% tolerance
                    add_warn(bn, f"age_dist sum({age_sum:,}) vs total({total:,}), ratio={ratio:.4f}")
                else:
                    add_pass(bn)

        # 3e: Station voter sums
        stations = d.get('polling_stations', [])
        if stations:
            station_total = sum(s.get('total', 0) for s in stations if isinstance(s, dict))
            if station_total > 0 and total > 0:
                ratio = station_total / total
                if abs(ratio - 1.0) > 0.02:
                    add_warn(bn, f"station_total({station_total:,}) vs total({total:,}), ratio={ratio:.4f}")
                else:
                    add_pass(bn)

            # Per-station male+female check
            for i, s in enumerate(stations):
                if not isinstance(s, dict):
                    continue
                st = s.get('total', 0)
                sm = s.get('male', 0)
                sf = s.get('female', 0)
                if st > 0 and sm + sf != st:
                    add_warn(bn, f"Station #{i+1}: male({sm})+female({sf})={sm+sf} ≠ total({st})")

        total_voters_all += total
        total_swing_all += swing
        total_stations_all += len(stations)

        # ── LAYER 4: FORMULA VERIFICATION ──
        ptv = d.get('path_to_victory', {})
        if ptv:
            for pf in PTV_FIELDS:
                if pf not in ptv:
                    add_error(bn, f"PTV missing field: {pf}")
                else:
                    add_pass(bn)

            ptv_tv = ptv.get('total_voters', 0)
            wt = ptv.get('win_target', 0)
            rsp_base = ptv.get('rsp_base_votes', 0)
            sp = ptv.get('swing_pool', 0)
            cap = ptv.get('required_capture_rate', 0)
            diff = ptv.get('difficulty', '')
            enp = ptv.get('enp', 0)

            # PTV total_voters must match main total_voters
            if ptv_tv != total and total > 0:
                add_error(bn, f"PTV total_voters({ptv_tv:,}) ≠ main total({total:,})")
            else:
                add_pass(bn)

            # ENP should be > 0 and reasonable (1-15)
            if enp <= 0:
                add_error(bn, f"ENP = {enp} (must be > 0)")
            elif enp > 15:
                add_warn(bn, f"ENP = {enp} (unusually high)")
            else:
                add_pass(bn)

            # ENP should NOT be exactly 5.0 for all (old hardcoded bug)
            # We check this at global level later

            # Win target sanity
            if wt <= 0 and total > 0:
                add_error(bn, f"win_target = {wt}")
            elif wt > total:
                add_error(bn, f"win_target({wt:,}) > total_voters({total:,})")
            else:
                add_pass(bn)

            # Capture rate verification
            if sp > 0:
                needed = max(0, wt - rsp_base)
                expected_cap = round(needed / sp * 100, 1) if sp > 0 else 0
                if cap > 0 and abs(cap - expected_cap) > 1.0:
                    add_warn(bn, f"capture_rate={cap}% vs calculated={expected_cap}%")
                else:
                    add_pass(bn)

            # Difficulty tier validation
            if diff and diff not in VALID_DIFFICULTIES:
                add_error(bn, f"Invalid difficulty: '{diff}'")
            else:
                add_pass(bn)
                difficulty_dist[diff] += 1

            # Difficulty ↔ Capture rate consistency
            if diff and cap >= 0:
                if cap < 15 and diff not in ('leaning_rsp', 'competitive'):
                    add_warn(bn, f"cap={cap}% but difficulty='{diff}' (expected leaning_rsp or competitive)")
                elif 15 <= cap < 25 and diff not in ('competitive', 'leaning_rsp'):
                    add_warn(bn, f"cap={cap}% but difficulty='{diff}' (expected competitive)")
                elif 25 <= cap < 40 and diff not in ('challenging', 'competitive'):
                    add_warn(bn, f"cap={cap}% but difficulty='{diff}' (expected challenging)")
                elif cap >= 40 and diff not in ('uphill', 'challenging'):
                    add_warn(bn, f"cap={cap}% but difficulty='{diff}' (expected uphill)")

        # ── LAYER 5: ELECTION DATA ──
        e79 = d.get('election_2079', {})
        if not e79:
            add_error(bn, "No election_2079 data")
        else:
            winner = e79.get('winner_party', '')
            if not winner:
                add_error(bn, "No winner_party in election_2079")
            else:
                add_pass(bn)
                winners_2079[winner] += 1

            candidates = e79.get('candidates', [])
            if candidates:
                total_cast = sum(c.get('votes', 0) for c in candidates)
                if total_cast <= 0:
                    add_error(bn, "Total votes cast = 0 in election_2079")
                else:
                    add_pass(bn)

                # Winner should have most votes
                sorted_cands = sorted(candidates, key=lambda c: c.get('votes', 0), reverse=True)
                if sorted_cands and winner:
                    top_party = sorted_cands[0].get('party', '')
                    if top_party != winner and top_party:
                        add_warn(bn, f"winner_party='{winner}' but top vote-getter party='{top_party}'")

                # RSP data
                rsp_votes = e79.get('rsp_votes', 0)
                rsp_rank = e79.get('rsp_rank', 0)
                rsp_share = e79.get('rsp_vote_share', 0)

                # Verify rsp_rank matches candidates ranking
                if rsp_rank > 0 and candidates:
                    sorted_v = sorted(candidates, key=lambda c: c.get('votes', 0), reverse=True)
                    actual_rsp_rank = None
                    for idx, c in enumerate(sorted_v, 1):
                        if c.get('votes', 0) == rsp_votes and rsp_votes > 0:
                            actual_rsp_rank = idx
                            break
                    if actual_rsp_rank and actual_rsp_rank != rsp_rank:
                        add_warn(bn, f"rsp_rank={rsp_rank} but actual position={actual_rsp_rank}")

            margin_pct = e79.get('margin_pct', 0)
            margin_abs = e79.get('margin_absolute', 0)
            if margin_abs < 0:
                add_error(bn, f"Negative margin_absolute: {margin_abs}")

        # Election 2074
        e74 = d.get('election_2074', {})
        if not e74 or not e74.get('winner_party'):
            add_warn(bn, "No/incomplete election_2074 data")
        else:
            add_pass(bn)

        # ── LAYER 6: CENSUS MACRODATA ──
        census = d.get('census_macrodata', {})
        if not census:
            add_error(bn, "No census_macrodata")
        else:
            for cat in ['caste_and_ethnicity', 'religion', 'mother_tongue', 'literacy']:
                cat_data = census.get(cat, {})
                if not cat_data:
                    add_warn(bn, f"census_macrodata.{cat} empty")
                elif sum(cat_data.values()) <= 0:
                    add_error(bn, f"census_macrodata.{cat} sums to 0")
                else:
                    add_pass(bn)

        # ── LAYER 7: HTML ↔ JSON CROSS-CHECK ──
        briefing_fn = f"{bn}_Briefing.html"
        briefing_fp = BRIEFING_DIR / briefing_fn
        if briefing_fp.exists():
            with open(briefing_fp, 'r', encoding='utf-8') as f:
                html = f.read()

            # Check title matches
            title_match = re.search(r'<title>.*?—\s*(.+?)\s*</title>', html)
            expected_title = f"{district} - {d.get('constituency', '')}"
            if title_match:
                html_title = title_match.group(1).strip()
                if html_title != expected_title:
                    add_warn(bn, f"HTML title='{html_title}' vs expected='{expected_title}'")
                else:
                    add_pass(bn)

            # Check total voters in HTML
            tv_pattern = r'data-i18n="total_voters"[^<]*<.*?stat-value[^>]*>([^<]+)<'
            tv_match = re.search(tv_pattern, html, re.DOTALL)
            if tv_match:
                html_tv = tv_match.group(1).strip().replace(',', '')
                try:
                    html_tv_int = int(html_tv)
                    if html_tv_int != total:
                        add_error(bn, f"HTML total_voters={html_tv_int:,} ≠ JSON total={total:,}")
                    else:
                        add_pass(bn)
                except ValueError:
                    add_warn(bn, f"Cannot parse HTML total_voters: '{tv_match.group(1)}'")

            # Check swing voters in HTML
            sw_pattern = r'data-i18n="swing_voters"[^<]*<.*?stat-value[^>]*>([^<]+)<'
            sw_match = re.search(sw_pattern, html, re.DOTALL)
            if sw_match:
                html_sw = sw_match.group(1).strip().replace(',', '')
                try:
                    html_sw_int = int(html_sw)
                    if html_sw_int != swing:
                        add_error(bn, f"HTML swing_voters={html_sw_int:,} ≠ JSON swing={swing:,}")
                    else:
                        add_pass(bn)
                except ValueError:
                    pass

            # Check difficulty badge in HTML
            diff_badge = re.search(r'data-i18n="difficulty"[^>]*>([^<]+)<', html)
            if diff_badge and ptv:
                html_diff = diff_badge.group(1).strip().lower()
                json_diff = ptv.get('difficulty', '').lower()
                if html_diff != json_diff:
                    add_error(bn, f"HTML difficulty='{html_diff}' ≠ JSON='{json_diff}'")
                else:
                    add_pass(bn)

            # Check ENP in HTML
            enp_match = re.search(r'ENP=(\d+\.?\d*)', html)
            if enp_match and ptv:
                html_enp = float(enp_match.group(1))
                json_enp = ptv.get('enp', 0)
                if json_enp > 0 and abs(html_enp - json_enp) > 0.15:
                    add_error(bn, f"HTML ENP={html_enp} ≠ JSON ENP={json_enp}")
                else:
                    add_pass(bn)

            # Check presence of key HTML sections
            for section_id in ['executive-summary', 'path-to-victory', 'demographics',
                               'election-2079', 'swing-analysis', 'stations', 'strategy']:
                if f'id="{section_id}"' not in html:
                    add_warn(bn, f"HTML section #{section_id} missing")
                else:
                    add_pass(bn)

            # Check Chart.js scripts present
            if 'Chart(' not in html:
                add_warn(bn, "No Chart.js instances in HTML")
            else:
                add_pass(bn)

            # Check language toggle
            if "setLang('ne')" not in html:
                add_warn(bn, "Nepali language toggle missing from HTML")
            else:
                add_pass(bn)

            # Check file size (should be > 50KB for a complete briefing)
            fsize = os.path.getsize(briefing_fp)
            if fsize < 50000:
                add_warn(bn, f"HTML file unusually small: {fsize:,} bytes")
            else:
                add_pass(bn)

        else:
            add_error(bn, f"Briefing HTML not found: {briefing_fn}")

        # ── LAYER 8: INDEX.JSON SYNC ──
        if bn in index_data:
            idx = index_data[bn]
            # Check key fields match
            for field, json_key in [('total_voters', 'total_voters'),
                                     ('total_male', 'total_male'),
                                     ('total_female', 'total_female'),
                                     ('swing_voters', 'swing_voters'),
                                     ('first_time_voters', 'first_time_voters')]:
                idx_val = idx.get(field, None)
                json_val = d.get(json_key, None)
                if idx_val is not None and json_val is not None and idx_val != json_val:
                    add_error(bn, f"INDEX.{field}={idx_val:,} ≠ JSON.{json_key}={json_val:,}")
                elif idx_val is not None:
                    add_pass(bn)

            # Province and district
            if idx.get('province', '') != province:
                add_error(bn, f"INDEX province mismatch")
            if idx.get('district', '') != district:
                add_error(bn, f"INDEX district mismatch")
        else:
            add_warn(bn, "Not found in index.json")

        # ── LAYER 9: LOCAL LEVEL MAPPING ──
        const_num = str(d.get('constituency', ''))
        json_ll = set(d.get('local_levels', []))
        map_ll_data = mapping.get(district, {}).get(const_num, {})
        if map_ll_data:
            map_ll = set(map_ll_data.get('local_level_wards', {}).keys())
            if json_ll and map_ll and json_ll != map_ll:
                extra_json = json_ll - map_ll
                extra_map = map_ll - json_ll
                if extra_json or extra_map:
                    add_warn(bn, f"Local levels mismatch: JSON has {len(json_ll)}, mapping has {len(map_ll)}")

        # ── LAYER 10: SEMANTIC SANITY ──
        # Average age should be reasonable (18-80)
        avg_age = d.get('average_age', 0)
        if avg_age > 0:
            if avg_age < 18 or avg_age > 80:
                add_warn(bn, f"average_age={avg_age} (outside 18-80)")
            else:
                add_pass(bn)

        # Female ratio sanity
        if total > 0:
            fem_ratio = female / total * 100
            if fem_ratio < 30 or fem_ratio > 70:
                add_warn(bn, f"Female ratio={fem_ratio:.1f}% (outside 30-70%)")
            else:
                add_pass(bn)

        # Communities present
        comms = d.get('top_communities', {})
        if not comms:
            add_warn(bn, "No top_communities")
        elif len(comms) < 3:
            add_warn(bn, f"Only {len(comms)} communities (expected 3+)")
        else:
            add_pass(bn)

    # ══════════════════════════════════════════════════════════════
    # GLOBAL CHECKS
    # ══════════════════════════════════════════════════════════════
    print()
    print("━" * 70)
    print("GLOBAL INTEGRITY CHECKS")
    print("━" * 70)

    # Check ENP diversity (old bug: all ENP = 5.0)
    enp_values = []
    for fp in json_files:
        try:
            d = json.load(open(fp, encoding='utf-8'))
            enp = d.get('path_to_victory', {}).get('enp', 0)
            if enp > 0:
                enp_values.append(enp)
        except:
            pass

    unique_enps = len(set(round(e, 1) for e in enp_values))
    if unique_enps <= 3 and len(enp_values) > 50:
        global_errors.append(f"ENP values suspicious: only {unique_enps} unique values across {len(enp_values)} constituencies (possible hardcoded bug)")
        print(f"  ❌ ENP DIVERSITY: Only {unique_enps} unique ENP values — possible hardcoded bug!")
    else:
        print(f"  ✅ ENP diversity: {unique_enps} distinct values across {len(enp_values)} constituencies")

    # Check all 7 provinces represented
    print(f"  {'✅' if len(provinces_seen) == 7 else '❌'} Provinces: {len(provinces_seen)}/7")
    if len(provinces_seen) != 7:
        missing_provs = VALID_PROVINCES - provinces_seen
        global_errors.append(f"Missing provinces: {missing_provs}")

    # District count (Nepal has 77 districts)
    print(f"  {'✅' if len(districts_seen) >= 70 else '⚠'} Districts: {len(districts_seen)}")

    # National voter total sanity (~17-18 million registered voters)
    print(f"  Total registered voters: {total_voters_all:,}")
    if total_voters_all < 10_000_000 or total_voters_all > 25_000_000:
        global_errors.append(f"National voter total suspicious: {total_voters_all:,}")
        print(f"  ❌ National voter total seems wrong")
    else:
        print(f"  ✅ National voter total in expected range")

    print(f"  Total polling stations: {total_stations_all:,}")
    print(f"  Total swing voters: {total_swing_all:,}")

    # Winners distribution
    print(f"\n  Election 2079 seat distribution:")
    for party, count in sorted(winners_2079.items(), key=lambda x: -x[1]):
        print(f"    {party:<40s} {count:>3} seats")

    # Difficulty distribution
    print(f"\n  Difficulty distribution:")
    for diff in ['leaning_rsp', 'competitive', 'challenging', 'uphill']:
        print(f"    {diff:<20s} {difficulty_dist.get(diff, 0):>3}")

    # ══════════════════════════════════════════════════════════════
    # FINAL REPORT
    # ══════════════════════════════════════════════════════════════
    print()
    print("═" * 90)
    print("  FINAL REPORT — PER-CONSTITUENCY STATUS")
    print("═" * 90)

    total_pass = 0
    total_warn_only = 0
    total_error = 0
    total_checks = 0
    constituencies_with_errors = []

    for name in sorted(results.keys()):
        r = results[name]
        errs = len(r['errors'])
        wrns = len(r['warnings'])
        passed = r['checks_passed']
        total_checks += passed + errs

        if errs > 0:
            status = "❌ FAIL"
            total_error += 1
            constituencies_with_errors.append(name)
        elif wrns > 0:
            status = "⚠ WARN"
            total_warn_only += 1
        else:
            status = "✅ PASS"
            total_pass += 1

    # Print summary
    print()
    print(f"  ✅ CLEAN PASS : {total_pass}")
    print(f"  ⚠  WARNINGS  : {total_warn_only}")
    print(f"  ❌ ERRORS     : {total_error}")
    print(f"  ─── TOTAL     : {len(results)}")
    print(f"  Total checks  : {total_checks:,}")

    # Print all errors
    if constituencies_with_errors:
        print()
        print("━" * 70)
        print("CONSTITUENCIES WITH ERRORS (MUST FIX)")
        print("━" * 70)
        for name in constituencies_with_errors:
            r = results[name]
            print(f"\n  ❌ {name}:")
            for e in r['errors']:
                print(f"     🔴 {e}")

    # Print warnings
    warn_only_names = [n for n in sorted(results.keys())
                       if results[n]['warnings'] and not results[n]['errors']]
    if warn_only_names:
        print()
        print("━" * 70)
        print("CONSTITUENCIES WITH WARNINGS (REVIEW)")
        print("━" * 70)
        for name in warn_only_names:
            r = results[name]
            print(f"\n  ⚠ {name}:")
            for w in r['warnings']:
                print(f"     🟡 {w}")

    # Global errors
    if global_errors:
        print()
        print("━" * 70)
        print("SYSTEM-LEVEL ERRORS")
        print("━" * 70)
        for e in global_errors:
            print(f"  🔴 {e}")

    # Final verdict
    print()
    print("═" * 90)
    all_clear = total_error == 0 and len(global_errors) == 0
    if all_clear:
        print("  ✅✅✅ VERDICT: ALL 165 CONSTITUENCIES PASS — READY FOR DELIVERY ✅✅✅")
    else:
        total_issues = total_error + len(global_errors)
        print(f"  ❌❌❌ VERDICT: {total_issues} CRITICAL ISSUES FOUND — NOT READY ❌❌❌")
    print("═" * 90)

    return 0 if all_clear else 1


if __name__ == '__main__':
    sys.exit(main())
