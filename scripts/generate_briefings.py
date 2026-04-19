#!/usr/bin/env python3
"""
Generate 165 Constituency HTML Briefing Files
=============================================
Reads constituency JSON files from website/data/constituencies/ and generates
standalone, self-contained HTML briefing documents for each constituency.

Usage:
    python scripts/generate_briefings.py

Output:
    Creates briefings/ directory with 165 HTML files.
"""
import json
import os
import sys
from pathlib import Path
from datetime import date
from load_census import load_all_census_data, get_census_data
from load_brain_drain import load_brain_drain_data

# Load Nepali -> English local level name mapping
_NE_EN_MAP_FILE = Path(__file__).parent.parent / 'website' / 'data' / 'nepali_to_english_ll.json'
if _NE_EN_MAP_FILE.exists():
    _NE_EN_MAP = json.load(open(_NE_EN_MAP_FILE, encoding='utf-8'))
else:
    _NE_EN_MAP = {}
    print('  ⚠ nepali_to_english_ll.json not found')

def _ne_to_en(nepali_name):
    """Translate Nepali LL name to its English census equivalent."""
    en = _NE_EN_MAP.get(nepali_name)
    if en:
        return en
    # Strip Nepali suffix and return as-is (fallback)
    for s in [' गाउँपालिका', ' नगरपालिका', ' महानगरपालिका', ' उपमहानगरपालिका']:
        nepali_name = nepali_name.replace(s, '')
    return nepali_name.strip()

# ─── PATHS ──────────────────────────────────────────────────────────────────
SCRIPT_DIR = Path(__file__).parent
PROJECT_DIR = SCRIPT_DIR.parent
DATA_DIR = PROJECT_DIR / "website" / "data" / "constituencies"
OUTPUT_DIR = PROJECT_DIR / "briefings"

# ─── HELPERS ────────────────────────────────────────────────────────────────
def fc(n):
    """Format number with commas."""
    if n is None: return "—"
    return f"{n:,.0f}" if isinstance(n, (int, float)) else str(n)

def pct(part, whole):
    """Return percentage string."""
    if not whole: return "0.0%"
    return f"{part / whole * 100:.1f}%"

def difficulty_color(d):
    if d == 'favorable': return '#10b981'
    if d == 'competitive': return '#f59e0b'
    if d == 'challenging': return '#f97316'
    return '#ef4444'  # difficult

def difficulty_emoji(d):
    if d == 'favorable': return '<span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:#10b981"></span>'
    if d == 'competitive': return '<span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:#f59e0b"></span>'
    if d == 'challenging': return '<span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:#f97316"></span>'
    return '<span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:#ef4444"></span>'

# ─── SVG ICONS (Lucide-style, 18px) ─────────────────────────────────────────
_S = '<svg class="ico" xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
ICO_SUMMARY = f'{_S}<line x1="18" y1="20" x2="18" y2="10"></line><line x1="12" y1="20" x2="12" y2="4"></line><line x1="6" y1="20" x2="6" y2="14"></line></svg>'
ICO_VICTORY = f'{_S}<path d="M22 10v6M2 10l10-5 10 5-10 5z"></path><path d="M6 12v5c3 3 9 3 12 0v-5"></path></svg>'
ICO_DEMO    = f'{_S}<path d="M3 3v18h18"></path><polyline points="18 17 12 11 8 15 3 10"></polyline></svg>'
ICO_COMM    = f'{_S}<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><path d="M23 21v-2a4 4 0 0 0-3-3.87"></path><path d="M16 3.13a4 4 0 0 1 0 7.75"></path></svg>'
ICO_E2079   = f'{_S}<path d="M3 21h18"></path><path d="M3 7v1a3 3 0 0 0 6 0V7"></path><path d="M9 7v1a3 3 0 0 0 6 0V7"></path><path d="M15 7v1a3 3 0 0 0 6 0V7"></path><path d="M6 14v7"></path><path d="M12 14v7"></path><path d="M18 14v7"></path></svg>'
ICO_E2074   = f'{_S}<path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line></svg>'
ICO_SWING   = f'{_S}<polyline points="23 4 23 10 17 10"></polyline><polyline points="1 20 1 14 7 14"></polyline><path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10"></path><path d="M20.49 15a9 9 0 0 1-14.85 3.36L1 14"></path></svg>'
ICO_PIN     = f'{_S}<path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"></path><circle cx="12" cy="10" r="3"></circle></svg>'
ICO_INSIGHT = f'{_S}<circle cx="12" cy="12" r="10"></circle><line x1="12" y1="16" x2="12" y2="12"></line><line x1="12" y1="8" x2="12.01" y2="8"></line></svg>'
ICO_BALLOT  = f'{_S}<rect x="2" y="3" width="20" height="18" rx="2" ry="2"></rect><path d="M9 12l2 2 4-4"></path><line x1="9" y1="7" x2="15" y2="7"></line><line x1="9" y1="17" x2="15" y2="17"></line></svg>'
ICO_CHECK   = f'{_S}<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path><polyline points="22 4 12 14.01 9 11.01"></polyline></svg>'

def zone_class(swing_pct):
    if swing_pct > 18: return 'red'
    if swing_pct > 10: return 'yellow'
    return 'green'

