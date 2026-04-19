#!/usr/bin/env python3
"""
Cross-verify Census Data for 10 Constituencies
================================================
Compares census_macrodata stored in constituency JSONs against the
raw NSO Census data downloaded from the official API.
"""
import json, os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')
NSO_FILE = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'nso_census_data.json')

# 10 diverse constituencies spanning all 7 provinces
TARGETS = [
    'Kathmandu_1',    # Bagmati (capital, urban)
    'Jhapa_1',        # Koshi (Terai, east)
    'Morang_1',       # Koshi (Terai, east)
    'Kaski_1',        # Gandaki (hills, tourism)
    'Bara_4',         # Madhesh (Terai, south)
    'Rupandehi_1',    # Lumbini (Terai, south-west)
    'Sunsari_1',      # Koshi (Terai, east)
    'Dhanusa_1',      # Madhesh (Terai, south)
    'Chitawan_1',     # Bagmati (inner Terai)
    'Lalitpur_1',     # Bagmati (valley)
]


def load_constituency(name):
    """Load constituency JSON and return census_macrodata."""
    path = os.path.join(CONST_DIR, f'{name}.json')
    with open(path, encoding='utf-8') as f:
        d = json.load(f)
    return d


def load_nso_raw():
    """Load the raw NSO census download."""
    with open(NSO_FILE, encoding='utf-8') as f:
        return json.load(f)


def summarize_dict(d, top_n=3):
    """Return top N entries and total from a dict."""
    if not d:
        return [], 0
    total = sum(d.values())
    top = sorted(d.items(), key=lambda x: x[1], reverse=True)[:top_n]
    return top, total


def verify_constituency(name, const_data, nso_raw):
    """Cross-verify a single constituency against NSO source data."""
    district = const_data.get('district', '?')
    const = const_data.get('constituency', '?')
    local_levels = const_data.get('local_levels', [])
    ll_names = []
    if isinstance(local_levels, list) and len(local_levels) > 0:
        if isinstance(local_levels[0], dict):
            ll_names = [ll.get('name', '') for ll in local_levels]
        else:
            ll_names = local_levels

    cm = const_data.get('census_macrodata', {})
    
    result = {
        'name': name,
        'district': district,
        'constituency': const,
        'local_levels': ll_names,
        'has_census_data': bool(cm),
        'categories': {},
        'issues': [],
    }

    if not cm:
        result['issues'].append('NO census_macrodata found')
        return result

    # Check each census category
    for cat_key, cat_label in [
        ('caste_and_ethnicity', 'Caste & Ethnicity'),
        ('religion', 'Religion'),
        ('mother_tongue', 'Mother Tongue'),
        ('literacy', 'Literacy'),
        ('marital_status', 'Marital Status'),
    ]:
        cat_data = cm.get(cat_key, {})
        top, total = summarize_dict(cat_data, 3)
        
        cat_result = {
            'label': cat_label,
            'entries': len(cat_data),
            'total': total,
            'top3': top,
            'status': 'OK' if cat_data else 'MISSING',
        }
        
        # Sanity checks
        if cat_data:
            # Check for reasonable population totals
            if cat_key in ('caste_and_ethnicity', 'religion', 'mother_tongue'):
                if total < 1000:
                    cat_result['status'] = 'WARNING: Very low total'
                    result['issues'].append(f'{cat_label}: suspiciously low total ({total:,})')
                elif total > 5_000_000:
                    cat_result['status'] = 'WARNING: Very high total'
                    result['issues'].append(f'{cat_label}: suspiciously high total ({total:,})')
            
            # Cross-check: caste and religion totals should be roughly equal
            if cat_key == 'religion':
                caste_total = sum(cm.get('caste_and_ethnicity', {}).values())
                if caste_total > 0:
                    pct_diff = abs(total - caste_total) / caste_total * 100
                    if pct_diff > 5:
                        cat_result['status'] = f'WARNING: {pct_diff:.1f}% diff from caste total'
                        result['issues'].append(f'Religion total ({total:,}) differs from Caste total ({caste_total:,}) by {pct_diff:.1f}%')
        
        result['categories'][cat_key] = cat_result

    # Try to cross-reference with NSO raw data
    if nso_raw and district in nso_raw:
        nso_district = nso_raw[district]
        if 'caste_and_ethnicity' in nso_district:
            nso_caste_total = sum(nso_district['caste_and_ethnicity'].values())
            our_caste_total = sum(cm.get('caste_and_ethnicity', {}).values())
            result['nso_district_caste_total'] = nso_caste_total
            result['our_caste_total'] = our_caste_total
            # Our data should be <= district total (since a constituency is part of a district)
            if our_caste_total > nso_caste_total * 1.1:  # 10% tolerance
                result['issues'].append(f'Our caste total ({our_caste_total:,}) exceeds district NSO total ({nso_caste_total:,})')
    
    return result


def main():
    print("=" * 80)
    print("CENSUS DATA CROSS-VERIFICATION REPORT")
    print("10 Constituencies vs NSO Census 2078 Source Data")
    print("=" * 80)
    
    # Load NSO raw data
    nso_raw = {}
    if os.path.exists(NSO_FILE):
        nso_raw = load_nso_raw()
        print(f"\n[OK] Loaded NSO raw data: {len(nso_raw)} entries")
    else:
        print(f"\n[WARN] NSO raw data file not found: {NSO_FILE}")

    results = []
    total_pass = 0
    total_warn = 0
    total_fail = 0

    for name in TARGETS:
        try:
            const_data = load_constituency(name)
            result = verify_constituency(name, const_data, nso_raw)
            results.append(result)
        except Exception as e:
            print(f"\n[FAIL] ERROR loading {name}: {e}")
            total_fail += 1
            continue

    # Print results
    for r in results:
        status_icon = '[OK]' if not r['issues'] else '[WARN]'
        if not r['has_census_data']:
            status_icon = '[FAIL]'
            total_fail += 1
        elif r['issues']:
            total_warn += 1
        else:
            total_pass += 1

        print(f"\n{'─' * 70}")
        print(f"{status_icon} {r['name']} ({r['district']} - {r['constituency']})")
        print(f"  Local Levels: {', '.join(r['local_levels'][:5])}")
        
        for cat_key, cat in r.get('categories', {}).items():
            top_str = ', '.join([f"{k}={v:,}" for k, v in cat['top3']])
            print(f"  {cat['label']:<20} [{cat['status']:<6}] entries={cat['entries']:<4} total={cat['total']:>10,}  top: {top_str}")
        
        if 'nso_district_caste_total' in r:
            print(f"  NSO District Caste Total: {r['nso_district_caste_total']:,} | Our Total: {r['our_caste_total']:,}" +
                  f" ({r['our_caste_total']/r['nso_district_caste_total']*100:.1f}% of district)")
        
        if r['issues']:
            for issue in r['issues']:
                print(f"  >> {issue}")

    # Summary
    print(f"\n{'=' * 70}")
    print(f"SUMMARY: {total_pass} PASS | {total_warn} WARNINGS | {total_fail} FAIL")
    print(f"{'=' * 70}")


if __name__ == '__main__':
    main()
