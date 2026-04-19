#!/usr/bin/env python3
"""
Generate Nepali-language PDF documentation for all 165 constituencies.
Each PDF explains every data point and how it was calculated, in simple Nepali.
"""
import json, os, glob, sys

from fpdf import FPDF

# ── Paths ──────────────────────────────────────────────────────────────
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.join(SCRIPT_DIR, '..')
CONST_DIR  = os.path.join(PROJECT_DIR, 'website', 'data', 'constituencies')
OUTPUT_DIR = os.path.join(PROJECT_DIR, 'nepali_docs')
FONT_PATH  = r'C:\Windows\Fonts\Nirmala.ttc'

os.makedirs(OUTPUT_DIR, exist_ok=True)

# ── Helpers ────────────────────────────────────────────────────────────
def fc(n):
    """Format number with commas."""
    if n is None:
        return '—'
    if isinstance(n, float):
        return f'{n:,.1f}'
    return f'{int(n):,}'


def pct(n):
    """Format percentage."""
    if n is None:
        return '—'
    return f'{n}%'


# Province name mapping
PROVINCE_NP = {
    'Koshi Province': 'कोशी प्रदेश',
    'Madhesh Province': 'मधेश प्रदेश',
    'Bagmati Province': 'बागमती प्रदेश',
    'Gandaki Province': 'गण्डकी प्रदेश',
    'Lumbini Province': 'लुम्बिनी प्रदेश',
    'Karnali Province': 'कर्णाली प्रदेश',
    'Sudurpashchim Province': 'सुदूरपश्चिम प्रदेश',
}

DIFFICULTY_NP = {
    'leaning_rsp': 'RSP तिर झुकेको',
    'competitive': 'प्रतिस्पर्धी',
    'challenging': 'चुनौतीपूर्ण',
    'uphill': 'कठिन',
}


class NepaliPDF(FPDF):
    """Custom PDF class with Nepali font support and consistent styling."""

    def __init__(self, constituency_name):
        super().__init__()
        self.constituency_name = constituency_name
        # Register Nirmala UI (Devanagari TrueType font)
        self.add_font('Nirmala', '', FONT_PATH, uni=True)
        self.add_font('Nirmala', 'B', FONT_PATH, uni=True)
        self.set_auto_page_break(auto=True, margin=20)

    def header(self):
        self.set_font('Nirmala', 'B', 10)
        self.set_text_color(120, 120, 120)
        self.cell(0, 8, f'{self.constituency_name} — तथ्यांक विवरण', ln=True, align='R')
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)

    def footer(self):
        self.set_y(-15)
        self.set_font('Nirmala', '', 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 10, f'पृष्ठ {self.page_no()}', align='C')

    def section_title(self, title):
        """Add a colored section header."""
        self.ln(4)
        self.set_fill_color(227, 108, 9)  # Orange
        self.set_text_color(255, 255, 255)
        self.set_font('Nirmala', 'B', 13)
        self.cell(0, 10, f'  {title}', ln=True, fill=True)
        self.set_text_color(0, 0, 0)
        self.ln(2)

    def sub_title(self, title):
        """Add a sub-section header."""
        self.set_font('Nirmala', 'B', 11)
        self.set_text_color(50, 50, 50)
        self.cell(0, 8, title, ln=True)
        self.set_text_color(0, 0, 0)
        self.ln(1)

    def body_text(self, text):
        """Add normal body text."""
        self.set_font('Nirmala', '', 10)
        self.multi_cell(0, 6, text)
        self.ln(1)

    def key_value(self, key, value):
        """Add a key: value pair on one line."""
        self.set_font('Nirmala', 'B', 10)
        w = self.get_string_width(key + ': ') + 4
        self.cell(w, 6, key + ': ')
        self.set_font('Nirmala', '', 10)
        self.cell(0, 6, str(value), ln=True)

    def formula_box(self, formula_text):
        """Add a formula explanation in a light-blue box."""
        self.set_fill_color(230, 243, 255)
        self.set_font('Nirmala', '', 9)
        self.multi_cell(0, 5.5, f'  गणना: {formula_text}', fill=True)
        self.ln(2)

    def table_row(self, cols, widths, bold=False, fill=False):
        """Draw a table row."""
        style = 'B' if bold else ''
        self.set_font('Nirmala', style, 9)
        if fill:
            self.set_fill_color(240, 240, 240)
        for i, (col, w) in enumerate(zip(cols, widths)):
            align = 'R' if i > 0 else 'L'
            self.cell(w, 7, str(col), border=1, align=align, fill=fill)
        self.ln()


