#!/usr/bin/env python3
"""
Load brain drain / migration risk data from Nepal_Brain_Drain_LocalLevel_2082.xlsx.

Exports:
    load_brain_drain_data() -> dict with 'districts', 'municipalities', 'provinces'
"""
import re
from pathlib import Path

try:
    import pandas as pd
except ImportError:
    pd = None

# Path to the Excel file (relative to project root)
BRAIN_DRAIN_FILE = Path(__file__).parent.parent / '..' / 'Nepal_Brain_Drain_LocalLevel_2082.xlsx'
# Also check in the folder directory
BRAIN_DRAIN_FILE_ALT = Path(r'C:\Users\Man In Black\Downloads\folder\Nepal_Brain_Drain_LocalLevel_2082.xlsx')

# District name mapping: Excel name -> constituency JSON name
DISTRICT_NAME_MAP = {
    'Nawalparasi W': 'Parasi',
    'Nawalpur': 'Nawalpur',
    'Rukum East': 'Eastern Rukum',
    'Rukum West': 'Western Rukum',
    'Terhathum': 'Terhathum',
    'Chitwan': 'Chitawan',
    'Dhanusha': 'Dhanusa',
    'Kapilvastu': 'Kapilbastu',
    'Nawalparasi East': 'Nawalpur',
    'Nawalparasi West': 'Parasi',
    'Tehrathum': 'Terhathum',
}


def _parse_number(val):
    """Parse a number from strings like '~6,098', '-22,313', '271061', '-1.46%'."""
    if val is None or (isinstance(val, float) and str(val) == 'nan'):
        return 0
    s = str(val).strip()
    # Remove ~ prefix and % suffix
    s = s.lstrip('~').rstrip('%').strip()
    # Remove commas
    s = s.replace(',', '')
    # Remove + prefix
    s = s.lstrip('+')
    try:
        if '.' in s:
            return float(s)
        return int(s)
    except (ValueError, TypeError):
        return 0


def _normalize_district(name):
    """Normalize district name to match constituency JSON names."""
    name = str(name).strip()
    return DISTRICT_NAME_MAP.get(name, name)