# ─── CSS ────────────────────────────────────────────────────────────────────
CSS = """
.ico { display: inline-block; vertical-align: -0.15em; flex-shrink: 0; }
@keyframes fadeUp { from { opacity:0; transform:translateY(20px); } to { opacity:1; transform:translateY(0); } }
@keyframes slideIn { from { opacity:0; transform:translateX(-10px); } to { opacity:1; transform:translateX(0); } }
@keyframes countUp { from { opacity:0; transform:scale(0.85); } to { opacity:1; transform:scale(1); } }
@keyframes shimmer { 0% { background-position: -200% 0; } 100% { background-position: 200% 0; } }
@keyframes pulse { 0%,100% { opacity:0.6; } 50% { opacity:1; } }
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
html { scroll-behavior: smooth; }
body {
    font-family: 'Inter', 'Mukta', -apple-system, BlinkMacSystemFont, sans-serif;
    background: linear-gradient(180deg, #eef2f7 0%, #e2e8f0 100%); color: #1e293b; line-height: 1.65;
    -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale;
    min-height: 100vh;
}

/* ─ HEADER ─ */
.report-header {
    background: linear-gradient(135deg, #0c1220 0%, #1a2332 40%, #1e3a5f 100%);
    color: white; padding: 3.5rem 2rem 3rem; text-align: center;
    position: relative; overflow: hidden;
}
.report-header::before {
    content: ''; position: absolute; inset: 0;
    background: radial-gradient(ellipse at 20% 80%, rgba(99,102,241,0.12) 0%, transparent 60%),
                radial-gradient(ellipse at 80% 20%, rgba(245,158,11,0.08) 0%, transparent 60%),
                radial-gradient(ellipse at 50% 50%, rgba(56,189,248,0.05) 0%, transparent 70%);
}
.report-header::after {
    content: ''; position: absolute; bottom: 0; left: 0; right: 0; height: 4px;
    background: linear-gradient(90deg, #6366f1, #f59e0b, #10b981, #6366f1);
    background-size: 300% 100%; animation: shimmer 4s linear infinite;
}
.report-header h1 {
    font-size: 2.8rem; font-weight: 900; margin-bottom: 0.5rem;
    letter-spacing: -0.03em; position: relative;
    background: linear-gradient(135deg, #fff 0%, #e2e8f0 100%);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    background-clip: text;
}
.report-header .subtitle {
    font-size: 1.1rem; opacity: 0.75; font-weight: 400;
    position: relative; letter-spacing: 0.01em;
}
.report-header .meta {
    font-size: 0.8rem; opacity: 0.45; margin-top: 0.8rem;
    position: relative; letter-spacing: 0.02em;
}
.difficulty-badge {
    display: inline-block; padding: 0.5rem 1.8rem; border-radius: 2rem;
    font-weight: 700; font-size: 0.9rem; margin-top: 1.2rem;
    position: relative; backdrop-filter: blur(8px);
    text-transform: uppercase; letter-spacing: 0.06em;
}

/* ─ NAV BAR ─ */
.nav-bar {
    background: rgba(255,255,255,0.92); backdrop-filter: blur(20px) saturate(200%);
    -webkit-backdrop-filter: blur(20px) saturate(200%);
    border-bottom: 1px solid rgba(226,232,240,0.7); padding: 0.6rem 1.5rem;
    position: sticky; top: 0; z-index: 100;
    display: flex; justify-content: center; align-items: center;
    box-shadow: 0 4px 30px rgba(0,0,0,0.06);
}
.nav-links {
    display: flex; gap: 0.3rem; flex-wrap: wrap; justify-content: center; align-items: center;
}
.nav-bar a {
    display: inline-flex; align-items: center; gap: 0.4rem;
    padding: 0.55rem 1.1rem; border-radius: 0.6rem;
    font-size: 0.85rem; font-weight: 600; text-decoration: none; color: #64748b;
    transition: all 0.2s ease;
    border: 1.5px solid transparent;
    position: relative;
}
.nav-bar a:hover {
    background: linear-gradient(135deg, rgba(99,102,241,0.08), rgba(99,102,241,0.04));
    color: #4338ca; border-color: rgba(99,102,241,0.2);
    transform: translateY(-1px);
}
.nav-bar a:active { transform: translateY(0); }
.lang-toggle {
    position: absolute; right: 1.2rem;
    display: flex; border-radius: 0.5rem; overflow: hidden;
    background: #f1f5f9; border: 1.5px solid #e2e8f0; flex-shrink: 0;
}
.lang-btn {
    padding: 0.4rem 1rem; border: none; background: transparent;
    cursor: pointer; color: #64748b; transition: all 0.25s ease;
    font-weight: 700; font-size: 0.82rem; font-family: 'Inter', sans-serif;
}
.lang-btn:hover { color: #334155; background: rgba(0,0,0,0.03); }
.lang-btn.active {
    background: linear-gradient(135deg, #4338ca, #6366f1); color: white;
    box-shadow: 0 2px 8px rgba(99,102,241,0.35);
}

/* ─ LAYOUT ─ */
.container { max-width: 1200px; margin: 0 auto; padding: 1.5rem; }
.section {
    background: white; border-radius: 20px; padding: 2.2rem 2.5rem; margin-bottom: 1.2rem;
    box-shadow: 0 1px 3px rgba(0,0,0,0.04), 0 8px 24px rgba(0,0,0,0.03);
    border: 1px solid rgba(226,232,240,0.6);
    opacity: 0; animation: fadeUp 0.5s ease-out forwards;
    transition: box-shadow 0.3s ease, transform 0.3s ease;
}
.section:hover { box-shadow: 0 8px 32px rgba(0,0,0,0.07); transform: translateY(-1px); }
.section:nth-child(1) { animation-delay: 0.05s; }
.section:nth-child(2) { animation-delay: 0.08s; }
.section:nth-child(3) { animation-delay: 0.11s; }
.section:nth-child(4) { animation-delay: 0.14s; }
.section:nth-child(5) { animation-delay: 0.17s; }
.section:nth-child(6) { animation-delay: 0.20s; }
.section:nth-child(7) { animation-delay: 0.23s; }
.section:nth-child(8) { animation-delay: 0.26s; }
.section h2 {
    font-size: 1.45rem; font-weight: 800; margin-bottom: 1.4rem;
    display: flex; align-items: center; gap: 0.5rem;
    padding-bottom: 0.8rem;
    border-bottom: 3px solid; border-image: linear-gradient(90deg, #6366f1, #a78bfa, transparent) 1;
    letter-spacing: -0.01em;
}
.section h3 { font-size: 1.1rem; font-weight: 700; margin: 1.4rem 0 0.8rem; color: #334155; }

/* ─ CARDS ─ */
.card-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; }
.stat-card {
    padding: 1.5rem 1.3rem; border-radius: 16px;
    background: linear-gradient(135deg, #fafbfc 0%, #f8fafc 100%);
    border: 1px solid #e8ecf1;
    text-align: center; transition: all 0.3s cubic-bezier(0.4,0,0.2,1);
    position: relative; overflow: hidden;
}
.stat-card::before {
    content: ''; position: absolute; top: 0; left: 0; right: 0; height: 3px;
    background: linear-gradient(90deg, #e2e8f0, #cbd5e1);
    transition: all 0.3s ease;
}
.stat-card:hover {
    transform: translateY(-4px); box-shadow: 0 12px 32px rgba(0,0,0,0.08);
    border-color: transparent;
}
.stat-card:hover::before { height: 3px; }
.accent-blue::before { background: linear-gradient(90deg, #3b82f6, #60a5fa) !important; }
.accent-orange::before { background: linear-gradient(90deg, #f97316, #fb923c) !important; }
.accent-green::before { background: linear-gradient(90deg, #10b981, #34d399) !important; }
.accent-purple::before { background: linear-gradient(90deg, #8b5cf6, #a78bfa) !important; }
.accent-red::before { background: linear-gradient(90deg, #ef4444, #f87171) !important; }
.stat-label {
    font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.08em;
    color: #64748b; font-weight: 700;
}
.stat-value {
    font-size: 2.1rem; font-weight: 900; margin: 0.4rem 0 0.2rem;
    font-variant-numeric: tabular-nums; letter-spacing: -0.03em;
}
.stat-sub { font-size: 0.78rem; color: #94a3b8; }
.accent-blue .stat-value { color: #2563eb; }
.accent-orange .stat-value { color: #ea580c; }
.accent-green .stat-value { color: #059669; }
.accent-purple .stat-value { color: #7c3aed; }
.accent-red .stat-value { color: #dc2626; }

/* ─ INFO GRID ─ */
.info-grid {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 0.5rem; margin-top: 1.2rem; padding-top: 1rem; border-top: 1px solid #f1f5f9;
}
.info-item {
    display: flex; justify-content: space-between; padding: 0.65rem 1rem;
    background: #f8fafc; border-radius: 10px; transition: all 0.2s;
    border-left: 3px solid transparent;
}
.info-item:hover { background: #f1f5f9; border-left-color: #6366f1; }
.info-label { color: #64748b; font-size: 0.82rem; font-weight: 500; }
.info-value { font-weight: 700; font-size: 0.88rem; }

/* ─ MAGIC CARD ─ */
.magic-number-card {
    text-align: center; padding: 3rem 2rem; border-radius: 20px;
    background: linear-gradient(135deg, #fef3c7 0%, #fde68a 40%, #fbbf24 100%);
    border: 2px solid #f59e0b; position: relative; overflow: hidden;
    box-shadow: 0 8px 32px rgba(245,158,11,0.15);
}
.magic-number-card::before {
    content: ''; position: absolute; inset: 0;
    background: radial-gradient(ellipse at 30% 20%, rgba(255,255,255,0.4) 0%, transparent 60%);
}
.magic-number-card::after {
    content: ''; position: absolute; top: -50%; right: -30%; width: 80%; height: 80%;
    background: radial-gradient(circle, rgba(255,255,255,0.15) 0%, transparent 60%);
}
.magic-label {
    font-size: 0.8rem; font-weight: 800; text-transform: uppercase;
    letter-spacing: 0.14em; color: #92400e; position: relative;
}
.magic-value {
    font-size: 3.8rem; font-weight: 900; color: #92400e; margin: 0.2rem 0;
    letter-spacing: -0.04em; position: relative;
    text-shadow: 0 2px 4px rgba(146,64,14,0.1);
}
.magic-sub { font-size: 0.85rem; color: #92400e; opacity: 0.6; position: relative; font-weight: 500; }

/* ─ TURNOUT SLIDER ─ */
.turnout-slider-wrap {
    margin-top: 1.5rem; padding: 1.4rem 1.8rem; border-radius: 16px;
    background: linear-gradient(135deg, #fffbeb 0%, #fef3c7 100%);
    border: 1.5px solid #fde68a; position: relative;
    box-shadow: 0 2px 12px rgba(245,158,11,0.08);
}
.turnout-slider-header {
    display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.8rem;
}
.turnout-slider-label {
    font-size: 0.78rem; font-weight: 700; color: #92400e;
    text-transform: uppercase; letter-spacing: 0.06em;
}
.turnout-slider-value {
    font-size: 1.6rem; font-weight: 900; color: #b45309;
    min-width: 65px; text-align: right;
}
input[type=range].turnout-range {
    -webkit-appearance: none; appearance: none; width: 100%; height: 10px;
    background: linear-gradient(90deg, #fde68a, #fbbf24); border-radius: 5px;
    outline: none; cursor: pointer;
}
input[type=range].turnout-range::-webkit-slider-thumb {
    -webkit-appearance: none; appearance: none; width: 28px; height: 28px;
    background: linear-gradient(135deg, #f59e0b, #d97706); border-radius: 50%;
    cursor: grab; box-shadow: 0 3px 12px rgba(217,119,6,0.4);
    border: 3px solid #fff; transition: transform 0.15s, box-shadow 0.15s;
}
input[type=range].turnout-range::-webkit-slider-thumb:hover {
    transform: scale(1.15); box-shadow: 0 4px 16px rgba(217,119,6,0.5);
}
input[type=range].turnout-range::-webkit-slider-thumb:active { cursor: grabbing; transform: scale(0.95); }
input[type=range].turnout-range::-moz-range-thumb {
    width: 28px; height: 28px; background: linear-gradient(135deg, #f59e0b, #d97706);
    border-radius: 50%; cursor: grab; box-shadow: 0 3px 12px rgba(217,119,6,0.4);
    border: 3px solid #fff;
}
.turnout-results {
    display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.8rem; margin-top: 1.2rem;
}
.turnout-result-item {
    text-align: center; background: rgba(255,255,255,0.6); border-radius: 12px;
    padding: 0.8rem 0.5rem; border: 1px solid rgba(253,230,138,0.5);
}
.turnout-result-item .tr-label {
    font-size: 0.7rem; color: #92400e; text-transform: uppercase;
    letter-spacing: 0.05em; font-weight: 600;
}
.turnout-result-item .tr-value { font-size: 1.2rem; font-weight: 900; color: #92400e; }

/* ─ PROGRESS ─ */
.progress-container { margin-top: 1.5rem; }
.progress-labels {
    display: flex; justify-content: space-between;
    font-size: 0.8rem; color: #64748b; margin-bottom: 0.5rem; font-weight: 500;
}
.progress-bar {
    height: 28px; background: #e2e8f0; border-radius: 14px; overflow: hidden;
    box-shadow: inset 0 2px 4px rgba(0,0,0,0.06);
}
.progress-fill {
    height: 100%; background: linear-gradient(90deg, #f97316, #ea580c, #dc2626);
    border-radius: 14px; transition: width 1s cubic-bezier(0.4,0,0.2,1); min-width: 4px;
    box-shadow: 0 2px 8px rgba(234,88,12,0.3);
    position: relative;
}
.progress-fill::after {
    content: ''; position: absolute; inset: 0;
    background: linear-gradient(90deg, transparent, rgba(255,255,255,0.15), transparent);
    background-size: 200% 100%; animation: shimmer 2s linear infinite;
}

/* ─ CHARTS / TABLES ─ */
.chart-row { display: flex; gap: 1.5rem; flex-wrap: wrap; }
.chart-container { flex: 1; min-width: 280px; }
.table-scroll { overflow-x: auto; border-radius: 12px; border: 1px solid #e8ecf1; }
.data-table { width: 100%; border-collapse: collapse; font-size: 0.86rem; }
.data-table th {
    cursor: pointer; user-select: none;
    background: linear-gradient(180deg, #f8fafc, #f1f5f9); padding: 0.8rem 0.9rem; text-align: left;
    font-weight: 700; color: #475569; font-size: 0.72rem;
    text-transform: uppercase; letter-spacing: 0.05em;
    border-bottom: 2px solid #e2e8f0; white-space: nowrap;
    position: relative; padding-right: 1.5rem;
}
.data-table th:hover { background: #eef2f7; color: #1e293b; }
.data-table th::after {
    content: '⇅'; position: absolute; right: 0.4rem; top: 50%;
    transform: translateY(-50%); font-size: 0.6rem; opacity: 0.3;
}
.data-table th.sort-asc::after { content: '▲'; opacity: 0.8; color: #6366f1; }
.data-table th.sort-desc::after { content: '▼'; opacity: 0.8; color: #6366f1; }
.data-table td {
    padding: 0.6rem 0.9rem; border-bottom: 1px solid #f1f5f9;
    transition: background 0.15s;
}
.data-table tr:hover td { background: #fafbfc; }
.data-table .num { text-align: right; font-variant-numeric: tabular-nums; }
.data-table th.num { text-align: right; }
.data-table .highlight { color: #ea580c; font-weight: 800; }
.hidden-row { display: none; }
.btn-expand { display: block; width: 100%; padding: 0.8rem; margin-top: 1rem; border: 1px dashed #cbd5e1; border-radius: 8px; background: transparent; color: #475569; font-weight: 600; cursor: pointer; transition: all 0.2s; text-align: center; }
.btn-expand:hover { background: #f1f5f9; color: #334155; border-color: #94a3b8; }
.mini-bar { width: 110px; height: 10px; background: #e2e8f0; border-radius: 5px; overflow: hidden; }
.mini-fill {
    height: 100%; background: linear-gradient(90deg, #818cf8, #6366f1);
    border-radius: 5px; transition: width 0.5s;
}
.zone-badge {
    display: inline-block; padding: 0.2rem 0.7rem; border-radius: 1rem;
    font-size: 0.72rem; font-weight: 700; letter-spacing: 0.02em;
}
.zone-green { background: #d1fae5; color: #065f46; }
.zone-yellow { background: #fef3c7; color: #92400e; }
.zone-red { background: #fee2e2; color: #991b1b; }

/* ─ INSIGHTS ─ */
.insight-box {
    display: flex; gap: 0.8rem; padding: 1.1rem 1.4rem;
    background: linear-gradient(135deg, #eff6ff, #f0f9ff);
    border-left: 4px solid #6366f1;
    border-radius: 0 14px 14px 0; align-items: flex-start; margin-top: 1rem;
    transition: all 0.25s ease; font-size: 0.92rem; line-height: 1.6;
}
.insight-box:hover { transform: translateX(6px); box-shadow: 0 4px 16px rgba(99,102,241,0.08); }
.insight-icon { font-size: 1.3rem; flex-shrink: 0; }

/* ─ SES BARS ─ */
.ses-bars-container { margin-top: 1.4rem; }
.ses-bars-container h3 { margin-bottom: 1rem; }
.ses-row {
    display: flex; align-items: center; gap: 0.8rem; margin-bottom: 0.7rem;
    padding: 0.4rem 0; transition: all 0.2s;
}
.ses-row:hover { transform: translateX(4px); }
.ses-label { width: 150px; font-size: 0.82rem; color: #475569; flex-shrink: 0; font-weight: 500; }
.ses-bar-wrap {
    flex: 1; background: #e8ecf1; border-radius: 8px; height: 22px; overflow: hidden;
    box-shadow: inset 0 1px 3px rgba(0,0,0,0.06);
}
.ses-bar {
    height: 100%; border-radius: 8px; transition: width 0.8s cubic-bezier(0.4,0,0.2,1);
    min-width: 3px; position: relative;
}
.ses-bar::after {
    content: ''; position: absolute; inset: 0;
    background: linear-gradient(180deg, rgba(255,255,255,0.25) 0%, transparent 100%);
    border-radius: 8px;
}
.ses-val {
    width: 52px; text-align: right; font-weight: 800; font-size: 0.88rem;
    color: #1e293b; flex-shrink: 0;
}

/* ─ CENSUS NOTE ─ */
.census-note {
    display: flex; align-items: flex-start; gap: 0.6rem;
    padding: 0.8rem 1rem; border-radius: 10px;
    background: #f8fafc; border: 1px solid #e2e8f0;
    font-size: 0.78rem; color: #64748b; line-height: 1.5;
    grid-column: 1/-1;
}
.census-note-icon {
    flex-shrink: 0; width: 18px; height: 18px; border-radius: 50%;
    background: linear-gradient(135deg, #6366f1, #818cf8);
    display: flex; align-items: center; justify-content: center;
    color: white; font-size: 0.6rem; font-weight: 800; margin-top: 1px;
}

/* ─ FOOTER ─ */
.report-footer {
    text-align: center; padding: 2.5rem; color: #94a3b8; font-size: 0.82rem;
    border-top: 2px solid #e2e8f0; margin-top: 1rem;
    background: linear-gradient(180deg, transparent, rgba(241,245,249,0.5));
}

/* ─ PRINT ─ */
@media print {
    body { background: white; }
    .nav-bar, .turnout-slider-wrap { display: none; }
    .section { box-shadow: none; break-inside: avoid; animation: none; opacity: 1; transform: none !important; }
    .stat-card { animation: none; }
    .report-header { background: #1e293b !important; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
}

/* ─ TABLET ─ */
@media (max-width: 960px) {
    .nav-bar { padding: 0.5rem 0.8rem; }
    .nav-bar a { padding: 0.5rem 0.9rem; font-size: 0.8rem; }
    .section { padding: 1.8rem 1.5rem; }
}

/* ─ MOBILE ─ */
@media (max-width: 768px) {
    .container { padding: 0 0.6rem; }
    .report-header { padding: 2.5rem 1.2rem 2rem; }
    .report-header h1 { font-size: 1.8rem; }
    .subtitle { font-size: 0.85rem; }
    .meta { font-size: 0.7rem; }
    .difficulty-badge { font-size: 0.8rem; padding: 0.4rem 1.2rem; }
    .nav-bar {
        padding: 0.4rem; display: flex; flex-wrap: nowrap;
        align-items: center; gap: 0.3rem; position: relative;
    }
    .nav-links {
        flex: 1; min-width: 0; display: flex; flex-wrap: nowrap; gap: 0.2rem;
        overflow-x: auto; -webkit-overflow-scrolling: touch;
        scrollbar-width: none; -ms-overflow-style: none;
    }
    .nav-links::-webkit-scrollbar { display: none; }
    .nav-bar a {
        padding: 0.5rem 0.8rem; font-size: 0.78rem;
        white-space: nowrap; border-radius: 0.5rem;
    }
    .nav-bar a span { display: none; }
    .lang-toggle { position: static; flex-shrink: 0; margin-left: 0; }
    .lang-btn { padding: 0.35rem 0.7rem; font-size: 0.75rem; }
    .section { padding: 1.4rem 1.1rem; margin-bottom: 0.8rem; border-radius: 14px; }
    .section h2 { font-size: 1.25rem; margin-bottom: 1rem; }
    .section h3 { font-size: 1rem; }
    .card-grid { grid-template-columns: repeat(2, 1fr) !important; gap: 0.6rem; }
    .stat-card { padding: 1rem 0.7rem; border-radius: 12px; }
    .stat-card .stat-value { font-size: 1.6rem; }
    .stat-card .stat-label { font-size: 0.68rem; }
    .stat-card .stat-sub { font-size: 0.68rem; }
    .magic-number-card { padding: 1.5rem 1rem; border-radius: 14px; }
    .magic-value { font-size: 2.4rem; }
    .magic-label { font-size: 0.7rem; }
    .chart-row { flex-direction: column; }
    .chart-container { min-width: 100% !important; }
    .info-grid { grid-template-columns: 1fr; gap: 0.4rem; }
    .info-item { padding: 0.55rem 0.8rem; }
    .table-scroll { margin: 0 -0.5rem; border-radius: 10px; }
    .data-table { font-size: 0.78rem; }
    .data-table th { padding: 0.6rem 0.5rem; font-size: 0.65rem; padding-right: 1.2rem; }
    .data-table td { padding: 0.45rem 0.5rem; }
    .insight-box { padding: 1rem; font-size: 0.85rem; }
    .progress-labels { font-size: 0.7rem; }
    .progress-bar { height: 22px; }
    .turnout-slider-wrap { padding: 1rem; }
    .turnout-results { gap: 0.5rem; }
    .turnout-result-item { padding: 0.6rem 0.3rem; }
    .ses-label { width: 110px; font-size: 0.75rem; }
    .ses-bar-wrap { height: 18px; }
    canvas { max-width: 100% !important; height: auto !important; }
    .chart-container canvas { max-height: 280px; }
    .census-note { font-size: 0.78rem; }
    .ses-bars-container { margin: 0 -0.3rem; }
    .ses-row { gap: 0.3rem; }
}

/* ─ SMALL MOBILE ─ */
@media (max-width: 420px) {
    .report-header h1 { font-size: 1.4rem; }
    .card-grid { grid-template-columns: 1fr; }
    .stat-card .stat-value { font-size: 1.4rem; }
    .section { padding: 1.1rem 0.8rem; }
    .section h2 { font-size: 1.1rem; }
    .nav-bar a { padding: 0.4rem 0.6rem; font-size: 0.72rem; }
    .nav-bar a .ico { width: 14px; height: 14px; }
    .turnout-results { grid-template-columns: 1fr; }
}

/* ─ PRINT ─ */
@media print {
    @page { margin: 12mm 10mm; size: A4; }
    body { background: white !important; color: #1e293b !important; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
    .nav-bar, #pdf-btn, .turnout-slider-wrap, .lang-toggle { display: none !important; }
    .report-header { background: #1a2332 !important; padding: 1.8rem 1.5rem 1.5rem !important; }
    .report-header::before, .report-header::after { display: none; }
    .report-header h1 { font-size: 2rem; background: none !important; -webkit-text-fill-color: white !important; color: white !important; }
    .container { max-width: 100% !important; padding: 0 !important; }
    .section { box-shadow: none !important; border: 1px solid #e2e8f0 !important; border-radius: 8px !important;
               padding: 1.2rem 1.4rem !important; margin-bottom: 0.8rem !important;
               page-break-inside: avoid; break-inside: avoid; }
    .section:hover { transform: none !important; box-shadow: none !important; }
    .section h2 { font-size: 1.2rem !important; }
    .card-grid { grid-template-columns: repeat(4, 1fr) !important; gap: 0.5rem !important; }
    .stat-card { box-shadow: none !important; border: 1px solid #e2e8f0 !important; border-radius: 6px !important;
                 padding: 0.8rem 0.6rem !important; page-break-inside: avoid; break-inside: avoid; }
    .stat-card:hover { transform: none !important; }
    .stat-value { font-size: 1.5rem !important; }
    .magic-number-card { page-break-inside: avoid; break-inside: avoid; }
    .chart-container { page-break-inside: avoid; break-inside: avoid; max-height: 300px !important; }
    canvas { max-height: 280px !important; }
    .data-table { font-size: 0.75rem !important; }
    .table-scroll { page-break-inside: avoid; break-inside: avoid; }
    .info-grid { page-break-inside: avoid; break-inside: avoid; }
    .ses-bars-container { page-break-inside: avoid; break-inside: avoid; }
    .insight-box { page-break-inside: avoid; break-inside: avoid; }
    .progress-container { page-break-inside: avoid; break-inside: avoid; }
    .progress-fill::after { display: none; }
    a { text-decoration: none !important; color: inherit !important; }
}
"""

