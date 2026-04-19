#!/usr/bin/env python3
"""
Deep Edge-Case Bug Hunter
Searches for subtle anomalies in data, translations, and math that standard tests might miss.
"""
import json, os, glob, re

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONST_DIR = os.path.join(SCRIPT_DIR, '..', 'website', 'data', 'constituencies')
GENERATE_PY = os.path.join(SCRIPT_DIR, 'generate_briefings.py')

print("=" * 80)
print("  DEEP EDGE-CASE BUG HUNTER")
print("=" * 80)

# ── 1. Check Translations ──
print("\n[1] Checking translation dictionary (data-i18n)...")
with open(GENERATE_PY, 'r', encoding='utf-8') as f:
    content = f.read()

# Extract all data-i18n tags used in HTML generation
# e.g., data-i18n="Summary"
i18n_tags = set(re.findall(r'data-i18n=\"([^\"]+)\"', content))

# Extract keys from LANG dictionary
lang_match = re.search(r'const LANG\s*=\s*\{\s*ne:\s*\{(.*?)\}\s*\};', content, re.DOTALL)
lang_keys = set()
if lang_match:
    lang_str = lang_match.group(1)
    # Find keys like "Summary": "..." or 'Summary': "..." or Summary: "..."
    for line in lang_str.split('\n'):
        if ':' in line:
            key_part = line.split(':', 1)[0].strip()
            # Remove quotes
            key = key_part.replace('"', '').replace("'", "")
            if key and not key.startswith('//'):
                lang_keys.add(key)

missing = i18n_tags - lang_keys
if missing:
    print(f"  ❌ Found {len(missing)} MISSING translations:")
    for m in sorted(missing):
        print(f"     - {m}")
else:
    print("  ✅ All data-i18n tags have corresponding translation keys.")


# ── 2. Data Anomalies in JSON ──
print("\n[2] Checking 165 JSON files for extreme edge cases...")
files = glob.glob(os.path.join(CONST_DIR, '*.json'))
json_anomalies = []

for fp in sorted(files):
    bn = os.path.basename(fp)
    if bn == 'index.json': continue
    d = json.load(open(fp, encoding='utf-8'))
    
    issues = []
    
    tv = d.get('total_voters', 0)
    
    # Check 1: Turnout > 100% or Valid > Total
    e79 = d.get('election_2079', {})
    valid = e79.get('valid_votes', 0)
    if valid > tv:
        issues.append(f"Valid votes ({valid}) > Total voters ({tv})")
    
    # Check 2: Winner votes > Valid votes
    cands = e79.get('candidates', [])
    top_v = 0
    if cands:
        top_v = max(c.get('votes', 0) for c in cands)
        if top_v > valid:
            issues.append(f"Winner votes ({top_v}) > Total valid votes ({valid})")
            
    # Check 3: Negative votes or zero voters
    if tv <= 0:
        issues.append("Total voters <= 0")
    for c in cands:
        if c.get('votes', 0) < 0:
            issues.append(f"Negative votes for candidate: {c.get('name')}")
            
    # Check 4: Polling stations where total=0 but male/female>0, or total>0 but male=0&female=0
    stations = d.get('polling_stations', [])
    if not stations:
        issues.append("Zero polling stations data")
    else:
        for i, s in enumerate(stations):
            st = s.get('total', 0)
            sm = s.get('male', 0)
            sf = s.get('female', 0)
            if st > 0 and sm == 0 and sf == 0:
                issues.append(f"Station {i} has {st} total but 0 male & 0 female")
            if st == 0 and (sm > 0 or sf > 0):
                issues.append(f"Station {i} has 0 total but male={sm} female={sf}")
                
    # Check 5: Path to victory divide by zero risk
    ptv = d.get('path_to_victory', {})
    enp = ptv.get('enp', -1)
    if enp == -1 or enp <= 0:
        issues.append(f"Invalid or missing ENP: {enp}")
        
    # Check 6: PR valid votes > total voters
    pr_valid = d.get('election_2079_pr', {}).get('total_valid_votes', 0)
    if pr_valid > tv:
        issues.append(f"PR valid votes ({pr_valid}) > Total voters ({tv})")

    if issues:
        json_anomalies.append((bn, issues))

if json_anomalies:
    print(f"  ❌ Found anomalies in {len(json_anomalies)} files:")
    for bn, issues in json_anomalies:
        print(f"     {bn}:")
        for i in issues:
            print(f"       - {i}")
else:
    print("  ✅ No extreme data anomalies found in 165 JSON files.")


# ── 3. Frontend JS Bugs (divide by zero logic) ──
print("\n[3] Checking JS generation for potential runtime errors...")
js_bugs = []
# If SWING_POOL is 0, does the JS crash?
# In generate_briefings.py: const capRate = SWING_POOL > 0 ? (needed / SWING_POOL * 100).toFixed(1) : '0.0';
if "SWING_POOL > 0" not in content:
    js_bugs.append("SWING_POOL divide by zero protection missing.")

# If ENP is calculated, is ENP+1 protected? Yes, it's const winTarget = Math.round(estTurnout / (ENP + 1));
# ENP is theoretically 1 or higher.

if js_bugs:
    print("  ❌ Found potential JS bugs in template:")
    for b in js_bugs:
        print(f"     - {b}")
else:
    print("  ✅ JS template logic looks safe from common math crashes.")

print("\nDONE.")