def load_brain_drain_data():
    """
    Load all brain drain data from the Excel file.

    Returns dict with:
        'districts': { district_name: { province, pop_2011, pop_2078, change,
                        growth_rate, absentees, absentee_pct, risk, migration_cause } }
        'municipalities': { muni_name: { type, district, province, pop, risk } }
        'provinces': { province_name: { absentee_pct, negative_districts, risk } }
    """
    if pd is None:
        print("  ⚠ pandas not installed, skipping brain drain data")
        return {}

    # Find the Excel file
    filepath = None
    for p in [BRAIN_DRAIN_FILE, BRAIN_DRAIN_FILE_ALT]:
        if p.exists():
            filepath = p
            break
    if filepath is None:
        print(f"  ⚠ Brain drain Excel file not found")
        return {}

    xls = pd.ExcelFile(filepath)
    result = {'districts': {}, 'municipalities': {}, 'provinces': {}}

    # ── Sheet 1: District-Level Data ──
    df = pd.read_excel(xls, sheet_name='District-Level Data', header=None)
    # Find header row (row with 'District' in column 0)
    header_idx = None
    for i in range(min(10, len(df))):
        if str(df.iloc[i, 0]).strip() == 'District':
            header_idx = i
            break

    if header_idx is not None:
        for i in range(header_idx + 1, len(df)):
            row = df.iloc[i]
            district_raw = str(row.iloc[0]).strip() if pd.notna(row.iloc[0]) else ''
            if not district_raw or district_raw == 'nan':
                continue
            district = _normalize_district(district_raw)
            result['districts'][district] = {
                'province': str(row.iloc[1]).strip() if pd.notna(row.iloc[1]) else '',
                'pop_2011': _parse_number(row.iloc[2]),
                'pop_2078': _parse_number(row.iloc[3]),
                'change': _parse_number(row.iloc[4]),
                'growth_rate': _parse_number(row.iloc[5]),
                'absentees': _parse_number(row.iloc[6]),
                'absentee_pct': _parse_number(row.iloc[7]),
                'risk': str(row.iloc[8]).strip() if pd.notna(row.iloc[8]) else 'MODERATE',
                'migration_cause': None,  # Will be filled from Sheet 2
            }

    # ── Sheet 2: High Brain Drain Districts (migration causes) ──
    df2 = pd.read_excel(xls, sheet_name='High Brain Drain Districts', header=None)
    header_idx2 = None
    for i in range(min(10, len(df2))):
        if str(df2.iloc[i, 0]).strip() == 'District':
            header_idx2 = i
            break

    if header_idx2 is not None:
        for i in range(header_idx2 + 1, len(df2)):
            row = df2.iloc[i]
            district_raw = str(row.iloc[0]).strip() if pd.notna(row.iloc[0]) else ''
            if not district_raw or district_raw == 'nan':
                continue
            district = _normalize_district(district_raw)
            cause = str(row.iloc[6]).strip() if pd.notna(row.iloc[6]) else None
            if district in result['districts'] and cause:
                result['districts'][district]['migration_cause'] = cause

    # ── Sheet 3: Municipality-Level Data ──
    df3 = pd.read_excel(xls, sheet_name='Municipality-Level Data', header=None)
    # Find section headers for A (top 20) and B (bottom 10)
    for i in range(len(df3)):
        cell = str(df3.iloc[i, 0]).strip() if pd.notna(df3.iloc[i, 0]) else ''
        if cell == 'Rank':
            # Next rows are data rows until next blank or section
            for j in range(i + 1, len(df3)):
                r = df3.iloc[j]
                muni = str(r.iloc[1]).strip() if pd.notna(r.iloc[1]) else ''
                if not muni or muni == 'nan':
                    break
                result['municipalities'][muni] = {
                    'type': str(r.iloc[2]).strip() if pd.notna(r.iloc[2]) else '',
                    'district': str(r.iloc[3]).strip() if pd.notna(r.iloc[3]) else '',
                    'province': str(r.iloc[4]).strip() if pd.notna(r.iloc[4]) else '',
                    'pop': _parse_number(r.iloc[5]),
                    'risk': str(r.iloc[6]).strip() if pd.notna(r.iloc[6]) else '',
                }

    # Province summary (Section C)
    for i in range(len(df3)):
        cell = str(df3.iloc[i, 0]).strip() if pd.notna(df3.iloc[i, 0]) else ''
        if cell == 'Province' and pd.notna(df3.iloc[i, 1]) and 'No. of Districts' in str(df3.iloc[i, 1]):
            for j in range(i + 1, len(df3)):
                r = df3.iloc[j]
                prov = str(r.iloc[0]).strip() if pd.notna(r.iloc[0]) else ''
                if not prov or prov == 'nan':
                    break
                result['provinces'][prov] = {
                    'num_districts': _parse_number(r.iloc[1]),
                    'total_pop': _parse_number(r.iloc[2]),
                    'absentees': _parse_number(r.iloc[3]),
                    'absentee_pct': _parse_number(r.iloc[4]),
                    'negative_districts_text': str(r.iloc[5]).strip() if pd.notna(r.iloc[5]) else '',
                    'risk': str(r.iloc[6]).strip() if pd.notna(r.iloc[6]) else '',
                }
            break

    xls.close()

    print(f"  ✓ Loaded brain drain data: {len(result['districts'])} districts, "
          f"{len(result['municipalities'])} municipalities, {len(result['provinces'])} provinces")

    return result


if __name__ == '__main__':
    data = load_brain_drain_data()
    print(f"\nDistricts with migration cause:")
    for d, info in sorted(data.get('districts', {}).items()):
        if info.get('migration_cause'):
            print(f"  {d:20s} [{info['risk']:8s}] {info['growth_rate']:+.2f}% → {info['migration_cause']}")
    print(f"\nSample districts:")
    for d in ['Gorkha', 'Kathmandu', 'Ramechhap', 'Chitawan', 'Eastern Rukum']:
        info = data.get('districts', {}).get(d)
        if info:
            print(f"  {d}: risk={info['risk']}, growth={info['growth_rate']:+.2f}%, "
                  f"pop {info['pop_2011']:,}→{info['pop_2078']:,}, "
                  f"absentees={info['absentees']:,} ({info['absentee_pct']}%)")
        else:
            print(f"  {d}: NOT FOUND")