# ─── HTML GENERATION ────────────────────────────────────────────────────────
def generate_html(d, census_all=None, brain_drain=None):
    """Generate complete standalone HTML briefing for one constituency."""
    district = d['district']
    const = d['constituency']
    province = d['province']
    local_levels = d.get('local_levels', [])
    local_level_wards = d.get('local_level_wards', {})
    total = d.get('total_voters', 0)
    male = d.get('total_male', 0)
    female = d.get('total_female', 0)
    swing = d.get('swing_voters', 0)
    first_time = d.get('first_time_voters', 0)
    stations = d.get('polling_stations', [])

    # NOTE: Station filtering is now handled in main() using the authoritative
    # constituency_local_level_mapping.json. Stations arriving here are already
    # correctly assigned to this constituency.

    communities = d.get('top_communities', {})
    age_dist = d.get('age_distribution', {})
    elec79 = d.get('election_2079', {})
    elec74 = d.get('election_2074', {})
    elec79_pr = d.get('election_2079_pr', {})
    ptv = d.get('path_to_victory', {})
    rsp_members = d.get('rsp_members', {})

    # Handle both old format {ward: count} and new format {total: N, members: [...]}
    if isinstance(rsp_members, dict) and 'total' in rsp_members:
        rsp_total = rsp_members['total']
    elif rsp_members:
        rsp_total = sum(v for v in rsp_members.values() if isinstance(v, (int, float)))
    else:
        rsp_total = 0
    difficulty = ptv.get('difficulty', 'competitive')
    d_color = difficulty_color(difficulty)
    d_emoji = difficulty_emoji(difficulty)
    capture_rate = ptv.get('required_capture_rate', 0)
    win_target = ptv.get('win_target', 0)
    # Build local level display strings
    # Short version for info card: just the count
    ll_count = len(local_levels)
    # Full version for subtitle: names only (no ward numbers — keep it clean)
    ll_str = ', '.join(local_levels) if local_levels else '—'
    female_ratio = female / total * 100 if total else 0

    # Average age estimate from age distribution
    age_map = {'18-25': 21.5, '26-35': 30.5, '36-50': 43, '51-65': 58, '65+': 72}
    age_total = sum(age_dist.values()) if age_dist else 0
    avg_age = sum(age_map.get(k, 40) * v for k, v in age_dist.items()) / age_total if age_total else 0

    # Sort communities
    sorted_communities = sorted(communities.items(), key=lambda x: x[1], reverse=True)[:20]
    max_comm = sorted_communities[0][1] if sorted_communities else 1

    # Sort stations by swing voters desc
    sorted_stations = sorted(stations, key=lambda s: s.get('swing_voters', 0), reverse=True)

    # Build HTML parts
    parts = []
    parts.append(f"""<!DOCTYPE html>
<html lang="ne">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Candidate Briefing — {district} - {const}</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=Mukta:wght@400;500;600;700;800&display=swap" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/chartjs-plugin-datalabels@2.2.0/dist/chartjs-plugin-datalabels.min.js"></script>
    <style>{CSS}</style>
</head>
<body>

<header class="report-header">
    <h1>{district} - {const}</h1>
    <div class="subtitle">{province} &nbsp;·&nbsp; {district} &nbsp;·&nbsp; <span data-i18n="lbl_local_levels">Local Levels</span>: {ll_str}</div>
    <div class="difficulty-badge" style="background:{d_color}22;color:{d_color};border:2px solid {d_color}">
        <span data-i18n="difficulty">{difficulty.upper()}</span> — <span data-i18n="capture_rate">Capture Rate</span> {capture_rate}%
    </div>
    <div class="meta"><span data-i18n="report_title">Candidate Briefing Report</span> &nbsp;·&nbsp; <span data-i18n="generated">Generated</span> {date.today()} &nbsp;·&nbsp; <span data-i18n="data_source">Data: Election Commission Nepal 2079/2082</span></div>
</header>

<nav class="nav-bar">
    <div class="nav-links">
    <a href="#executive-summary">{ICO_SUMMARY} <span data-i18n="nav_summary">Summary</span></a>
    <a href="#path-to-victory">{ICO_VICTORY} <span data-i18n="nav_ptv">Path to Victory</span></a>
    <a href="#demographics">{ICO_DEMO} <span data-i18n="nav_demo">Demographics</span></a>""")

    if elec79: parts.append(f'    <a href="#election-2079">{ICO_E2079} <span data-i18n="nav_e2079">Election 2079</span></a>')
    if elec74: parts.append(f'    <a href="#election-2074">{ICO_E2074} <span data-i18n="nav_e2074">Election 2074</span></a>')
    if swing > 0: parts.append(f'    <a href="#swing-analysis">{ICO_SWING} <span data-i18n="nav_swing">Swing Voters</span></a>')
    if sorted_stations: parts.append(f'    <a href="#stations">{ICO_PIN} <span data-i18n="nav_stations">Stations</span></a>')
    parts.append(f'    <a href="#strategy">{_S}<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon></svg> <span data-i18n="nav_strategy">Strategy</span></a>')
    if census_all: parts.append(f'    <a href="#ses-profile">{_S}<path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"></path><polyline points="9 22 9 12 15 12 15 22"></polyline></svg> <span data-i18n="nav_ses">SES Profile</span></a>')
    if brain_drain and district in brain_drain.get('districts', {}): parts.append(f'    <a href="#migration">{_S}<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><path d="M23 21v-2a4 4 0 0 0-3-3.87"></path><path d="M16 3.13a4 4 0 0 1 0 7.75"></path></svg> <span data-i18n="nav_migration">Migration</span></a>')

    parts.append("""    </div>
    <div class="lang-toggle">
        <button class="lang-btn active" id="btn-en" onclick="setLang('en')">ENG</button>
        <button class="lang-btn" id="btn-ne" onclick="setLang('ne')">NEP</button>
    </div>
</nav>

<div class="container">""")

    # ── EXECUTIVE SUMMARY ──
    parts.append(f"""
    <section class="section" id="executive-summary">
        <h2>{ICO_SUMMARY} <span data-i18n="sec_summary">Executive Summary</span></h2>
        <div class="card-grid">
            <div class="stat-card accent-blue">
                <div class="stat-label" data-i18n="total_voters">Total Voters</div>
                <div class="stat-value">{fc(total)}</div>
                <div class="stat-sub">♂ {fc(male)} &nbsp;|&nbsp; ♀ {fc(female)}</div>
                <div style="margin-top:0.4rem;font-size:0.6rem;color:#94a3b8;line-height:1.3" data-i18n="voter_source_note">Source: Official ECN voter rolls (latest). May differ slightly from other published figures.</div>
            </div>
            <div class="stat-card accent-orange">
                <div class="stat-label" data-i18n="swing_voters">Swing Voters</div>
                <div class="stat-value">{fc(swing)}</div>
                <div class="stat-sub">{pct(swing, total)} <span data-i18n="of_total">of total</span></div>
            </div>
            <div class="stat-card accent-green">
                <div class="stat-label" data-i18n="first_time_voters">First-Time Voters</div>
                <div class="stat-value">{fc(first_time)}</div>
                <div class="stat-sub">{pct(first_time, total)} <span data-i18n="of_total">of total</span></div>
            </div>
            <div class="stat-card accent-purple">
                <div class="stat-label" data-i18n="rsp_members">RSP Members</div>
                <div class="stat-value">{fc(rsp_total)}</div>
                <div class="stat-sub">{pct(rsp_total, total)} <span data-i18n="of_total">of total</span></div>
            </div>
        </div>
        <div class="info-grid">
            <div class="info-item"><span class="info-label" data-i18n="lbl_province">Province</span><span class="info-value">{province}</span></div>
            <div class="info-item"><span class="info-label" data-i18n="lbl_district">District</span><span class="info-value">{district}</span></div>
            <div class="info-item"><span class="info-label" data-i18n="lbl_constituency">Constituency</span><span class="info-value">{const}</span></div>
            <div class="info-item"><span class="info-label" data-i18n="lbl_local_levels">Local Levels</span><span class="info-value">{ll_count}</span></div>
            <div class="info-item"><span class="info-label" data-i18n="lbl_polling_stations">Polling Stations</span><span class="info-value">{len(stations)}</span></div>
            <div class="info-item"><span class="info-label" data-i18n="lbl_avg_age">Average Age</span><span class="info-value">{avg_age:.1f}</span></div>
            <div class="info-item"><span class="info-label" data-i18n="lbl_female_ratio">Female Ratio</span><span class="info-value">{female_ratio:.1f}%</span></div>
            <div class="info-item"><span class="info-label" data-i18n="lbl_difficulty">Difficulty</span><span class="info-value" style="color:{d_color};font-weight:700">{d_emoji} {difficulty.upper()}</span></div>
        </div>
    </section>""")

    # ── PATH TO VICTORY ──
    rsp_base = ptv.get('rsp_base_votes', 0)
    votes_needed = ptv.get('votes_needed', 0)
    enp = ptv.get('enp', 3.0)
    swing_pool = ptv.get('swing_pool', total)
    rsp_pct = rsp_base / win_target * 100 if win_target else 0
    # Province-specific turnout from 2079 election data
    PROVINCE_TURNOUT = {
        'Koshi Province': 0.66, 'Madhesh Province': 0.55, 'Bagmati Province': 0.64,
        'Gandaki Province': 0.61, 'Lumbini Province': 0.64,
        'Karnali Province': 0.58, 'Sudurpaschim Province': 0.63
    }
    default_turnout = PROVINCE_TURNOUT.get(province, 0.61)
    turnout_rate = ptv.get('turnout_rate', default_turnout)
    est_turnout = ptv.get('estimated_turnout', int(total * turnout_rate))

    # Determine if RSP won this seat
    rsp_won_seat = elec79.get('winner_party', '') == 'RSP' or elec79.get('rsp_rank', 0) == 1

    if rsp_won_seat:
        magic_label_en = 'DEFEND TARGET — Votes to Hold This Seat'
        magic_label_key = 'magic_label_defend'
        magic_card_style = 'background: linear-gradient(135deg, #d1fae5 0%, #a7f3d0 40%, #34d399 100%); border: 2px solid #10b981;'
        magic_text_color = '#065f46'
    else:
        magic_label_en = 'THE MAGIC NUMBER — Votes Needed to Win'
        magic_label_key = 'magic_label'
        magic_card_style = ''
        magic_text_color = '#92400e'

    parts.append(f"""
    <section class="section" id="path-to-victory">
        <h2>{ICO_VICTORY} <span data-i18n="sec_ptv">Path to Victory</span></h2>
        <div class="magic-number-card" style="{magic_card_style}">
            <div class="magic-label" data-i18n="{magic_label_key}" style="color:{magic_text_color}">{magic_label_en}</div>
            <div class="magic-value" id="magic-val" style="color:{magic_text_color}">{fc(win_target)}</div>
            <div class="magic-sub" style="color:{magic_text_color};opacity:0.6"><span data-i18n="based_on">Based on</span> <span id="turnout-pct-display">{turnout_rate:.0%}</span> <span data-i18n="turnout">turnout</span> (<span id="turnout-voters-display">{fc(est_turnout)}</span> <span data-i18n="voters">voters</span>), ENP={enp:.1f}</div>
        </div>

        <div style="margin:-0.5rem 0 1.2rem;padding:0.7rem 1rem;background:#f8fafc;border-radius:8px;border:1px solid #e2e8f0;font-size:0.78rem;line-height:1.5;color:#64748b">
            <span style="font-weight:600;color:#475569" data-i18n="ptv_method_title">How is this calculated?</span>
            <span data-i18n="ptv_method_desc">The win target is based on 85% of what the 2079 election winner actually received, with a minimum floor derived from voter turnout divided by the Effective Number of Parties (ENP). The turnout estimate uses province-specific rates from 2079. This gives a realistic, achievable vote target — not just a theoretical minimum.</span>
        </div>

        <div class="turnout-slider-wrap">
            <div class="turnout-slider-header">
                <div class="turnout-slider-label"><span data-i18n="adjust_turnout">Adjust Voter Turnout</span></div>
                <div class="turnout-slider-value" id="slider-pct-label">{turnout_rate*100:.0f}%</div>
            </div>
            <input type="range" class="turnout-range" id="turnoutSlider" min="30" max="90" value="{turnout_rate*100:.0f}" step="1">
            <div class="turnout-results">
                <div class="turnout-result-item">
                    <div class="tr-label" data-i18n="win_target">Win Target</div>
                    <div class="tr-value" id="tr-win-target">{fc(win_target)}</div>
                </div>
                <div class="turnout-result-item">
                    <div class="tr-label" data-i18n="still_needed">Still Needed</div>
                    <div class="tr-value" id="tr-still-needed">{fc(votes_needed)}</div>
                </div>
                <div class="turnout-result-item">
                    <div class="tr-label" data-i18n="capture_rate">Capture Rate</div>
                    <div class="tr-value" id="tr-capture-rate">{capture_rate}%</div>
                </div>
            </div>
        </div>

        <div class="progress-container">
            <div class="progress-labels">
                <span><span data-i18n="rsp_base">RSP Base</span>: {fc(rsp_base)}</span>
                <span id="pv-needed-label"><span data-i18n="still_needed">Still Needed</span>: <span id="pv-needed-val">{fc(votes_needed)}</span></span>
                <span id="pv-target-label"><span data-i18n="win_target">Win Target</span>: <span id="pv-target-val">{fc(win_target)}</span></span>
            </div>
            <div class="progress-bar">
                <div class="progress-fill" id="pv-progress-fill" style="width:{min(rsp_pct, 100):.1f}%"></div>
            </div>
        </div>
        <div class="card-grid" style="margin-top:1.5rem">
            <div class="stat-card accent-orange">
                <div class="stat-label" data-i18n="capture_rate">Capture Rate</div>
                <div class="stat-value" id="card-capture-rate">{capture_rate}%</div>
                <div class="stat-sub" data-i18n="swing_convert">% of swing pool to convert</div>
            </div>
            <div class="stat-card accent-blue">
                <div class="stat-label" data-i18n="enp_label">ENP (Effective Parties)</div>
                <div class="stat-value">{enp:.1f}</div>
                <div class="stat-sub" data-i18n="enp_sub">Higher = more competitive</div>
            </div>
            <div class="stat-card accent-green">
                <div class="stat-label" data-i18n="swing_pool">Swing Pool</div>
                <div class="stat-value">{fc(swing_pool)}</div>
                <div class="stat-sub" data-i18n="swing_pool_sub">Non-RSP voters available</div>
            </div>
        </div>""")

    # Party shift insight
    shift = ptv.get('party_shift', {})
    if shift:
        same = shift.get('same_winner', False)
        w74 = shift.get('winner_2074', '—')
        w79 = shift.get('winner_2079', '—')
        if same:
            parts.append(f"""
        <div class="insight-box">
            <div class="insight-icon"><svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"></polyline></svg></div>
            <div><b>{w79}</b> <span data-i18n="insight_entrenched">won both 2074 and 2079 — an entrenched incumbent. Dislodging requires strong ground game.</span></div>
        </div>""")
        else:
            parts.append(f"""
        <div class="insight-box">
            <div class="insight-icon"><svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"></polyline></svg></div>
            <div><span data-i18n="insight_flipped">Seat flipped from</span> <b>{w74}</b> (2074) → <b>{w79}</b> (2079). <span data-i18n="insight_volatile">Volatile constituency — voters are open to change.</span></div>
        </div>""")

    parts.append("    </section>")

    # ── DEMOGRAPHICS ──
    age_labels = ['18-25', '26-35', '36-50', '51-65', '65+']
    age_values = [age_dist.get(k, 0) for k in age_labels]
    largest_age = age_labels[age_values.index(max(age_values))] if age_values and max(age_values) > 0 else '—'
    largest_age_count = max(age_values) if age_values else 0

    parts.append(f"""
    <section class="section" id="demographics">
        <h2>{ICO_DEMO} <span data-i18n="sec_demo">Voter Demographics</span></h2>
        <div class="chart-row">
            <div class="chart-container">
                <h3 data-i18n="age_dist">Age Distribution</h3>
                <canvas id="ageChart" height="250"></canvas>
            </div>
            <div class="chart-container">
                <h3 data-i18n="gender_split">Gender Split</h3>
                <canvas id="genderChart" height="250"></canvas>
            </div>
        </div>
        <div class="insight-box">
            <div class="insight-icon">{ICO_INSIGHT}</div>
            <div>
                <b data-i18n="key_demo">Key Demographic Insights:</b><br>
                • <span data-i18n="largest_age">Largest age group</span>: <b>{largest_age}</b> — {fc(largest_age_count)} <span data-i18n="voters">voters</span> ({pct(largest_age_count, total)})<br>
                • <span data-i18n="female_voters">Female voters</span>: <b>{fc(female)}</b> ({female_ratio:.1f}%) — <span data-i18n="{'majority_lbl' if female > male else 'minority_lbl'}">{"majority" if female > male else "minority"}</span><br>
                • <span data-i18n="avg_age">Average age</span>: <b>{avg_age:.1f}</b>
            </div>
        </div>
    </section>""")

    # (Community Map deleted per user request in favor of Census Demographic Data)

    # ── ELECTION 2079 ──
    if elec79:
        winner = elec79.get('winner_party', '—')
        runner = elec79.get('runner_up_party', '—')
        margin_abs = elec79.get('margin_absolute', 0)
        margin_pct = elec79.get('margin_pct', 0)
        rsp_cand = elec79.get('rsp_candidate') or elec79.get('rsp_candidate_name') or '—'
        rsp_votes = elec79.get('rsp_votes', 0) or 0
        rsp_share = elec79.get('rsp_vote_share', 0) or 0
        rsp_rank = elec79.get('rsp_rank', 0) or 0
        total_cast = elec79.get('total_valid_votes', 0) or elec79.get('total_votes_cast', 0) or 0
        winner_votes = elec79.get('winner_votes', 0) or 0
        runner_votes = elec79.get('runner_up_votes', 0) or 0
        winner_name = elec79.get('winner_name', '')
        runner_name = elec79.get('runner_up_name', '')
        # Compute total_cast from rsp data when missing
        if not total_cast and rsp_votes and rsp_share:
            total_cast = int(rsp_votes / rsp_share * 100)
        rsp_won = winner == 'RSP'
        rsp_rank_display = f'#{rsp_rank}' if rsp_rank and rsp_rank > 0 else 'Did not contest'

        parts.append(f"""
    <section class="section" id="election-2079">
        <h2>{ICO_E2079} <span data-i18n="sec_e2079">Election 2079 Results</span></h2>
        <div class="card-grid">
            <div class="stat-card accent-green">
                <div class="stat-label" data-i18n="winner">Winner</div>
                <div class="stat-value" style="font-size:1.8rem">{winner}</div>
                <div class="stat-sub">{winner_name[:25]} — {fc(winner_votes)} <span data-i18n="votes">votes</span></div>
                <div class="stat-sub"><span data-i18n="margin">Margin</span>: {fc(margin_abs)} <span data-i18n="votes">votes</span> ({margin_pct}%)</div>
            </div>
            <div class="stat-card accent-red">
                <div class="stat-label" data-i18n="runner_up">Runner-Up</div>
                <div class="stat-value" style="font-size:1.8rem">{runner}</div>
                <div class="stat-sub">{runner_name[:25]} — {fc(runner_votes)} <span data-i18n="votes">votes</span></div>
            </div>
            <div class="stat-card accent-orange">
                <div class="stat-label" data-i18n="rsp_result">RSP Result (FPTP)</div>
                <div class="stat-value" style="font-size:1.8rem">{rsp_rank_display}</div>
                <div class="stat-sub">{rsp_cand[:25]} — {fc(rsp_votes)} <span data-i18n="votes">votes</span> ({rsp_share}%)</div>
            </div>
            <div class="stat-card accent-blue">
                <div class="stat-label" data-i18n="total_votes_cast">Total Valid Votes</div>
                <div class="stat-value" style="font-size:1.8rem">{fc(total_cast)}</div>
                <div class="stat-sub">{elec79.get('total_candidates', 0)} <span data-i18n="candidates">candidates</span></div>
            </div>
        </div>""")

        # Candidate table if available
        candidates = elec79.get('candidates', [])
        if candidates:
            cand_rows = []
            for idx, c in enumerate(candidates):
                hidden_cls = ' class="cand-hidden"' if idx >= 5 else ''
                is_rsp = c.get('party','') == 'राष्ट्रिय स्वतन्त्र पार्टी'
                vote_cls = ' highlight' if is_rsp else ''
                share_str = f"{c.get('votes', 0) / total_cast * 100:.1f}%" if total_cast else '—'
                cand_rows.append(f"""            <tr{hidden_cls}>
                <td style="white-space:nowrap">{c.get('name', '—')}</td>
                <td style="white-space:nowrap;max-width:200px;overflow:hidden;text-overflow:ellipsis">{c.get('party_abbrev', c.get('party', '—')[:15])}</td>
                <td class="num{vote_cls}">{fc(c.get('votes', 0))}</td>
                <td class="num">{share_str}</td>
            </tr>""")
            n_cand = len(candidates)
            show_more_html = ""
            if n_cand > 5:
                show_more_html = f"""
        <button class="btn-expand" id="expandCandBtn" onclick="(function(){{ var b=document.getElementById('expandCandBtn'); var rows=document.querySelectorAll('.cand-hidden'); var hidden=getComputedStyle(rows[0]).display==='none'; rows.forEach(function(r){{ r.style.display=hidden?'table-row':'none'; }}); b.querySelector('span').textContent=hidden?'Collapse Table':'Show All {n_cand} Candidates'; }})()">
            <span data-i18n="btn_show_all_cand">Show All {n_cand} Candidates</span> ▼
        </button>
        <style>.cand-hidden {{ display: none; }}</style>"""
            parts.append(f"""
        <h3 data-i18n="all_candidates">All Candidates</h3>
        <div class="table-scroll">
        <table class="data-table" style="table-layout:fixed;width:100%">
            <colgroup><col style="width:35%"><col style="width:30%"><col style="width:18%"><col style="width:17%"></colgroup>
            <thead><tr><th data-i18n="th_candidate">Candidate</th><th data-i18n="th_party">Party</th><th class="num" data-i18n="votes">Votes</th><th class="num" data-i18n="th_share">Share</th></tr></thead>
            <tbody>
{chr(10).join(cand_rows)}
            </tbody>
        </table>
        </div>{show_more_html}""")

        if rsp_won:
            parts.append(f"""
        <div class="insight-box">
            <div class="insight-icon">{ICO_CHECK}</div>
            <div>{ICO_CHECK} <b><span data-i18n="rsp_won_msg">RSP WON this seat in 2079!</span></b> <span data-i18n="candidate_lbl">Candidate</span> {rsp_cand} <span data-i18n="secured_lbl">secured</span> {fc(rsp_votes)} <span data-i18n="votes">votes</span> ({rsp_share}% <span data-i18n="th_share">share</span>), <span data-i18n="winning_by">winning by a margin of</span> {fc(margin_abs)} <span data-i18n="votes">votes</span> ({margin_pct}%). <span data-i18n="defend_expand">The challenge is to defend and expand this lead.</span></div>
        </div>""")
        elif rsp_rank and rsp_rank > 0:
            gap_val = elec79.get('gap_to_winner_abs', 0) or 0
            parts.append(f"""
        <div class="insight-box">
            <div class="insight-icon">{ICO_BALLOT}</div>
            <div><span data-i18n="rsp_candidate_lbl">RSP candidate</span> <b>{rsp_cand}</b> <span data-i18n="finished_lbl">finished</span> <b>{rsp_rank_display}</b> <span data-i18n="with_votes">with</span> <b>{fc(rsp_votes)}</b> <span data-i18n="votes">votes</span> ({rsp_share}%). {winner} <span data-i18n="won_lbl">won</span>. <span data-i18n="close_gap">RSP needs to close a gap of</span> <b>{fc(gap_val)}</b> <span data-i18n="votes">votes</span>.</div>
        </div>""")
        else:
            parts.append(f"""
        <div class="insight-box">
            <div class="insight-icon">{ICO_BALLOT}</div>
            <div><b><span data-i18n="rsp_no_contest">RSP did not contest FPTP in this constituency.</span></b> {winner} <span data-i18n="won_lbl">won</span> <span data-i18n="with_votes">with</span> {fc(winner_votes)} <span data-i18n="votes">votes</span>.</div>
        </div>""")

        parts.append("    </section>")

    # ── ELECTION 2079 PR (Proportional Representation) ──
    if elec79_pr:
        pr_total = elec79_pr.get('total_valid_votes', 0) or 0
        pr_winner = elec79_pr.get('winner_party', '—')
        pr_winner_np = elec79_pr.get('winner_party_np', '')
        pr_winner_votes = elec79_pr.get('winner_votes', 0) or 0
        pr_rsp_votes = elec79_pr.get('rsp_votes', 0) or 0
        pr_rsp_share = elec79_pr.get('rsp_vote_share', 0) or 0
        pr_rsp_rank = elec79_pr.get('rsp_rank', 0) or 0
        pr_rsp_gap = elec79_pr.get('rsp_gap_to_winner', 0) or 0
        pr_top = elec79_pr.get('top_parties', [])

        # Compare with FPTP RSP votes
        fptp_rsp = elec79.get('rsp_votes', 0) or 0 if elec79 else 0
        pr_diff = pr_rsp_votes - fptp_rsp
        pr_diff_label = f'+{fc(pr_diff)}' if pr_diff > 0 else fc(pr_diff)
        pr_rsp_rank_display = f'#{pr_rsp_rank}' if pr_rsp_rank > 0 else '—'

        # Build top parties bar rows
        max_votes = pr_top[0]['votes'] if pr_top else 1
        bar_rows = []
        for p in pr_top[:8]:
            pct_w = p['votes'] / max_votes * 100 if max_votes else 0
            is_rsp = 'स्वतन्त्र' in p.get('party', '') and 'राष्ट्रिय' in p.get('party', '')
            bar_color = '#f59e0b' if is_rsp else '#6366f1'
            bar_rows.append(f"""            <div style="display:flex;align-items:center;gap:0.8rem;margin-bottom:0.5rem">
                <div style="width:80px;font-size:0.82rem;font-weight:600;text-align:right;flex-shrink:0">{p.get('party_abbrev', p.get('party','')[:10])}</div>
                <div style="flex:1;background:#f1f5f9;border-radius:6px;height:26px;overflow:hidden">
                    <div style="width:{pct_w:.0f}%;background:{bar_color};height:100%;border-radius:6px;display:flex;align-items:center;padding-left:8px;font-size:0.75rem;color:white;font-weight:700;min-width:40px">{fc(p['votes'])}</div>
                </div>
                <div style="width:50px;font-size:0.78rem;color:#64748b;text-align:right">{p.get('vote_share',0)}%</div>
            </div>""")

        parts.append(f"""
    <section class="section" id="election-2079-pr">
        <h2>{ICO_E2079} <span data-i18n="sec_e2079_pr">Proportional Representation (PR) Vote 2079</span></h2>
        <div class="card-grid">
            <div class="stat-card accent-purple">
                <div class="stat-label" data-i18n="pr_winner">PR Leading Party</div>
                <div class="stat-value" style="font-size:1.6rem">{pr_winner}</div>
                <div class="stat-sub">{fc(pr_winner_votes)} <span data-i18n="votes">votes</span></div>
            </div>
            <div class="stat-card accent-orange">
                <div class="stat-label" data-i18n="pr_rsp">RSP (PR)</div>
                <div class="stat-value" style="font-size:1.6rem">{pr_rsp_rank_display}</div>
                <div class="stat-sub">{fc(pr_rsp_votes)} <span data-i18n="votes">votes</span> ({pr_rsp_share}%)</div>
            </div>
            <div class="stat-card accent-blue">
                <div class="stat-label" data-i18n="pr_total">PR Total Valid Votes</div>
                <div class="stat-value" style="font-size:1.6rem">{fc(pr_total)}</div>
            </div>
            <div class="stat-card {'accent-green' if pr_diff > 0 else 'accent-red'}">
                <div class="stat-label" data-i18n="pr_vs_fptp">RSP: PR vs FPTP</div>
                <div class="stat-value" style="font-size:1.6rem">{pr_diff_label}</div>
                <div class="stat-sub">PR: {fc(pr_rsp_votes)} vs FPTP: {fc(fptp_rsp)}</div>
            </div>
        </div>

        <h3 data-i18n="pr_top_parties">PR Votes by Party</h3>
        <div style="padding:0.5rem 0">
{chr(10).join(bar_rows)}
        </div>

        <div class="insight-box">
            <div class="insight-icon">{ICO_BALLOT}</div>
            <div>{'<b>RSP led the PR vote</b> in this constituency!' if pr_rsp_rank == 1 else f'RSP ranked <b>{pr_rsp_rank_display}</b> in PR with <b>{fc(pr_rsp_votes)}</b> votes ({pr_rsp_share}%).'} PR votes were <b>{pr_diff_label}</b> compared to FPTP ({fc(fptp_rsp)}), showing {'<span style="color:#10b981">stronger</span>' if pr_diff > 0 else '<span style="color:#ef4444">weaker</span>'} party brand support vs candidate performance.</div>
        </div>
    </section>""")

    # ── ELECTION 2074 ──
    if elec74 and elec74.get('winner_party'):
        parts.append(f"""
    <section class="section" id="election-2074">
        <h2>{ICO_E2074} <span data-i18n="sec_e2074">Election 2074 Results (Historical)</span></h2>
        <div class="card-grid">
            <div class="stat-card accent-green">
                <div class="stat-label" data-i18n="winner_2074">Winner 2074</div>
                <div class="stat-value" style="font-size:1.6rem">{elec74.get('winner_party', '—')}</div>
                <div class="stat-sub">{elec74.get('winner_name', '')} — {fc(elec74.get('winner_votes', 0))} <span data-i18n="votes">votes</span></div>
            </div>
            <div class="stat-card accent-red">
                <div class="stat-label" data-i18n="runner_up_2074">Runner-Up 2074</div>
                <div class="stat-value" style="font-size:1.6rem">{elec74.get('runner_up_party', '—')}</div>
                <div class="stat-sub">{elec74.get('runner_up_name', '')} — {fc(elec74.get('runner_up_votes', 0))} <span data-i18n="votes">votes</span></div>
            </div>
            <div class="stat-card accent-blue">
                <div class="stat-label" data-i18n="total_votes_2074">Total Votes 2074</div>
                <div class="stat-value" style="font-size:1.6rem">{fc(elec74.get('total_votes_cast', 0))}</div>
            </div>
        </div>
    </section>""")

    # ── SWING VOTER ANALYSIS ──
    if swing > 0 and sorted_stations:
        top_swing = sorted_stations[0] if sorted_stations else None
        parts.append(f"""
    <section class="section" id="swing-analysis">
        <h2>{ICO_SWING} <span data-i18n="sec_swing">Swing & First-Time Voter Analysis</span></h2>

        <div class="insight-box" style="margin-bottom:1.5rem;background:linear-gradient(135deg,#f0f9ff 0%,#e0f2fe 100%);border-left:4px solid #0ea5e9">
            <div style="font-weight:700;font-size:1rem;margin-bottom:0.8rem;color:#0369a1" data-i18n="swing_what_title">{ICO_SWING} What are Swing Voters & First-Time Voters?</div>
            <div style="margin-bottom:0.8rem;font-size:0.88rem;line-height:1.6" data-i18n="swing_explain"><b>Swing Voters</b> are registered voters who are not committed to any single political party. They may have voted for different parties in past elections or are undecided. These voters can be persuaded to vote for any party based on candidate appeal, campaign messaging, and local issues. They represent the <b>key battleground</b> — winning them decides elections.</div>
            <div style="margin-bottom:0.8rem;font-size:0.88rem;line-height:1.6" data-i18n="ft_explain"><b>First-Time Voters</b> are citizens who have newly reached voting age (18+) and will be casting their ballot for the first time. They have no prior voting history and are often more open to new parties and fresh ideas. They are a <b>critical opportunity</b> for RSP’s message of change and reform.</div>
            <div style="font-size:0.82rem;line-height:1.6;color:#475569" data-i18n="swing_method"><b>How is it calculated?</b> Swing voter data comes from the official Election Commission of Nepal (ECN) voter rolls. Voters are classified as “swing” based on analysis of voting patterns across elections — those who changed party preference between 2074 and 2079, or who are registered in constituencies where margins were thin and party loyalty is weak. The count is aggregated per polling station from ECN data.</div>
        </div>

        <div class="card-grid">
            <div class="stat-card accent-orange">
                <div class="stat-label" data-i18n="total_swing">Total Swing Voters</div>
                <div class="stat-value">{fc(swing)}</div>
                <div class="stat-sub">{pct(swing, total)} <span data-i18n="of_electorate">of electorate</span></div>
            </div>
            <div class="stat-card accent-purple">
                <div class="stat-label" data-i18n="first_time_voters">First-Time Voters</div>
                <div class="stat-value">{fc(first_time)}</div>
                <div class="stat-sub">{pct(first_time, total)} <span data-i18n="of_electorate">of electorate</span></div>
            </div>
            <div class="stat-card accent-blue">
                <div class="stat-label" data-i18n="top_swing_station">Top Swing Station</div>
                <div class="stat-value" style="font-size:1.2rem">{top_swing.get('name', '—') if top_swing else '—'}</div>
                <div class="stat-sub">{fc(top_swing.get('swing_voters', 0)) if top_swing else 0} <span data-i18n="swing_voters">swing voters</span></div>
            </div>
        </div>
    </section>""")

    # ── ALL POLLING STATIONS ──
    if stations:
        parts.append(f"""
    <section class="section" id="stations">
        <h2>{ICO_PIN} <span data-i18n="sec_stations">All Polling Stations</span> ({len(stations)})</h2>
        <div class="table-scroll">
        <table class="data-table compact" id="stationsTable">
            <thead>
                <tr><th>#</th><th data-i18n="th_ward">Ward</th><th data-i18n="th_station">Station Name</th><th data-i18n="th_top_community">Dominant Surname</th><th class="num" data-i18n="th_total">Total</th><th class="num" data-i18n="th_male">Male</th><th class="num" data-i18n="th_female">Female</th><th class="num" data-i18n="th_swing">Swing</th></tr>
            </thead>
            <tbody>""")

        for i, s in enumerate(sorted(stations, key=lambda x: (x.get('municipality',''), x.get('ward',''), x.get('name',''))), 1):
            
            # Identify the top community for this specific polling station
            station_top_community = "—"
            s_comms = s.get('top_community', {})
            if s_comms:
                station_top_community = max(s_comms.items(), key=lambda x: x[1])[0]

            hidden_attr = ' class="hidden-row"' if i > 10 else ''

            parts.append(f"""        <tr{hidden_attr}>
            <td class="num">{i}</td>
            <td>{s.get('municipality', '')} W-{s.get('ward', '')}</td>
            <td style="font-size:0.82rem">{s.get('name', '—')}</td>
            <td style="font-weight:600; color:#475569">{station_top_community}</td>
            <td class="num">{fc(s.get('total', 0))}</td>
            <td class="num">{fc(s.get('male', 0))}</td>
            <td class="num">{fc(s.get('female', 0))}</td>
            <td class="num highlight">{fc(s.get('swing_voters', 0))}</td>
        </tr>""")

        parts.append("""            </tbody>
        </table>
        </div>""")
        
        if len(stations) > 10:
            parts.append(f"""
        <button class="btn-expand" id="expandStationsBtn">
            <span data-i18n="btn_show_all">Show All {len(stations)} Stations</span> ▼
        </button>
        <script>
        (function() {{
            var expanded = false;
            var btn = document.getElementById('expandStationsBtn');
            if (btn) {{
                btn.addEventListener('click', function() {{
                    expanded = !expanded;
                    var rows = document.querySelectorAll('#stationsTable .hidden-row');
                    for (var i = 0; i < rows.length; i++) {{
                        rows[i].style.display = expanded ? 'table-row' : 'none';
                    }}
                    btn.innerHTML = expanded
                        ? '<span>Collapse Table</span> ▲'
                        : '<span>Show All {len(stations)} Stations</span> ▼';
                }});
            }}
        }})();
        </script>""")

        parts.append("""
    </section>""")

    # ── STRATEGIC FOCUS AREAS (new section) ──
    ICO_STRATEGY = f'{_S}<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon></svg>'

    # Aggregate ward-level data
    from collections import defaultdict
    ward_data = defaultdict(lambda: {'total': 0, 'swing': 0, 'first_time': 0, 'stations': 0})
    for s in stations:
        muni = s.get('municipality', '')
        w = s.get('ward', '')
        key = f"{muni} W-{w}"
        ward_data[key]['total'] += s.get('total', 0)
        ward_data[key]['swing'] += s.get('swing_voters', 0)
        ward_data[key]['first_time'] += s.get('first_time', 0)
        ward_data[key]['stations'] += 1


    # Top 5 priority wards by swing density
    priority_wards = sorted(ward_data.items(), key=lambda x: x[1]['swing'], reverse=True)[:5]

    # RSP member breakdown
    rsp_male = rsp_members.get('male', 0) if rsp_members else 0
    rsp_female = rsp_members.get('female', 0) if rsp_members else 0

    priority_rows = ''
    for rank, (ward_name, wd) in enumerate(priority_wards, 1):
        sw_pct = wd['swing'] / wd['total'] * 100 if wd['total'] else 0
        priority_rows += f"""<tr>
            <td>{rank}</td><td><b>{ward_name}</b></td>
            <td class="num">{fc(wd['total'])}</td><td class="num highlight">{fc(wd['swing'])}</td>
            <td class="num">{sw_pct:.1f}%</td><td class="num">{fc(wd['first_time'])}</td>
            <td class="num">{wd['stations']}</td>
        </tr>"""

    # Strategic insight text

    top_ward_name = priority_wards[0][0] if priority_wards else '—'
    top_ward_swing = priority_wards[0][1]['swing'] if priority_wards else 0

    parts.append(f"""
    <section class="section" id="strategy">
        <h2>{ICO_STRATEGY} <span data-i18n="sec_strategy">Strategic Focus Areas</span></h2>

        <div class="card-grid">
            <div class="stat-card accent-orange">
                <div class="stat-label" data-i18n="priority_ward">Priority Ward</div>
                <div class="stat-value" style="font-size:1.3rem">{top_ward_name}</div>
                <div class="stat-sub">{fc(top_ward_swing)} <span data-i18n="swing_voters">swing voters</span></div>
            </div>

            <div class="stat-card accent-purple">
                <div class="stat-label" data-i18n="rsp_members">RSP Members</div>
                <div class="stat-value">{fc(rsp_total)}</div>
                <div class="stat-sub">{len(ward_data)} <span data-i18n="total_wards">wards</span></div>
            </div>
            <div class="stat-card accent-blue">
                <div class="stat-label" data-i18n="total_wards">Total Wards</div>
                <div class="stat-value">{len(ward_data)}</div>
                <div class="stat-sub">{len(stations)} <span data-i18n="nav_stations">stations</span></div>
            </div>
        </div>

        <h3 data-i18n="top5_priority">Top 5 Priority Wards — by Swing Voter Concentration</h3>
        <div class="table-scroll">
        <table class="data-table">
            <thead><tr>
                <th>#</th><th data-i18n="th_ward">Ward</th><th class="num" data-i18n="th_total">Total</th>
                <th class="num" data-i18n="th_swing">Swing</th><th class="num">Swing %</th>
                <th class="num" data-i18n="th_first_time">First-Time</th><th class="num" data-i18n="nav_stations">Stations</th>
            </tr></thead>
            <tbody>{priority_rows}</tbody>
        </table>
        </div>

        <div class="insight-box" style="margin-top:1.2rem">
            <div class="insight-icon">{ICO_STRATEGY}</div>
            <div>
                <b data-i18n="key_strategy">Key Strategic Recommendations:</b><br>
                • <b data-i18n="focus_ward">Focus ground campaign</b> <span data-i18n="on_lbl">on</span> <b>{top_ward_name}</b> — <span data-i18n="highest_swing_pool">highest swing voter pool</span> ({fc(top_ward_swing)} <span data-i18n="voters">voters</span>)<br>

                • <span data-i18n="mobilize_rsp">Mobilize RSP members</span> ({fc(rsp_total)}) <span data-i18n="as_ground_force">as ground force for door-to-door outreach</span><br>
                • <span data-i18n="target_first_time">Target first-time voters</span> ({fc(first_time)}) <span data-i18n="with_youth">with youth-focused messaging</span><br>
                • <span data-i18n="capture_rate_note">Need to convert</span> <b>{capture_rate}%</b> <span data-i18n="of_swing_pool">of swing pool to reach win target of</span> <b>{fc(win_target)}</b>
            </div>
        </div>
    </section>""")

    # ── SOCIOECONOMIC PROFILE (CENSUS DATA) ──
    if census_all:
        # Build ward filter from polling stations: { municipality: set(ward_nums) }
        # This ensures split municipalities only include wards in THIS constituency
        ward_filter_ne = {}
        for s in stations:
            if isinstance(s, dict) and s.get('municipality'):
                muni = s['municipality']
                ward_str = s.get('ward', '')
                if muni not in ward_filter_ne:
                    ward_filter_ne[muni] = set()
                try:
                    ward_filter_ne[muni].add(int(ward_str))
                except (ValueError, TypeError):
                    pass
        # Translate Nepali municipality names to English for census CSV matching
        ward_filter = {}
        for ne_name, wards in ward_filter_ne.items():
            en_name = _ne_to_en(ne_name)
            ward_filter[en_name] = wards
        eng_ll_names = sorted(ward_filter.keys())
        census = get_census_data(eng_ll_names or local_levels, census_all, ward_filter=ward_filter)
        ses_pct = census.get('pct', {})
        hh = census.get('households', 0)
        ses_class = ses_pct.get('ses_class', '—')
        ses_colors = {'Urban': '#3b82f6', 'Semi-Urban': '#f59e0b', 'Rural': '#22c55e'}
        ses_color = ses_colors.get(ses_class, '#94a3b8')
        matched_count = len(census.get('matched_lls', []))
        total_lls = len(eng_ll_names) if eng_ll_names else len(local_levels)

        def bar(label, label_ne, val, color='#6366f1'):
            w = min(val, 100)
            return f'''<div class="ses-row">
                <div class="ses-label"><span data-i18n="ses_{label}">{label.replace('_', ' ').title()}</span></div>
                <div class="ses-bar-wrap"><div class="ses-bar" style="width:{w}%;background:{color}"></div></div>
                <div class="ses-val">{val}%</div>
            </div>'''

        ses_bars = ''
        ses_bars += bar('lpg_cooking', 'एलपीजी खाना पकाउने', ses_pct.get('lpg_pct', 0), '#f97316')
        ses_bars += bar('wood_cooking', 'दाउरा खाना पकाउने', ses_pct.get('wood_pct', 0), '#92400e')
        ses_bars += bar('electricity', 'बिजुली प्रकाश', ses_pct.get('electricity_light_pct', 0), '#eab308')
        ses_bars += bar('piped_water', 'पाइप पानी', ses_pct.get('piped_water_pct', 0), '#3b82f6')
        ses_bars += bar('flush_toilet', 'फ्लश शौचालय', ses_pct.get('flush_toilet_pct', 0), '#10b981')
        ses_bars += bar('modern_roof', 'आधुनिक छत', ses_pct.get('modern_roof_pct', 0), '#8b5cf6')
        ses_bars += bar('cement_floor', 'सिमेन्ट भुइँ', ses_pct.get('cement_floor_pct', 0), '#6366f1')
        ses_bars += bar('home_ownership', 'आफ्नै घर', ses_pct.get('owned_pct', 0), '#14b8a6')

        parts.append(f"""
    <section class="section" id="ses-profile">
        <h2>{_S}<path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"></path><polyline points="9 22 9 12 15 12 15 22"></polyline></svg> <span data-i18n="sec_ses">Socioeconomic Profile</span></h2>

        <div class="card-grid" style="grid-template-columns:repeat(4,1fr)">
            <div class="stat-card" style="border-left:4px solid {ses_color}">
                <div class="stat-label" data-i18n="ses_class">SES Classification</div>
                <div class="stat-value" style="color:{ses_color}"><span data-i18n="ses_cls_{ses_class.lower().replace('-','_')}">{ses_class}</span></div>
                <div class="stat-sub" data-i18n="ses_class_sub">Census 2078 Indicators</div>
            </div>
            <div class="stat-card accent-blue">
                <div class="stat-label" data-i18n="ses_households">Households</div>
                <div class="stat-value">{fc(hh)}</div>
                <div class="stat-sub">{matched_count}/{total_lls} <span data-i18n="ses_ll_matched">local levels matched</span></div>
            </div>
            <div class="stat-card accent-orange">
                <div class="stat-label" data-i18n="ses_no_toilet">No Toilet</div>
                <div class="stat-value">{ses_pct.get('no_toilet_pct', 0)}%</div>
                <div class="stat-sub" data-i18n="ses_of_hh">of households</div>
            </div>
            <div class="stat-card accent-green">
                <div class="stat-label" data-i18n="ses_rented">Rented Housing</div>
                <div class="stat-value">{ses_pct.get('rented_pct', 0)}%</div>
                <div class="stat-sub" data-i18n="ses_of_hh">of households</div>
            </div>
        </div>
        <div class="census-note" style="margin-top:0.8rem">
            <div class="census-note-icon">i</div>
            <div><span data-i18n="census_scope">This census data is for the constituency only (not the whole district). It covers the local levels within</span> {ll_str}.</div>
        </div>

        <div class="ses-bars-container">
            <h3 data-i18n="ses_key_indicators">Key Socioeconomic Indicators</h3>
            {ses_bars}
        </div>

        <div class="insight-box" style="margin-top:1.2rem">
            <div class="insight-icon">{_S}<path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"></path><polyline points="9 22 9 12 15 12 15 22"></polyline></svg></div>
            <div>
                <b data-i18n="ses_insight_title">Socioeconomic Insight:</b><br>
                • <b>{ses_pct.get('lpg_pct', 0)}%</b> <span data-i18n="ses_use_lpg">use LPG for cooking</span> — <span data-i18n="ses_lpg_{'high' if ses_pct.get('lpg_pct', 0) > 60 else 'wood' if ses_pct.get('wood_pct', 0) > 40 else 'mod'}">{'high modernization' if ses_pct.get('lpg_pct', 0) > 60 else 'significant wood fuel dependency' if ses_pct.get('wood_pct', 0) > 40 else 'moderate modernization'}</span><br>
                • <b>{ses_pct.get('electricity_light_pct', 0)}%</b> <span data-i18n="ses_have_elec">have electricity</span>, <b>{ses_pct.get('solar_pct', 0)}%</b> <span data-i18n="ses_use_solar">use solar</span><br>
                • <b>{ses_pct.get('piped_water_pct', 0)}%</b> <span data-i18n="ses_piped">access piped water</span> — <span data-i18n="ses_water_{'good' if ses_pct.get('piped_water_pct', 0) > 70 else 'bad' if ses_pct.get('piped_water_pct', 0) < 40 else 'mod'}">{'good infrastructure' if ses_pct.get('piped_water_pct', 0) > 70 else 'water access challenges' if ses_pct.get('piped_water_pct', 0) < 40 else 'moderate water access'}</span><br>
                • <b>{ses_pct.get('flush_toilet_pct', 0)}%</b> <span data-i18n="ses_flush">have flush toilets</span>, <b>{ses_pct.get('no_toilet_pct', 0)}%</b> <span data-i18n="ses_no_toilet_lbl">without any toilet</span>
            </div>
        </div>
    </section>""")

    # ── CENSUS MACRODATA (NEW) ──
    cdata = d.get('census_macrodata', {})
    if cdata:
        ethnic_groups = cdata.get('total_ethnic_groups', 0)
        census_pop = cdata.get('census_population', 0)
        census_pop_male = cdata.get('census_pop_male', 0)
        census_pop_female = cdata.get('census_pop_female', 0)
        
        # Calculate Literacy Rate
        lit = cdata.get('literacy', {})
        lit_read_write = lit.get('read_write', 0)
        lit_total = lit.get('total', sum(lit.values()) or 1)
        lit_rate = f"{(lit_read_write / lit_total * 100):.1f}%" if lit_total > 1 else "N/A"

        # Calculate Married Rate
        mar = cdata.get('marital_status', {})
        mar_married = mar.get('married', 0)
        mar_total = sum(mar.values())
        mar_rate = f"{(mar_married / mar_total * 100):.1f}%" if mar_total > 0 else "N/A"

        parts.append(f"""
    <section class="section" id="census-macrodata">
        <h2>{_S}<path d="M21.21 15.89A10 10 0 1 1 8 2.83"></path><path d="M22 12A10 10 0 0 0 12 2v10z"></path></svg> <span data-i18n="sec_census">Census Demographics (2078)</span></h2>

        <div class="census-note" style="margin-bottom: 1.5rem">
            <div class="census-note-icon">i</div>
            <div>
                <b data-i18n="census_macro_scope_title">Data Scope & Methodology:</b> 
                <span data-i18n="census_macro_scope_desc">This demographic data is aggregated at the <b>District level</b> from Census 2078. Numbers reflect the entire district population, not just this constituency.</span>
            </div>
        </div>

        <div class="card-grid" style="grid-template-columns:repeat(4,1fr)">
            <div class="stat-card accent-blue">
                <div class="stat-label" data-i18n="census_population">Census Population</div>
                <div class="stat-value">{fc(census_pop)}</div>
                <div class="stat-sub">♂ {fc(census_pop_male)} | ♀ {fc(census_pop_female)}</div>
            </div>
            <div class="stat-card accent-orange">
                <div class="stat-label" data-i18n="census_ethnic_groups">Ethnic Groups</div>
                <div class="stat-value">{fc(ethnic_groups)}</div>
            </div>
            <div class="stat-card accent-purple">
                <div class="stat-label" data-i18n="census_literacy_rate">Est. Literacy Rate</div>
                <div class="stat-value">{lit_rate}</div>
            </div>
            <div class="stat-card accent-pink">
                <div class="stat-label" data-i18n="census_married_rate">Married Rate</div>
                <div class="stat-value">{mar_rate}</div>
            </div>
        </div>

        <div class="chart-row" style="margin-top: 1.5rem">
            <div class="chart-container" style="flex:1.5">
                <h3 data-i18n="chart_caste_ethnicity">Caste & Ethnicity</h3>
                <canvas id="censusCasteChart" height="300"></canvas>
            </div>
            <div class="chart-container" style="flex:1">
                <h3 data-i18n="chart_religion">Religion</h3>
                <canvas id="censusReligionChart" height="300"></canvas>
            </div>
        </div>
        
        <div class="chart-row" style="margin-top: 1.5rem">
            <div class="chart-container" style="flex:1.5">
                <h3 data-i18n="chart_mother_tongue">Mother Tongue</h3>
                <canvas id="censusLanguageChart" height="300"></canvas>
            </div>
            <div class="chart-container" style="flex:1">
                <h3 data-i18n="chart_literacy">Literacy</h3>
                <canvas id="censusLiteracyChart" height="300"></canvas>
            </div>
        </div>
    </section>""")

    # ── MIGRATION & BRAIN DRAIN ──
    if brain_drain and district in brain_drain.get('districts', {}):
        bd = brain_drain['districts'][district]
        bd_risk = bd.get('risk', 'MODERATE')
        bd_risk_color = {'CRITICAL': '#ef4444', 'HIGH': '#f97316', 'MODERATE': '#eab308', 'LOW': '#22c55e'}.get(bd_risk, '#94a3b8')
        bd_pop_2011 = bd.get('pop_2011', 0)
        bd_pop_2078 = bd.get('pop_2078', 0)
        bd_change = bd.get('change', 0)
        bd_growth = bd.get('growth_rate', 0)
        bd_absentees = bd.get('absentees', 0)
        bd_absentee_pct = bd.get('absentee_pct', 0)
        bd_cause = bd.get('migration_cause', '')
        bd_pct_change = round((bd_change / bd_pop_2011 * 100), 1) if bd_pop_2011 else 0
        bd_trend_arrow = '&#x25B2;' if bd_change > 0 else '&#x25BC;' if bd_change < 0 else '&#x25CF;'
        bd_trend_color = '#22c55e' if bd_change > 0 else '#ef4444' if bd_change < 0 else '#94a3b8'

        # Build migration cause HTML (only for negative growth districts)
        bd_cause_html = ''
        if bd_cause:
            bd_cause_html = f'''
        <div class="insight-box" style="margin-top:1rem">
            <div style="font-weight:700;margin-bottom:0.3rem" data-i18n="bd_why">Primary Migration Cause</div>
            <div>{bd_cause}</div>
        </div>'''

        # Province-level context if available
        bd_prov_html = ''
        bd_provinces = brain_drain.get('provinces', {})
        prov_key = bd.get('province', '')
        if prov_key in bd_provinces:
            prov = bd_provinces[prov_key]
            bd_prov_html = f'''
        <div style="margin-top:1rem;padding:0.8rem 1rem;background:#f8fafc;border-radius:10px;border:1px solid #e2e8f0;font-size:0.85rem">
            <span style="font-weight:700" data-i18n="bd_province_context">Province Context</span>: {prov_key} —
            <span data-i18n="bd_absentee_rate">Absentee rate</span> ~{prov.get('absentee_pct', 0)}%,
            <span data-i18n="bd_neg_growth_districts">negative growth districts</span>: {prov.get('negative_districts_text', 'N/A')}
        </div>'''

        parts.append(f"""
    <section class="section" id="migration">
        <h2>{_S}<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><path d="M23 21v-2a4 4 0 0 0-3-3.87"></path><path d="M16 3.13a4 4 0 0 1 0 7.75"></path></svg> <span data-i18n="sec_migration">Migration &amp; Brain Drain</span></h2>

        <div class="card-grid" style="grid-template-columns:repeat(4,1fr)">
            <div class="stat-card" style="border-left:4px solid {bd_risk_color}">
                <div class="stat-label" data-i18n="bd_risk_level">Brain Drain Risk</div>
                <div class="stat-value" style="color:{bd_risk_color}">{bd_risk}</div>
                <div class="stat-sub" data-i18n="bd_census_2078">Census 2078 Data</div>
            </div>
            <div class="stat-card accent-blue">
                <div class="stat-label" data-i18n="bd_pop_change">Population Change</div>
                <div class="stat-value" style="font-size:1.5rem;color:{bd_trend_color}">{bd_trend_arrow} {fc(abs(bd_change))}</div>
                <div class="stat-sub">{bd_growth:+.2f}% <span data-i18n="bd_annual">annual</span> (2011-2078)</div>
            </div>
            <div class="stat-card accent-orange">
                <div class="stat-label" data-i18n="bd_absentees">Estimated Absentees</div>
                <div class="stat-value">~{fc(bd_absentees)}</div>
                <div class="stat-sub">~{bd_absentee_pct}% <span data-i18n="bd_of_pop">of population</span></div>
            </div>
            <div class="stat-card accent-green">
                <div class="stat-label" data-i18n="bd_pop_trend">Population Trend</div>
                <div class="stat-value" style="font-size:1.1rem">{fc(bd_pop_2011)} &rarr; {fc(bd_pop_2078)}</div>
                <div class="stat-sub">{bd_pct_change:+.1f}% <span data-i18n="bd_over_decade">over decade</span></div>
            </div>
        </div>
        {bd_cause_html}
        {bd_prov_html}
    </section>""")

    # ── FOOTER ──
    parts.append(f"""
</div>

<footer class="report-footer">
    {district} - {const} · {province} · <span data-i18n="generated">Generated</span> {date.today()} · <span data-i18n="data_source">Data: Election Commission Nepal</span>
</footer>
""")

    # ── CHART.JS SCRIPTS ──
    comm_names = [n for n, _ in sorted_communities]
    comm_values = [v for _, v in sorted_communities]
    comm_names_js = json.dumps(comm_names, ensure_ascii=False)
    comm_values_js = json.dumps(comm_values)
    age_labels_js = json.dumps(age_labels)
    age_values_js = json.dumps(age_values)

    parts.append(f"""<script>
// ─── LANGUAGE TOGGLE (offline) ─────────────────────────────────────
const LANG = {{
  ne: {{
    report_title: 'उम्मेदवार ब्रिफिङ रिपोर्ट', generated: 'उत्पन्न मिति', data_source: 'तथ्याङ्क: निर्वाचन आयोग नेपाल २०७९/२०८२',
    capture_rate: 'क्याप्चर रेट', difficulty: '{difficulty.upper()}',
    nav_summary: 'सारांश', nav_ptv: 'जित्ने बाटो', nav_demo: 'जनसांख्यिकी', nav_comm: 'समुदाय',
    nav_e2079: 'निर्वाचन २०७९', nav_e2074: 'निर्वाचन २०७४', nav_swing: 'स्विङ मतदाता', nav_stations: 'मतदान केन्द्र',
    sec_summary: 'कार्यकारी सारांश', total_voters: 'कुल मतदाता', swing_voters: 'स्विङ मतदाता',
    first_time_voters: 'पहिलो पटक मतदाता', rsp_members: 'रास्वपा सदस्य', of_total: 'कुलको',
    lbl_province: 'प्रदेश', lbl_district: 'जिल्ला', lbl_constituency: 'निर्वाचन क्षेत्र',
    lbl_local_levels: 'स्थानीय तह', lbl_polling_stations: 'मतदान केन्द्र', lbl_avg_age: 'औसत उमेर',
    lbl_female_ratio: 'महिला अनुपात', lbl_difficulty: 'कठिनाई',
    sec_ptv: 'जित्ने बाटो', magic_label_defend: 'रक्षा लक्ष्य — यो सीट कायम राख्न चाहिने मतहरू',
            magic_label: 'जादुई संख्या — जित्न चाहिने मत',
    based_on: 'आधारमा', turnout: 'मतदान दर', voters: 'मतदाता',
    rsp_base: 'रास्वपा आधार', still_needed: 'अझै चाहिने', win_target: 'जित लक्ष्य',
    swing_convert: 'स्विङ पुलको % रूपान्तरण', enp_label: 'ENP (प्रभावी पार्टी संख्या)',
    enp_sub: 'बढी = बढी प्रतिस्पर्धी', swing_pool: 'स्विङ पुल', swing_pool_sub: 'गैर-रास्वपा मतदाता उपलब्ध',
    sec_demo: 'मतदाता जनसांख्यिकी', age_dist: 'उमेर वितरण', gender_split: 'लैङ्गिक विभाजन',
    key_demo: 'मुख्य जनसांख्यिकीय अन्तर्दृष्टि:', largest_age: 'सबैभन्दा ठूलो उमेर समूह',
    female_voters: 'महिला मतदाता', avg_age: 'औसत उमेर',
    sec_comm: 'समुदाय नक्सा', top: 'शीर्ष', groups: 'समूह',
    th_community: 'समुदाय', th_count: 'संख्या', th_share: 'हिस्सा',
    sec_e2079: 'निर्वाचन २०७९ नतिजा', winner: 'विजेता', runner_up: 'उपविजेता',
    margin: 'अन्तर', votes: 'मत', rsp_result: 'रास्वपा नतिजा', total_votes_cast: 'कुल खसेका मत',
    all_candidates: 'सबै उम्मेदवार', th_candidate: 'उम्मेदवार', th_party: 'पार्टी',
    sec_e2074: 'निर्वाचन २०७४ नतिजा (ऐतिहासिक)', winner_2074: 'विजेता २०७४',
    runner_up_2074: 'उपविजेता २०७४', total_votes_2074: 'कुल मत २०७४',
    sec_swing: 'स्विङ र पहिलो पटक मतदाता विश्लेषण', total_swing: 'कुल स्विङ मतदाता',
    of_electorate: 'निर्वाचन क्षेत्रको', top_swing_station: 'शीर्ष स्विङ केन्द्र',
    top30_swing: 'शीर्ष ३० केन्द्र — स्विङ मतदाता अनुसार',
    th_ward: 'वडा', th_station: 'केन्द्रको नाम', th_total: 'कुल', th_swing: 'स्विङ',
    th_first_time: 'पहिलो पटक', th_male: 'पुरुष', th_female: 'महिला', th_migration: 'बसाइसराइ',
    sec_stations: 'सबै मतदान केन्द्र',
    th_top_community: 'प्रमुख थर',
    btn_show_all: 'सबै केन्द्र देखाउनुहोस्', btn_collapse: 'तालिका बन्द गर्नुहोस्',
    nav_strategy: 'रणनीति', sec_strategy: 'रणनीतिक फोकस क्षेत्रहरू',
    priority_ward: 'प्राथमिकता वडा', high_mig_stations: 'उच्च बसाइसराइ केन्द्र',
    rsp_male_female: 'रास्वपा सदस्य (पु/म)', total_wards: 'कुल वडा', total: 'कुल', moderate: 'मध्यम',
    top5_priority: 'शीर्ष ५ प्राथमिकता वडाहरू — स्विङ मतदाता घनत्व अनुसार',
    key_strategy: 'मुख्य रणनीतिक सिफारिसहरू:',
    focus_ward: 'भूमि अभियान केन्द्रित गर्नुहोस्',
    stations_high_mig: 'केन्द्रमा उच्च बसाइसराइ जोखिम',
    mobilize_rsp: 'रास्वपा सदस्य परिचालन गर्नुहोस्',
    as_ground_force: 'घरदैलो पहुँचको लागि भूमि शक्तिको रूपमा',
    target_first_time: 'पहिलो पटक मतदाता लक्षित गर्नुहोस्',
    with_youth: 'युवा-केन्द्रित सन्देशको साथ',
    capture_rate_note: 'रूपान्तरण गर्नुपर्छ',
    of_swing_pool: 'स्विङ पुलको जित लक्ष्य पुग्न चाहिने',
    nav_ses: 'सामाजिक-आर्थिक', sec_ses: 'सामाजिक-आर्थिक प्रोफाइल',
    nav_census: 'जनगणना', sec_census: 'जनगणना जनसांख्यिकी (२०७८)',
    census_ethnic_groups: 'विशिष्ट जातीय समूह', census_literacy_rate: 'अनुमानित साक्षरता दर', census_married_rate: 'विवाहित दर',
    census_macro_scope_title: 'तथ्याङ्क दायरा र विधि:', census_macro_scope_desc: 'यो जनसांख्यिकी तथ्याङ्क नगरपालिका तहमा एकत्रित गरिएको हो। NSO API ले वडास्तरको जनसांख्यिकी पहुँच प्रतिबन्ध गरेकोले, यी कुल यस निर्वाचन क्षेत्रसँग जोडिएका सबै नगरपालिकाको संयुक्त जनसंख्या प्रतिबिम्बित गर्छन्।',
    chart_caste_ethnicity: 'जात र जातीयता', chart_religion: 'धर्म', chart_mother_tongue: 'मातृभाषा', chart_literacy: 'साक्षरता',
    nav_migration: 'बसाइसराइ', sec_migration: 'बसाइसराइ र मस्तिष्क पलायन',
    bd_risk_level: 'मस्तिष्क पलायन जोखिम', bd_census_2078: 'जनगणना २०७८ तथ्याङ्क',
    bd_pop_change: 'जनसङ्ख्या परिवर्तन', bd_annual: 'वार्षिक',
    bd_absentees: 'गैरहाजिर अनुमान', bd_of_pop: 'जनसङ्ख्याको',
    bd_pop_trend: 'जनसङ्ख्या प्रवृत्ति', bd_over_decade: 'दशकभरि',
    bd_why: 'मुख्य बसाइसराइ कारण',
    bd_province_context: 'प्रदेश सन्दर्भ', bd_absentee_rate: 'गैरहाजिर दर', bd_neg_growth_districts: 'नकारात्मक वृद्धि जिल्लाहरू',
    ses_class: 'SES वर्गीकरण', ses_class_sub: 'जनगणना २०७८ सूचक',
    ses_households: 'घरधुरी', ses_ll_matched: 'स्थानीय तह मिलान',
    ses_no_toilet: 'शौचालय नभएको', ses_of_hh: 'घरधुरीको',
    ses_rented: 'भाडामा बसेको', ses_key_indicators: 'मुख्य सामाजिक-आर्थिक सूचकहरू',
    ses_lpg_cooking: 'एलपीजी खाना पकाउने', ses_wood_cooking: 'दाउरा खाना पकाउने',
    ses_electricity: 'बिजुली प्रकाश', ses_piped_water: 'पाइप पानी',
    ses_flush_toilet: 'फ्लश शौचालय', ses_modern_roof: 'आधुनिक छत',
    ses_cement_floor: 'सिमेन्ट भुइँ', ses_home_ownership: 'आफ्नै घर',
    ses_insight_title: 'सामाजिक-आर्थिक अन्तर्दृष्टि:',
    ses_use_lpg: 'एलपीजी प्रयोग गर्छन्', ses_have_elec: 'बिजुली छ',
    ses_use_solar: 'सोलार प्रयोग', ses_piped: 'पाइप पानी पहुँच',
    ses_flush: 'फ्लश शौचालय छ', ses_no_toilet_lbl: 'शौचालय नभएको',
    ses_lpg_high: 'उच्च आधुनिकीकरण', ses_lpg_wood: 'दाउरा इन्धनमा निर्भर', ses_lpg_mod: 'मध्यम आधुनिकीकरण',
    ses_water_good: 'राम्रो पूर्वाधार', ses_water_bad: 'पानी पहुँचको चुनौती', ses_water_mod: 'मध्यम पानी पहुँच',
    insight_entrenched: '२०७४ र २०७९ दुवैमा जितेको — स्थापित प्रतिद्वन्दी। हटाउन बलियो रणनीति चाहिन्छ।',
    insight_flipped: 'सिट परिवर्तन भयो', insight_volatile: 'अस्थिर क्षेत्र — मतदाताहरू परिवर्तनका लागि खुला छन्।',
    majority_lbl: 'बहुमत', minority_lbl: 'अल्पमत',
    rsp_won_msg: 'रास्वपाले यो सिट २०७९ मा जित्यो!', candidate_lbl: 'उम्मेदवार',
    secured_lbl: 'प्राप्त गर्नुभयो', winning_by: 'को अन्तरले जित्नुभयो',
    defend_expand: 'चुनौती भनेको यो अग्रता रक्षा र विस्तार गर्नु हो।',
    rsp_candidate_lbl: 'रास्वपा उम्मेदवार', finished_lbl: 'मा पुग्नुभयो',
     with_votes: 'मा', won_lbl: 'जित्नुभयो', close_gap: 'रास्वपाले अन्तर कम गर्नुपर्छ',
    th_swing_pct: 'स्विङ %', th_ft_pct: 'प.पटक %',
    mig_low: 'कम', mig_moderate: 'मध्यम', mig_high: 'उच्च',
    on_lbl: 'मा', highest_swing_pool: 'सबैभन्दा धेरै स्विङ मतदाता',
    ensure_presence: 'निर्वाचन दिनअघि मतदाता उपस्थिति सुनिश्चित गर्नुहोस्',
    ses_cls_urban: 'शहरी', ses_cls_semi_urban: 'अर्ध-शहरी', ses_cls_rural: 'ग्रामीण',
    census_scope: 'यो जनगणना तथ्याङ्क निर्वाचन क्षेत्रको मात्र हो (पूरा जिल्लाको होइन)। यसले यी स्थानीय तहहरू समेट्छन्:',
    adjust_turnout: 'मतदान दर समायोजन गर्नुहोस्',
    generated: 'उत्पन्न मिति', data_source: 'तथ्याङ्क: निर्वाचन आयोग नेपाल',
    swing_what_title: '{ICO_SWING} स्विङ मतदाता र पहिलो पटक मतदाता के हुन्?',
    swing_explain: '<b>स्विङ मतदाता</b> ती दर्ता भएका मतदाता हुन् जो कुनै एक पार्टीप्रति प्रतिबद्ध छैनन्। तिनीहरूले विगत निर्वाचनमा फरक-फरक पार्टीलाई मत दिएका हुन् वा अनिर्णयित छन्। उम्मेदवारको आकर्षण, अभियान सन्देश, र स्थानीय मुद्दाको आधारमा तिनीहरूलाई कुनै पनि पार्टीलाई मत दिन प्रेरित गर्न सकिन्छ। तिनीहरू <b>मुख्य रणभूमि</b> हुन् — तिनीहरूलाई जित्नुले निर्वाचन निर्णय गर्छ।',
    ft_explain: '<b>पहिलो पटक मतदाता</b> ती नागरिक हुन् जो नयाँ मतदान उमेर (१८+) पुगेका छन् र पहिलो पटक मत हाल्नेछन्। तिनीहरूको पहिलेको मतदान इतिहास छैन र प्राय: नयाँ पार्टी र ताजा विचारहरूप्रति खुल्ला हुन्छन्। परिवर्तन र सुधारको रास्वपाको सन्देशको लागि यो <b>महत्त्वपूर्ण अवसर</b> हो।',
    swing_method: '<b>कसरी गणना गरिन्छ?</b> स्विङ मतदाता तथ्याङ्क निर्वाचन आयोग नेपाल (ECN) को अधिकृत मतदाता सूचीबाट आउँछ। मतदाताहरूलाई २०७४ र २०७९ को मतदान ढाँचा विश्लेषण गरी "स्विङ" वर्गीकृत गरिएको हो — पार्टी प्राथमिकता परिवर्तन गर्ने वा कम अन्तर र कमजोर पार्टी वफादारी भएका क्षेत्रमा दर्ता भएका। मतदान केन्द्र अनुसार गणना गरिन्छ।',
    btn_show_all_cand: 'सबै उम्मेदवार देखाउनुहोस्',
    rsp_no_contest: 'रास्वपाले यो निर्वाचन क्षेत्रमा FPTP मा भाग लिएन।',
    sec_e2079_pr: 'समानुपातिक (PR) मत २०७९',
    pr_winner: 'PR अगाडि पार्टी', pr_rsp: 'रास्वपा (PR)', pr_total: 'PR कुल मान्य मत',
    pr_vs_fptp: 'रास्वपा: PR विरुद्ध FPTP', pr_top_parties: 'PR पार्टी अनुसार मत',
    candidates: 'उम्मेदवार',
    ptv_method_title: 'यो कसरी गणना गरिन्छ?',
    ptv_method_desc: 'जित लक्ष्य २०७९ निर्वाचनमा विजेताले प्राप्त गरेको मतको ८५% मा आधारित छ, न्यूनतम सीमा अनुमानित मतदान दर÷प्रभावी पार्टी संख्या (ENP) बाट निकालिएको। मतदान दर अनुमान २०७९ को प्रदेश-विशिष्ट दर प्रयोग गर्छ। यसले सैद्धान्तिक न्यूनतम मात्र नभई यथार्थवादी, प्राप्त गर्न सकिने मत लक्ष्य दिन्छ।'
  }}
}};
const origText = {{}};
let curLang = 'en';
function setLang(lang) {{
  curLang = lang;
  document.getElementById('btn-en').classList.toggle('active', lang==='en');
  document.getElementById('btn-ne').classList.toggle('active', lang==='ne');
  document.querySelectorAll('[data-i18n]').forEach(el => {{
    const k = el.getAttribute('data-i18n');
    if (!origText[k]) origText[k] = el.innerHTML;
    el.innerHTML = lang === 'ne' ? (LANG.ne[k] || origText[k]) : (origText[k] || el.innerHTML);
  }});
  // Update Chart.js labels
  if (typeof Chart !== 'undefined') {{
    Chart.instances && Object.values(Chart.instances).forEach(c => {{
      if (c.config.type === 'doughnut' && c.data.labels.length === 2 && (c.data.labels.includes('Male') || c.data.labels.includes('पुरुष'))) {{
        c.data.labels = lang === 'ne' ? ['पुरुष', 'महिला'] : ['Male', 'Female'];
        c.update();
      }}
    }});
  }}
}}

// ─── CHARTS (Helper) ───────────────────────────────────────────────
function prepareChartData(dict, topN=10) {{
    if (!dict) return {{ labels: [], data: [] }};
    const ignore = ['Not Stated', 'Others', 'Not specified'];
    const sorted = Object.entries(dict)
        .filter(([k,v]) => !ignore.includes(k) && v > 0)
        .sort((a,b) => b[1] - a[1]);
    const top = sorted.slice(0, topN);
    const others = sorted.slice(topN).reduce((sum, [_,v]) => sum + v, 0);
    if (others > 0) top.push(['Others', others]);
    return {{
        labels: top.map(x => x[0]),
        data: top.map(x => x[1])
    }};
}}

// ─── CHARTS ────────────────────────────────────────────────────────
new Chart(document.getElementById('ageChart'), {{
    type: 'bar',
    data: {{
        labels: {age_labels_js},
        datasets: [{{
            label: 'Voters',
            data: {age_values_js},
            backgroundColor: ['#60a5fa','#34d399','#fbbf24','#f97316','#a78bfa'],
            borderRadius: 6
        }}]
    }},
    options: {{ responsive: true, plugins: {{ legend: {{ display: false }} }}, scales: {{ y: {{ beginAtZero: true }} }} }}
}});

new Chart(document.getElementById('genderChart'), {{
    type: 'doughnut',
    data: {{
        labels: ['Male', 'Female'],
        datasets: [{{ data: [{male}, {female}], backgroundColor: ['#3b82f6','#ec4899'], borderWidth: 0 }}]
    }},
    options: {{ responsive: true, cutout: '60%' }}
}});

new Chart(document.getElementById('communityChart'), {{
    type: 'bar',
    data: {{
        labels: {comm_names_js},
        datasets: [{{
            label: 'Community Count',
            data: {comm_values_js},
            backgroundColor: '#6366f1',
            borderRadius: 4
        }}]
    }},
    options: {{
        indexAxis: 'y', responsive: true, maintainAspectRatio: false,
        plugins: {{ legend: {{ display: false }} }},
        scales: {{ x: {{ beginAtZero: true }} }}
    }}
}});

// ─── CENSUS CHARTS ──────────────────────────────────────────────────
const cdataRaw = {json.dumps(d.get('census_macrodata', {}))};

if (Object.keys(cdataRaw).length > 0) {{
    const cCaste = prepareChartData(cdataRaw.caste_ethnicity, 15);
    if (document.getElementById('censusCasteChart')) {{
        new Chart(document.getElementById('censusCasteChart'), {{
            type: 'bar',
            data: {{ labels: cCaste.labels, datasets: [{{ label: 'Population', data: cCaste.data, backgroundColor: 'rgba(99, 102, 241, 0.8)', borderRadius: 4 }}] }},
            options: {{ responsive: true, plugins: {{ legend: {{ display: false }} }}, scales: {{ y: {{ beginAtZero: true }} }} }}
        }});
    }}

    const cRel = prepareChartData(cdataRaw.religion, 6);
    if (document.getElementById('censusReligionChart')) {{
        new Chart(document.getElementById('censusReligionChart'), {{
            type: 'doughnut',
            data: {{ labels: cRel.labels, datasets: [{{ data: cRel.data, backgroundColor: ['#f59e0b', '#10b981', '#ef4444', '#3b82f6', '#8b5cf6', '#64748b'], borderWidth: 0 }}] }},
            options: {{ responsive: true, cutout: '65%', plugins: {{ legend: {{ position: 'right' }}, tooltip: {{ callbacks: {{ label: function(ctx) {{ const v = ctx.parsed; const t = ctx.dataset.data.reduce((a,b)=>a+b,0); return ctx.label + ': ' + v.toLocaleString() + ' (' + (v/t*100).toFixed(1) + '%)'; }} }} }}, datalabels: {{ color: '#fff', font: {{ weight: 'bold', size: 11 }}, formatter: function(v, ctx) {{ const t = ctx.dataset.data.reduce((a,b)=>a+b,0); const p = (v/t*100).toFixed(1); return p > 3 ? p + '%' : ''; }} }} }} }},
            plugins: [ChartDataLabels]
        }});
    }}

    const cLang = prepareChartData(cdataRaw.mother_tongue, 10);
    if (document.getElementById('censusLanguageChart')) {{
        new Chart(document.getElementById('censusLanguageChart'), {{
            type: 'bar',
            data: {{ labels: cLang.labels, datasets: [{{ label: 'Speakers', data: cLang.data, backgroundColor: 'rgba(16, 185, 129, 0.8)', borderRadius: 4 }}] }},
            options: {{ indexAxis: 'y', responsive: true, plugins: {{ legend: {{ display: false }} }}, scales: {{ x: {{ beginAtZero: true }} }} }}
        }});
    }}

    const cLit = prepareChartData(cdataRaw.literacy, 5);
    if (document.getElementById('censusLiteracyChart')) {{
        new Chart(document.getElementById('censusLiteracyChart'), {{
            type: 'doughnut',
            data: {{ labels: cLit.labels, datasets: [{{ data: cLit.data, backgroundColor: ['#3b82f6', '#f59e0b', '#ef4444', '#8b5cf6', '#64748b'], borderWidth: 0 }}] }},
            options: {{ responsive: true, cutout: '65%', plugins: {{ legend: {{ position: 'right' }}, tooltip: {{ callbacks: {{ label: function(ctx) {{ const v = ctx.parsed; const t = ctx.dataset.data.reduce((a,b)=>a+b,0); return ctx.label + ': ' + v.toLocaleString() + ' (' + (v/t*100).toFixed(1) + '%)'; }} }} }}, datalabels: {{ color: '#fff', font: {{ weight: 'bold', size: 11 }}, formatter: function(v, ctx) {{ const t = ctx.dataset.data.reduce((a,b)=>a+b,0); const p = (v/t*100).toFixed(1); return p > 3 ? p + '%' : ''; }} }} }} }},
            plugins: [ChartDataLabels]
        }});
    }}
}}



// ─── SORTABLE TABLES ────────────────────────────────────────────────
document.querySelectorAll('.data-table').forEach(table => {{
  table.querySelectorAll('th').forEach((th, colIdx) => {{
    th.addEventListener('click', () => {{
      const tbody = table.querySelector('tbody');
      if (!tbody) return;
      const rows = Array.from(tbody.querySelectorAll('tr'));
      const asc = !th.classList.contains('sort-asc');
      table.querySelectorAll('th').forEach(h => h.classList.remove('sort-asc', 'sort-desc'));
      th.classList.add(asc ? 'sort-asc' : 'sort-desc');
      rows.sort((a, b) => {{
        let av = a.cells[colIdx]?.textContent.trim() || '';
        let bv = b.cells[colIdx]?.textContent.trim() || '';
        const an = parseFloat(av.replace(/[,%]/g, ''));
        const bn = parseFloat(bv.replace(/[,%]/g, ''));
        if (!isNaN(an) && !isNaN(bn)) return asc ? an - bn : bn - an;
        return asc ? av.localeCompare(bv) : bv.localeCompare(av);
      }});
      rows.forEach(r => tbody.appendChild(r));
    }});
  }});
}});

// ─── TURNOUT SLIDER ────────────────────────────────────────────────────────────
(function() {{
  const slider = document.getElementById('turnoutSlider');
  if (!slider) return;
  const TOTAL = {total};
  const ENP = {enp:.4f};
  const RSP_BASE = {rsp_base};
  const SWING_POOL = {swing_pool};
  const fc = n => n.toLocaleString('en-US');

  slider.addEventListener('input', function() {{
    const pct = parseInt(this.value);
    const estTurnout = Math.round(TOTAL * pct / 100);
    const winTarget = Math.round(estTurnout / (ENP + 1));
    const needed = Math.max(0, winTarget - RSP_BASE);
    const capRate = SWING_POOL > 0 ? (needed / SWING_POOL * 100).toFixed(1) : '0.0';
    const progPct = winTarget > 0 ? Math.min(RSP_BASE / winTarget * 100, 100).toFixed(1) : '0';

    // Update slider display
    document.getElementById('slider-pct-label').textContent = pct + '%';

    // Update magic card
    document.getElementById('magic-val').textContent = fc(winTarget);
    document.getElementById('turnout-pct-display').textContent = pct + '%';
    document.getElementById('turnout-voters-display').textContent = fc(estTurnout);

    // Update slider results
    document.getElementById('tr-win-target').textContent = fc(winTarget);
    document.getElementById('tr-still-needed').textContent = fc(needed);
    document.getElementById('tr-capture-rate').textContent = capRate + '%';

    // Update progress bar labels
    const pvNumTarget = document.getElementById('pv-target-val');
    if(pvNumTarget) pvNumTarget.textContent = fc(winTarget);
    
    const pvNumNeeded = document.getElementById('pv-needed-val');
    if(pvNumNeeded) pvNumNeeded.textContent = fc(needed);

    // Update progress bar fill
    const fill = document.getElementById('pv-progress-fill');
    if (fill) fill.style.width = progPct + '%';

    // Update capture rate card
    const crc = document.getElementById('card-capture-rate');
    if (crc) crc.textContent = capRate + '%';
  }});
  // Static HTML values shown on load (correct win_target with Option B)
}})();
</script>

<!-- Floating PDF Button -->
<button id="pdf-btn" onclick="window.print()" title="Download PDF">
  <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
  <span>PDF</span>
</button>
<style>
#pdf-btn {{
  position: fixed; bottom: 2rem; right: 2rem; z-index: 9999;
  display: flex; align-items: center; gap: 0.5rem;
  padding: 0.75rem 1.4rem; border: none; cursor: pointer;
  background: linear-gradient(135deg, #4338ca, #6366f1);
  color: white; font-family: 'Inter', sans-serif; font-weight: 700; font-size: 0.85rem;
  border-radius: 2rem; box-shadow: 0 4px 20px rgba(99,102,241,0.4);
  transition: all 0.3s cubic-bezier(0.4,0,0.2,1);
  letter-spacing: 0.04em;
}}
#pdf-btn:hover {{
  transform: translateY(-3px) scale(1.05);
  box-shadow: 0 8px 30px rgba(99,102,241,0.5);
}}
#pdf-btn:active {{ transform: translateY(0) scale(0.98); }}
@media (max-width: 768px) {{
  #pdf-btn {{ bottom: 1rem; right: 1rem; padding: 0.6rem 1rem; font-size: 0.78rem; }}
}}
</style>
</body>
</html>""")

    return '\n'.join(parts)


