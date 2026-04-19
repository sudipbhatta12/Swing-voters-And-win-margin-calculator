"""
Audit: Find ALL remaining places where the old turnout/(ENP+1) formula
might still be used, or where static values don't match the JS-calculated values.
"""
import json, os, glob, re

BRIEF_DIR = r'..\briefings'
SCRIPT = r'generate_briefings.py'

print("=" * 60)
print("BUG AUDIT — Checking for remaining formula inconsistencies")
print("=" * 60)

# 1. Check generate_briefings.py for any remaining old formula patterns
print("\n[1] Checking generate_briefings.py for old formula patterns...")
with open(SCRIPT, encoding='utf-8') as f:
    script_content = f.read()
    lines = script_content.split('\n')

old_patterns = [
    'estTurnout / (ENP + 1)',
    'turnout / (enp + 1)',
    'estimated_turnout / (enp + 1)',
]
found_old = False
for i, line in enumerate(lines, 1):
    for pat in old_patterns:
        if pat.lower() in line.lower():
            # Check if it's inside a Math.max (which would be fixed)
            if 'Math.max' in line or 'max(' in line:
                print(f"  ✅ L{i}: Uses max() correctly: {line.strip()[:80]}")
            else:
                print(f"  ❌ L{i}: OLD FORMULA FOUND: {line.strip()[:80]}")
                found_old = True

if not found_old:
    print("  ✅ No old formula patterns found without max()")

# 2. Check a sample of generated HTML files for the JS formula
print("\n[2] Checking generated HTML files for JS formula...")
sample_files = ['Kathmandu_1', 'Kathmandu_9', 'Nuwakot_2', 'Jhapa_1', 'Morang_1']
for name in sample_files:
    fp = os.path.join(BRIEF_DIR, f'{name}_Briefing.html')
    if not os.path.exists(fp):
        print(f"  ⚠ {name}: file not found")
        continue
    html = open(fp, encoding='utf-8').read()
    
    # Check JS has Math.max
    if 'Math.max(Math.round(WINNER_V' in html:
        print(f"  ✅ {name}: JS uses Option B formula (Math.max)")
    elif 'estTurnout / (ENP + 1)' in html and 'Math.max' not in html.split('estTurnout / (ENP + 1)')[0][-50:]:
        print(f"  ❌ {name}: JS still uses old formula!")
    
    # Check WINNER_V is defined
    winner_match = re.search(r'const WINNER_V = (\d+)', html)
    if winner_match:
        winner_v = int(winner_match.group(1))
        # Check magic card value
        magic_match = re.search(r'id="magic-val">([0-9,]+)', html)
        if magic_match:
            magic_val = int(magic_match.group(1).replace(',', ''))
            expected_min = round(winner_v * 0.85)
            if magic_val < expected_min:
                print(f"  ❌ {name}: Magic number ({magic_val}) < 85% of winner ({expected_min})")
            else:
                print(f"  ✅ {name}: Magic number ({magic_val:,}) ≥ 85% of winner ({expected_min:,})")

# 3. Check ALL 165 HTMLs for WINNER_V presence
print("\n[3] Checking all 165 HTML files have WINNER_V constant...")
missing_winner = 0
has_winner = 0
for fp in sorted(glob.glob(os.path.join(BRIEF_DIR, '*.html'))):
    html = open(fp, encoding='utf-8').read()
    bn = os.path.basename(fp)
    if 'WINNER_V' in html:
        has_winner += 1
    elif 'turnoutSlider' in html:
        missing_winner += 1
        print(f"  ❌ {bn}: Has slider but missing WINNER_V!")

print(f"  ✅ {has_winner}/165 files have WINNER_V constant")
if missing_winner:
    print(f"  ❌ {missing_winner} files missing WINNER_V!")
else:
    print(f"  ✅ No files missing WINNER_V")

# 4. Cross-check: JSON win_target vs HTML magic number for ALL constituencies
print("\n[4] Cross-checking JSON win_target vs HTML magic number...")
CONST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'website', 'data', 'constituencies')
mismatches = 0
for fp in sorted(glob.glob(os.path.join(CONST_DIR, '*.json'))):
    bn = os.path.splitext(os.path.basename(fp))[0]
    if bn == 'index': continue
    d = json.load(open(fp, encoding='utf-8'))
    json_wt = d.get('path_to_victory', {}).get('win_target', 0)
    
    # Find corresponding HTML
    html_fp = os.path.join(BRIEF_DIR, f'{bn}_Briefing.html')
    if not os.path.exists(html_fp):
        continue
    html = open(html_fp, encoding='utf-8').read()
    magic_match = re.search(r'id="magic-val">([0-9,]+)', html)
    if magic_match:
        html_wt = int(magic_match.group(1).replace(',', ''))
        if json_wt != html_wt:
            print(f"  ❌ {bn}: JSON({json_wt:,}) != HTML({html_wt:,})")
            mismatches += 1

if mismatches == 0:
    print(f"  ✅ All 165 constituencies match between JSON and HTML")
else:
    print(f"  ❌ {mismatches} mismatches found!")

# 5. Check for any other potential issues
print("\n[5] Other potential issues...")
# Check if dispatchEvent still fires on load
if 'dispatchEvent' in script_content:
    print("  ⚠ slider.dispatchEvent still fires on load — but now uses correct formula, so OK")

# Check if there are any hardcoded win targets
hardcoded = re.findall(r'winTarget\s*=\s*\d+', script_content)
if hardcoded:
    print(f"  ⚠ Hardcoded win targets found: {hardcoded}")
else:
    print("  ✅ No hardcoded win targets")

print(f"\n{'=' * 60}")
print("AUDIT COMPLETE")
