"""Fix magic card label for RSP-won seats in generate_briefings.py"""
import re

fp = 'generate_briefings.py'
with open(fp, 'r', encoding='utf-8') as f:
    content = f.read()

# Find the magic card section and replace it
old_block = """    parts.append(f\"\"\"
    <section class="section" id="path-to-victory">
        <h2>{ICO_VICTORY} <span data-i18n="sec_ptv">Path to Victory</span></h2>
        <div class="magic-number-card">
            <div class="magic-label" data-i18n="magic_label">THE MAGIC NUMBER \u2014 Votes Needed to Win</div>
            <div class="magic-value" id="magic-val">{fc(win_target)}</div>
            <div class="magic-sub"><span data-i18n="based_on">Based on</span> <span id="turnout-pct-display">{turnout_rate:.0%}</span> <span data-i18n="turnout">turnout</span> (<span id="turnout-voters-display">{fc(est_turnout)}</span> <span data-i18n="voters">voters</span>), ENP={enp:.1f}</div>
        </div>"""

new_block = """    # Determine if RSP won this seat
    rsp_won_seat = elec79.get('winner_party', '') == 'RSP' or elec79.get('rsp_rank', 0) == 1

    if rsp_won_seat:
        magic_label_en = 'DEFEND TARGET \u2014 Votes to Hold This Seat'
        magic_label_key = 'magic_label_defend'
        magic_card_style = 'background: linear-gradient(135deg, #d1fae5 0%, #a7f3d0 40%, #34d399 100%); border: 2px solid #10b981;'
        magic_text_color = '#065f46'
    else:
        magic_label_en = 'THE MAGIC NUMBER \u2014 Votes Needed to Win'
        magic_label_key = 'magic_label'
        magic_card_style = ''
        magic_text_color = '#92400e'

    parts.append(f\"\"\"
    <section class="section" id="path-to-victory">
        <h2>{ICO_VICTORY} <span data-i18n="sec_ptv">Path to Victory</span></h2>
        <div class="magic-number-card" style="{magic_card_style}">
            <div class="magic-label" data-i18n="{magic_label_key}" style="color:{magic_text_color}">{magic_label_en}</div>
            <div class="magic-value" id="magic-val" style="color:{magic_text_color}">{fc(win_target)}</div>
            <div class="magic-sub" style="color:{magic_text_color};opacity:0.6"><span data-i18n="based_on">Based on</span> <span id="turnout-pct-display">{turnout_rate:.0%}</span> <span data-i18n="turnout">turnout</span> (<span id="turnout-voters-display">{fc(est_turnout)}</span> <span data-i18n="voters">voters</span>), ENP={enp:.1f}</div>
        </div>"""

if old_block in content:
    content = content.replace(old_block, new_block)
    print("OK: Replaced magic card block")
else:
    print("ERROR: Could not find magic card block!")
    # Let's debug
    idx = content.find('magic-number-card')
    if idx >= 0:
        print(f"Found 'magic-number-card' at position {idx}")
        print(f"Surrounding: ...{repr(content[idx-100:idx+200])}...")

# Also add Nepali translation for the defend label
old_nepali = "magic_label: '\u092e\u094d\u092f\u093e\u091c\u093f\u0915 \u0928\u092e\u094d\u092c\u0930"
if old_nepali in content:
    new_nepali = old_nepali.replace(
        "magic_label: '\u092e\u094d\u092f\u093e\u091c\u093f\u0915 \u0928\u092e\u094d\u092c\u0930",
        "magic_label: '\u092e\u094d\u092f\u093e\u091c\u093f\u0915 \u0928\u092e\u094d\u092c\u0930"
    )
    # Just add the defend translation after the existing magic_label line
    content = content.replace(
        "magic_label:",
        "magic_label_defend: '\u0930\u0915\u094d\u0937\u093e \u0932\u0915\u094d\u0937\u094d\u092f \u2014 \u092f\u094b \u0938\u0940\u091f \u0915\u093e\u092f\u092e \u0930\u093e\u0916\u094d\u0928 \u091a\u093e\u0939\u093f\u0928\u0947 \u092e\u0924\u0939\u0930\u0942',\n            magic_label:",
        1  # only first occurrence
    )
    print("OK: Added Nepali defend translation")
else:
    # Find the magic_label translation
    idx = content.find('magic_label')
    if idx >= 0:
        # Find it in the LANG section
        lang_idx = content.find('magic_label', content.find('LANG'))
        if lang_idx >= 0:
            line_end = content.find('\n', lang_idx)
            existing_line = content[lang_idx:line_end]
            print(f"Found translation line: {repr(existing_line[:80])}")
            # Add defend label before it
            content = content[:lang_idx] + "magic_label_defend: '\u0930\u0915\u094d\u0937\u093e \u0932\u0915\u094d\u0937\u094d\u092f \u2014 \u092f\u094b \u0938\u0940\u091f \u0915\u093e\u092f\u092e \u0930\u093e\u0916\u094d\u0928 \u091a\u093e\u0939\u093f\u0928\u0947 \u092e\u0924\u0939\u0930\u0942',\n            " + content[lang_idx:]
            print("OK: Added Nepali defend translation")

with open(fp, 'w', encoding='utf-8') as f:
    f.write(content)

print("Done!")