def generate_pdf(filepath):
    """Generate a single constituency PDF."""
    with open(filepath, encoding='utf-8') as f:
        data = json.load(f)

    bn = os.path.splitext(os.path.basename(filepath))[0]
    district = data.get('district', bn.rsplit('_', 1)[0])
    const_num = data.get('constituency', bn.rsplit('_', 1)[-1])
    const_name = f'{district}-{const_num}'
    province = data.get('province', '')
    province_np = PROVINCE_NP.get(province, province)

    # Core data
    total_voters = data.get('total_voters', 0)
    total_male = data.get('total_male', 0)
    total_female = data.get('total_female', 0)
    swing = data.get('swing_voters', 0)
    first_time = data.get('first_time_voters', 0)
    female_ratio = data.get('female_ratio', 0)
    avg_age = data.get('average_age', 0)
    local_levels = data.get('local_levels', [])

    # Election 2079
    e79 = data.get('election_2079', {})
    ptv = data.get('path_to_victory', {})
    pr = data.get('election_2079_pr', {})
    communities = data.get('top_communities', {})
    age_dist = data.get('age_distribution', {})
    census = data.get('census_macrodata', {})
    rsp_members = data.get('rsp_members', {})
    stations = data.get('polling_stations', [])

    # ── Build PDF ──────────────────────────────────────────────────────
    pdf = NepaliPDF(const_name)
    pdf.add_page()

    # ━━ Title Page ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    pdf.ln(15)
    pdf.set_font('Nirmala', 'B', 24)
    pdf.set_text_color(227, 108, 9)
    pdf.cell(0, 15, const_name, ln=True, align='C')
    pdf.set_font('Nirmala', '', 14)
    pdf.set_text_color(80, 80, 80)
    pdf.cell(0, 10, 'निर्वाचन क्षेत्र तथ्यांक विवरण', ln=True, align='C')
    pdf.ln(3)
    pdf.set_font('Nirmala', '', 11)
    pdf.cell(0, 8, f'प्रदेश: {province_np}    |    जिल्ला: {district}    |    निर्वाचन क्षेत्र नं: {const_num}', ln=True, align='C')
    pdf.ln(5)
    pdf.line(40, pdf.get_y(), 170, pdf.get_y())
    pdf.ln(8)

    # Local levels
    if local_levels:
        pdf.set_font('Nirmala', 'B', 11)
        pdf.cell(0, 7, 'स्थानीय तह:', ln=True)
        pdf.set_font('Nirmala', '', 10)
        for ll in local_levels:
            pdf.cell(0, 6, f'  • {ll}', ln=True)
        pdf.ln(3)

    # ━━ Section 1: Voter Overview ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    pdf.section_title('१. मतदाता विवरण')

    pdf.body_text('यो खण्डमा निर्वाचन क्षेत्रमा दर्ता भएका मतदाताहरूको विवरण छ।')

    pdf.key_value('कुल मतदाता', fc(total_voters))
    pdf.key_value('पुरुष मतदाता', fc(total_male))
    pdf.key_value('महिला मतदाता', fc(total_female))
    pdf.key_value('महिला अनुपात', pct(female_ratio))
    pdf.key_value('औसत उमेर', f'{avg_age} वर्ष')
    pdf.key_value('मतदान केन्द्र संख्या', fc(len(stations)))
    pdf.ln(2)

    pdf.formula_box('महिला अनुपात = (महिला मतदाता ÷ कुल मतदाता) × 100')

    # ━━ Section 2: Swing Voters & First-Time ━━━━━━━━━━━━━━━━━━━━━━━━
    pdf.section_title('२. स्विङ मतदाता र नयाँ मतदाता')

    pdf.body_text('स्विङ मतदाता भनेको ती मतदाताहरू हुन् जसले कुनै एक पार्टीलाई स्थिर रूपमा भोट दिँदैनन्। '
                   'नयाँ मतदाता भनेको पहिलो पटक भोट हाल्ने मतदाताहरू हुन्।')

    pdf.key_value('स्विङ मतदाता', fc(swing))
    swing_pct = round(swing / total_voters * 100, 1) if total_voters > 0 else 0
    pdf.key_value('कुल मतदाताको प्रतिशत', pct(swing_pct))
    pdf.key_value('नयाँ (पहिलो पटक) मतदाता', fc(first_time))
    ft_pct = round(first_time / total_voters * 100, 1) if total_voters > 0 else 0
    pdf.key_value('कुल मतदाताको प्रतिशत', pct(ft_pct))
    pdf.ln(2)

    pdf.formula_box(
        'स्विङ मतदाता = कुल मतदाता - (सबै पार्टीका स्थिर/कट्टर समर्थकहरूको जोड)\n'
        '  नयाँ मतदाता = १८-२५ उमेर समूहका दर्ता भएका मतदाता जसले पहिले भोट हालेका छैनन्'
    )

    # ━━ Section 3: Age Distribution ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    if age_dist:
        pdf.section_title('३. उमेर अनुसार मतदाता वितरण')

        pdf.body_text('मतदाताहरूको उमेर समूह अनुसारको वितरण:')

        age_order = ['18-25', '26-35', '36-50', '51-65', '65+']
        age_labels = {
            '18-25': '१८-२५ वर्ष',
            '26-35': '२६-३५ वर्ष',
            '36-50': '३६-५० वर्ष',
            '51-65': '५१-६५ वर्ष',
            '65+': '६५+ वर्ष',
        }
        widths = [60, 40, 40]
        pdf.table_row(['उमेर समूह', 'मतदाता संख्या', 'प्रतिशत'], widths, bold=True, fill=True)
        total_age = sum(age_dist.values()) if age_dist else 1
        for age_key in age_order:
            count = age_dist.get(age_key, 0)
            age_pct = round(count / total_age * 100, 1) if total_age > 0 else 0
            label = age_labels.get(age_key, age_key)
            pdf.table_row([label, fc(count), pct(age_pct)], widths)
        pdf.ln(3)

        pdf.formula_box('प्रतिशत = (उमेर समूहको मतदाता ÷ कुल मतदाता) × 100\n'
                        '  औसत उमेर = सबै मतदाताको उमेरको भारित औसत')

    # ━━ Section 4: Top Communities ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    if communities:
        pdf.section_title('४. प्रमुख समुदाय')

        pdf.body_text('निर्वाचन क्षेत्रमा बसोबास गर्ने प्रमुख समुदायहरू र तिनको मतदाता संख्या:')

        if isinstance(communities, dict):
            sorted_comms = sorted(communities.items(), key=lambda x: x[1], reverse=True)[:15]
        else:
            sorted_comms = [(c.get('name', ''), c.get('count', 0)) for c in communities[:15]]

        widths = [50, 35, 35]
        pdf.table_row(['समुदाय', 'मतदाता संख्या', 'प्रतिशत'], widths, bold=True, fill=True)
        comm_total = sum(v for _, v in sorted_comms)
        for name, count in sorted_comms:
            c_pct = round(count / total_voters * 100, 1) if total_voters > 0 else 0
            pdf.table_row([name, fc(count), pct(c_pct)], widths)
        pdf.ln(3)

        pdf.formula_box('प्रतिशत = (समुदायको मतदाता ÷ कुल मतदाता) × 100\n'
                        '  स्रोत: मतदाता नामावलीबाट थर विश्लेषण')

    # ━━ Section 5: Election 2079 FPTP Results ━━━━━━━━━━━━━━━━━━━━━━━
    pdf.section_title('५. निर्वाचन २०७९ — प्रत्यक्ष (FPTP) नतिजा')

    pdf.body_text('२०७९ सालमा भएको प्रतिनिधि सभा निर्वाचनको प्रत्यक्ष तर्फको नतिजा:')

    winner_name = e79.get('winner_name', '—')
    winner_party = e79.get('winner_party', '—')
    winner_party_np = e79.get('winner_party_np', winner_party)
    winner_votes = e79.get('winner_votes', 0)
    runner_name = e79.get('runner_up_name', '—')
    runner_party = e79.get('runner_up_party', '—')
    runner_party_np = e79.get('runner_up_party_np', runner_party)
    runner_votes = e79.get('runner_up_votes', 0)
    margin_abs = e79.get('margin_absolute', 0)
    margin_pct_val = e79.get('margin_pct', 0)
    total_valid = e79.get('total_valid_votes', 0)
    total_cands = e79.get('total_candidates', 0)

    pdf.key_value('विजेता', f'{winner_name} ({winner_party_np})')
    pdf.key_value('विजेताको मत', fc(winner_votes))
    pdf.key_value('दोस्रो स्थान', f'{runner_name} ({runner_party_np})')
    pdf.key_value('दोस्रो स्थानको मत', fc(runner_votes))
    pdf.key_value('जितको अन्तर', f'{fc(margin_abs)} मत ({pct(margin_pct_val)})')
    pdf.key_value('कुल मान्य मत', fc(total_valid))
    pdf.key_value('कुल उम्मेदवार', fc(total_cands))
    pdf.ln(2)

    # RSP Performance
    pdf.sub_title('RSP को प्रदर्शन:')
    rsp_cand = e79.get('rsp_candidate', '—')
    rsp_votes = e79.get('rsp_votes', 0)
    rsp_share = e79.get('rsp_vote_share', 0)
    rsp_rank = e79.get('rsp_rank', '—')
    gap_abs = e79.get('gap_to_winner_abs', 0)
    gap_pct_val = e79.get('gap_to_winner_pct', 0)

    pdf.key_value('RSP उम्मेदवार', str(rsp_cand))
    pdf.key_value('RSP मत', fc(rsp_votes))
    pdf.key_value('RSP मत हिस्सा', pct(rsp_share))
    pdf.key_value('RSP स्थान', str(rsp_rank))
    pdf.key_value('विजेतासँगको अन्तर', f'{fc(gap_abs)} मत ({pct(gap_pct_val)})')
    pdf.ln(2)

    pdf.formula_box(
        'मत हिस्सा = (RSP मत ÷ कुल मान्य मत) × 100\n'
        '  जितको अन्तर = विजेताको मत - दोस्रो स्थानको मत\n'
        '  विजेतासँगको अन्तर = विजेताको मत - RSP को मत'
    )

    # Candidate table
    candidates = e79.get('candidates', [])
    if candidates:
        pdf.sub_title('सबै उम्मेदवारहरू:')
        widths_c = [10, 55, 40, 30, 25]
        pdf.table_row(['क्र.', 'उम्मेदवार', 'पार्टी', 'मत', 'हिस्सा'], widths_c, bold=True, fill=True)
        for i, c in enumerate(candidates[:20], 1):
            cname = c.get('name', c.get('candidate_name', '—'))
            cparty = c.get('party_np', c.get('party', '—'))
            cvotes = c.get('votes', c.get('total_votes', 0))
            cshare = c.get('vote_share', 0)
            pdf.table_row([str(i), cname, cparty, fc(cvotes), pct(cshare)], widths_c)
        if len(candidates) > 20:
            pdf.set_font('Nirmala', '', 8)
            pdf.cell(0, 5, f'... र {len(candidates) - 20} थप उम्मेदवार', ln=True)
        pdf.ln(3)

    # ━━ Section 6: Election 2079 PR Results ━━━━━━━━━━━━━━━━━━━━━━━━━
    if pr:
        pdf.section_title('६. निर्वाचन २०७९ — समानुपातिक (PR) नतिजा')

        pdf.body_text('समानुपातिक तर्फको मतदान — यसले पार्टीलाई भोट दिने हो, व्यक्तिलाई होइन।')

        pr_total = pr.get('total_valid_votes', 0)
        pr_parties = pr.get('total_parties', 0)
        pr_winner = pr.get('winner_party_np', pr.get('winner_party', '—'))
        pr_winner_votes = pr.get('winner_votes', 0)
        pr_winner_share = pr.get('winner_share', 0)

        pdf.key_value('कुल मान्य मत (PR)', fc(pr_total))
        pdf.key_value('कुल पार्टी संख्या', fc(pr_parties))
        pdf.key_value('सबैभन्दा बढी मत पाउने पार्टी', pr_winner)
        pdf.key_value('सबैभन्दा बढी मत', f'{fc(pr_winner_votes)} ({pct(pr_winner_share)})')
        pdf.ln(2)

        # Top PR parties table
        pr_results = pr.get('party_results', [])
        if pr_results:
            pdf.sub_title('शीर्ष पार्टीहरू (PR):')
            widths_pr = [10, 65, 30, 25]
            pdf.table_row(['क्र.', 'पार्टी', 'मत', 'हिस्सा'], widths_pr, bold=True, fill=True)
            for i, p in enumerate(pr_results[:10], 1):
                pname = p.get('party_np', p.get('party', '—'))
                pvotes = p.get('votes', 0)
                pshare = p.get('vote_share', 0)
                pdf.table_row([str(i), pname, fc(pvotes), pct(pshare)], widths_pr)
            pdf.ln(3)

    # ━━ Section 7: Path to Victory ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    pdf.section_title('७. जित्ने बाटो (Path to Victory)')

    pdf.body_text('यो खण्डमा RSP ले यो सिट जित्न कति मत चाहिन्छ र कसरी गणना गरिएको छ भन्ने विवरण छ।')

    turnout_rate = ptv.get('turnout_rate', 0.65)
    turnout_pct_display = round(turnout_rate * 100, 1) if isinstance(turnout_rate, float) and turnout_rate < 1 else turnout_rate
    estimated_turnout = ptv.get('estimated_turnout', 0)
    win_target = ptv.get('win_target', 0)
    rsp_base = ptv.get('rsp_base_votes', 0)
    swing_pool = ptv.get('swing_pool', 0)
    votes_needed = ptv.get('votes_needed', 0)
    capture_rate = ptv.get('required_capture_rate', 0)
    difficulty = ptv.get('difficulty', '—')
    enp = ptv.get('enp', 0)

    pdf.sub_title('चरण १: मतदान दर अनुमान')
    pdf.key_value('कुल मतदाता', fc(total_voters))
    pdf.key_value('अनुमानित मतदान दर', pct(turnout_pct_display))
    pdf.key_value('अनुमानित मतदान (Turnout)', fc(estimated_turnout))
    pdf.formula_box(f'अनुमानित मतदान = कुल मतदाता × मतदान दर\n'
                    f'  = {fc(total_voters)} × {turnout_pct_display}% = {fc(estimated_turnout)}')
    pdf.ln(1)

    pdf.sub_title('चरण २: जित लक्ष्य (Win Target)')
    pdf.body_text(
        'Win Target भनेको जित्नको लागि चाहिने न्यूनतम मत हो। '
        'यो २०७९ को विजेताले पाएको मतको ८५% मा आधारित छ, '
        'र ENP ले भाग गरिएको न्यूनतम सीमा (floor) बाट तुलना गरिन्छ।'
    )
    pdf.key_value('जित लक्ष्य (Win Target)', fc(win_target))
    pdf.formula_box(
        'Win Target = max(\n'
        '    २०७९ विजेताको मत × ८५% × (मतदान दर ÷ २०७९ मतदान दर),\n'
        '    अनुमानित मतदान ÷ ENP\n'
        '  )\n'
        '  यसले यथार्थवादी लक्ष्य दिन्छ — सैद्धान्तिक न्यूनतम होइन।'
    )
    pdf.ln(1)

    pdf.sub_title('चरण ३: RSP आधार मत')
    pdf.key_value('RSP २०७९ मत (Base)', fc(rsp_base))
    pdf.body_text('यो २०७९ मा RSP ले यो क्षेत्रमा पाएको वास्तविक मत संख्या हो।')
    pdf.ln(1)

    pdf.sub_title('चरण ४: अझै चाहिने मत')
    pdf.key_value('अझै चाहिने मत (Still Needed)', fc(votes_needed))
    pdf.formula_box(f'अझै चाहिने = जित लक्ष्य - RSP आधार मत\n'
                    f'  = {fc(win_target)} - {fc(rsp_base)} = {fc(votes_needed)}\n'
                    '  (यदि ऋणात्मक भयो भने ० राखिन्छ — RSP पहिले नै अगाडि छ)')
    pdf.ln(1)

    pdf.sub_title('चरण ५: स्विङ पूल र क्याप्चर रेट')
    pdf.key_value('स्विङ पूल (Swing Pool)', fc(swing_pool))
    pdf.key_value('क्याप्चर रेट (Capture Rate)', pct(capture_rate))
    pdf.body_text(
        'स्विङ पूल भनेको RSP बाहेक अन्य मतदाता हुन् जसलाई RSP तर्फ ल्याउन सकिन्छ। '
        'क्याप्चर रेट भनेको यो स्विङ पूलको कति प्रतिशत जित्नु पर्छ भन्ने हो।'
    )
    pdf.formula_box(f'क्याप्चर रेट = (अझै चाहिने मत ÷ स्विङ पूल) × 100\n'
                    f'  = ({fc(votes_needed)} ÷ {fc(swing_pool)}) × 100 = {pct(capture_rate)}\n'
                    '  कम प्रतिशत = सजिलो, बढी प्रतिशत = गाह्रो')
    pdf.ln(1)

    pdf.sub_title('चरण ६: कठिनाई स्तर र ENP')
    pdf.key_value('कठिनाई स्तर', DIFFICULTY_NP.get(difficulty, difficulty))
    pdf.key_value('ENP (प्रभावकारी पार्टी संख्या)', str(enp))
    pdf.body_text(
        'कठिनाई स्तर क्याप्चर रेटका आधारमा निर्धारण हुन्छ:\n'
        '  • १५% सम्म = RSP तिर झुकेको\n'
        '  • २५% सम्म = प्रतिस्पर्धी\n'
        '  • ४०% सम्म = चुनौतीपूर्ण\n'
        '  • ४०% भन्दा बढी = कठिन'
    )
    pdf.formula_box(
        'ENP = 1 / (सबै पार्टीको मत हिस्साको वर्गको जोड)\n'
        '  ENP ले बताउँछ कति पार्टी वास्तवमा प्रतिस्पर्धामा छन्।\n'
        '  ENP बढी = बढी प्रतिस्पर्धा, ENP कम = एक/दुई पार्टीको वर्चस्व'
    )

    # ━━ Section 8: Census Macro Data ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    if census:
        pdf.section_title('८. जनगणना तथ्यांक (Census 2078)')

        pdf.body_text('यो तथ्यांक राष्ट्रिय जनगणना २०७८ बाट लिइएको हो। '
                      'यसले क्षेत्रको जात/जनजाति, धर्म, मातृभाषा, र साक्षरता दर देखाउँछ।')

        # Census population
        census_pop = census.get('census_population', 0)
        census_male = census.get('census_pop_male', 0)
        census_female = census.get('census_pop_female', 0)
        if census_pop:
            pdf.key_value('जनगणना जनसंख्या', fc(census_pop))
            pdf.key_value('पुरुष', fc(census_male))
            pdf.key_value('महिला', fc(census_female))
            pdf.ln(2)

        # Literacy
        literacy = census.get('literacy', {})
        if literacy:
            pdf.sub_title('साक्षरता दर:')
            lit_total = literacy.get('total', 0)
            lit_male = literacy.get('male', 0)
            lit_female = literacy.get('female', 0)
            pdf.key_value('कुल साक्षरता', pct(lit_total))
            pdf.key_value('पुरुष', pct(lit_male))
            pdf.key_value('महिला', pct(lit_female))
            pdf.ln(2)

        # Caste/Ethnicity
        caste = census.get('caste_ethnicity', {})
        if caste:
            pdf.sub_title('जात/जनजाति वितरण:')
            sorted_caste = sorted(caste.items(), key=lambda x: x[1], reverse=True)[:10]
            widths_ce = [70, 35, 35]
            pdf.table_row(['जात/जनजाति', 'जनसंख्या', 'प्रतिशत'], widths_ce, bold=True, fill=True)
            ce_total = census_pop if census_pop > 0 else sum(v for _, v in sorted_caste)
            for name, count in sorted_caste:
                ce_pct = round(count / ce_total * 100, 1) if ce_total > 0 else 0
                pdf.table_row([name, fc(count), pct(ce_pct)], widths_ce)
            pdf.ln(3)

        # Religion
        religion = census.get('religion', {})
        if religion:
            pdf.sub_title('धर्म:')
            sorted_rel = sorted(religion.items(), key=lambda x: x[1], reverse=True)[:8]
            widths_r = [70, 35, 35]
            pdf.table_row(['धर्म', 'जनसंख्या', 'प्रतिशत'], widths_r, bold=True, fill=True)
            rel_total = census_pop if census_pop > 0 else sum(v for _, v in sorted_rel)
            for name, count in sorted_rel:
                r_pct = round(count / rel_total * 100, 1) if rel_total > 0 else 0
                pdf.table_row([name, fc(count), pct(r_pct)], widths_r)
            pdf.ln(3)

        # Mother tongue
        tongue = census.get('mother_tongue', {})
        if tongue:
            pdf.sub_title('मातृभाषा:')
            sorted_t = sorted(tongue.items(), key=lambda x: x[1], reverse=True)[:10]
            widths_t = [70, 35, 35]
            pdf.table_row(['भाषा', 'जनसंख्या', 'प्रतिशत'], widths_t, bold=True, fill=True)
            t_total = census_pop if census_pop > 0 else sum(v for _, v in sorted_t)
            for name, count in sorted_t:
                t_pct = round(count / t_total * 100, 1) if t_total > 0 else 0
                pdf.table_row([name, fc(count), pct(t_pct)], widths_t)
            pdf.ln(3)

        pdf.formula_box('स्रोत: राष्ट्रिय जनगणना २०७८ — केन्द्रीय तथ्यांक विभाग\n'
                        '  प्रतिशत = (समूहको जनसंख्या ÷ कुल जनसंख्या) × 100')

    # ━━ Section 9: RSP Members ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    rsp_total = rsp_members.get('total', 0)
    if rsp_total > 0:
        pdf.section_title('९. RSP सदस्य विवरण')
        pdf.key_value('कुल RSP सदस्य', fc(rsp_total))
        pdf.body_text('यो RSP को आधिकारिक सदस्यता डाटाबेसबाट लिइएको हो।')

    # ━━ Section 10: Summary ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    pdf.section_title('१०. सारांश')
    pdf.body_text(
        f'{const_name} मा कुल {fc(total_voters)} मतदाता छन्। '
        f'यसमध्ये {fc(swing)} स्विङ मतदाता र {fc(first_time)} नयाँ मतदाता छन्।\n\n'
        f'२०७९ मा RSP ले {fc(rsp_votes)} मत ({pct(rsp_share)}) पाएको थियो। '
        f'जित लक्ष्य {fc(win_target)} मत हो, त्यसैले अझै {fc(votes_needed)} मत थप चाहिन्छ।\n\n'
        f'यसको लागि स्विङ पूलको {pct(capture_rate)} मात्र जित्नु पर्छ। '
        f'कठिनाई स्तर: {DIFFICULTY_NP.get(difficulty, difficulty)}।'
    )

    # ── Save ───────────────────────────────────────────────────────────
    out_path = os.path.join(OUTPUT_DIR, f'{bn}.pdf')
    pdf.output(out_path)
    return out_path


# ── Main ───────────────────────────────────────────────────────────────
if __name__ == '__main__':
    files = sorted(glob.glob(os.path.join(CONST_DIR, '*.json')))
    files = [f for f in files if os.path.basename(f) != 'index.json']

    # Allow single-file test mode
    if len(sys.argv) > 1:
        target = sys.argv[1]
        files = [f for f in files if target in os.path.basename(f)]
        if not files:
            print(f'No file matching "{target}" found.')
            sys.exit(1)

    print(f'Generating Nepali PDFs for {len(files)} constituencies...')
    print(f'Output folder: {OUTPUT_DIR}\n')

    success = 0
    errors = []
    for i, fp in enumerate(files, 1):
        bn = os.path.splitext(os.path.basename(fp))[0]
        try:
            out = generate_pdf(fp)
            print(f'  [{i:3d}/{len(files)}] ✓ {bn}')
            success += 1
        except Exception as ex:
            print(f'  [{i:3d}/{len(files)}] ✗ {bn}: {ex}')
            errors.append((bn, str(ex)))

    print(f'\nDone! {success}/{len(files)} PDFs generated.')
    if errors:
        print(f'\nErrors ({len(errors)}):')
        for bn, err in errors:
            print(f'  {bn}: {err}')