# ─── MAIN ───────────────────────────────────────────────────────────────────
# NOTE: Station-to-constituency mapping functions removed.
# Station assignments are now fixed directly in source JSONs by apply_station_fix.py.


def main():
    if not DATA_DIR.exists():
        print(f"ERROR: Data directory not found: {DATA_DIR}")
        sys.exit(1)

    OUTPUT_DIR.mkdir(exist_ok=True)

    # ── OPTIONAL FILTER: only regenerate specific constituencies ──
    filter_names = set()
    if len(sys.argv) > 1:
        filter_names = set(sys.argv[1:])
        print(f"Filter mode: regenerating only {sorted(filter_names)}")
    else:
        # ── DELETE OLD BRIEFINGS (only when regenerating ALL) ──
        old_files = list(OUTPUT_DIR.glob('*.html'))
        if old_files:
            print(f"Cleaning {len(old_files)} old briefing files...")
            for f in old_files:
                f.unlink()
            print(f"  Deleted {len(old_files)} files.")

    # Load census data once
    print("Loading census data...")
    census_data = load_all_census_data()
    print(f"  Loaded {len(census_data)} census categories")
    print("Loading brain drain data...")
    brain_drain = load_brain_drain_data()

    print()

    # Collect all JSON files (skip index.json)
    json_files = sorted(f for f in DATA_DIR.glob('*.json') if f.name != 'index.json')
    print(f"Found {len(json_files)} constituency files")
    print(f"Output: {OUTPUT_DIR}/\n")

    # ── LOAD ALL DATA ──
    all_data = []
    for filepath in json_files:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        data['_filepath'] = filepath
        all_data.append(data)

    # NOTE: Station-to-constituency assignments are now fixed directly in the
    # source JSON files by apply_station_fix.py. No runtime filtering needed.

    generated = 0
    total = len(all_data)
    for i, data in enumerate(all_data, 1):
        filepath = data.pop('_filepath')

        # Skip if we're in filter mode and this constituency is not wanted
        if filter_names and filepath.stem not in filter_names:
            continue

        html = generate_html(data, census_all=census_data, brain_drain=brain_drain)
        out_name = filepath.stem + '_Briefing.html'
        out_path = OUTPUT_DIR / out_name

        with open(out_path, 'w', encoding='utf-8') as f:
            f.write(html)

        diff = data.get('path_to_victory', {}).get('difficulty', '?')
        swing = data.get('swing_voters', 0)
        stations = len(data.get('polling_stations', []))
        print(f"  [{i:3d}/165] {filepath.stem:<25s} [{diff:>11s}] {stations:3d} stations, {swing:>6,} swing -> {out_name}")
        generated += 1

    print(f"\nDone! {generated} briefing files generated in '{OUTPUT_DIR}/'")


if __name__ == '__main__':
    main()

