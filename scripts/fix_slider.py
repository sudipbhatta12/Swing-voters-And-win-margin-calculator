"""Fix slider to show dynamic turnout-based values and remove auto-fire on load"""
fp = 'generate_briefings.py'
with open(fp, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Remove Math.max from slider calculation - let the number be purely turnout-based
old_formula = "const winTarget = Math.max(Math.round(WINNER_V * 0.85), Math.round(estTurnout / (ENP + 1)));"
new_formula = "const winTarget = Math.round(estTurnout / (ENP + 1));"

if old_formula in content:
    content = content.replace(old_formula, new_formula)
    print("OK: Removed Math.max from slider formula")
else:
    print("ERROR: Could not find slider formula")

# 2. Remove dispatchEvent so static HTML values are preserved on page load
old_dispatch = "  slider.dispatchEvent(new Event('input'));"
if old_dispatch in content:
    content = content.replace(old_dispatch, "  // Static HTML values shown on load (correct win_target with Option B)")
    print("OK: Removed dispatchEvent (static values preserved on load)")
else:
    print("ERROR: Could not find dispatchEvent")

# 3. Also remove WINNER_V since it's no longer used in slider JS
old_winner = "  const WINNER_V = {elec79.get('winner_votes', 0) or 0};\n"
if old_winner in content:
    content = content.replace(old_winner, "")
    print("OK: Removed unused WINNER_V constant")
else:
    # Try with \r\n
    old_winner_rn = "  const WINNER_V = {elec79.get('winner_votes', 0) or 0};\r\n"
    if old_winner_rn in content:
        content = content.replace(old_winner_rn, "")
        print("OK: Removed unused WINNER_V constant")
    else:
        print("WARN: Could not find WINNER_V line (may have different formatting)")

with open(fp, 'w', encoding='utf-8') as f:
    f.write(content)

print("Done! Slider now shows dynamic turnout-based values.")
print("Static HTML on load still shows correct Option B win_target.")
