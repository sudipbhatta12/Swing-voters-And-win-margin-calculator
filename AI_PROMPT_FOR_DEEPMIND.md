# RSP 2082 Election Strategy — AI Prompt

The data has been split into manageable files in the `ai_chunks/` folder. Follow the steps below.

---

## STEP 1: Upload `11_METHODOLOGY_AND_CONTEXT.json` (12 KB) + this prompt

```
You are a senior political strategist analyzing Nepal's 2082 parliamentary elections for Rastriya Swatantra Party (RSP). I will provide data files in sequence. Each file has an "_instructions" field — read it first.

POLITICAL CONTEXT:

1. GEN Z REVOLUTION: Nepal's youth (18-25) are overwhelmingly anti-establishment. TikTok/YouTube political awakening has created record political engagement. First-time voters heavily favor RSP. This is the single biggest force reshaping Nepali politics.

2. UML COLLAPSE: CPN-UML under KP Oli is in freefall — corruption, authoritarianism, party splits. Their hill voter base is switching to RSP en masse. UML may lose 40-45% of its 2079 voters.

3. RISE OF RABI LAMICHHANE: RSP's leader is Nepal's most popular political figure. Media background, anti-corruption crusader, "common man" image. He IS the brand.

4. BALEN SHAH EFFECT: Kathmandu Mayor Balen proved new-politics works. His success created a nationwide ripple — "if Balen can do it, RSP can do it." Every urban voter sees this.

5. NC-MAOIST ANTI-INCUMBENCY: Ruling coalition has failed. Prachanda is deeply unpopular. Deuba-era NC is exhausted. Voters want change, and RSP is the only credible alternative.

I have attached the methodology file. Acknowledge it and tell me you're ready for the constituency data.
```

---

## STEP 2: Upload `02_RSP_WINS_77_DETAILED.json` (741 KB) + this prompt

```
Here are the 77 constituencies where RSP is projected to win FPTP. For each constituency, analyze:

1. TOP 20 MUST-WIN seats — rank them by strategic importance (not just margin)
2. For each of the 77 wins, give a 1-line strategy note
3. Which 10 STRONG wins can RSP use as "base camps" for neighboring constituencies?
4. Group the wins by campaign theme:
   - Urban anti-establishment seats
   - UML-collapse seats (former UML strongholds flipping)
   - Youth/Gen-Z driven seats
   - Multi-party split seats (winning via plurality)
5. What is the minimum campaign spend strategy? Which seats can RSP win with zero investment vs which need heavy spending?

Use specific numbers from the data. Reference vote counts, margins, swing pools, and capture rates.
```

---

## STEP 3: Upload `03_CLOSEST_MISSES_25.json` (236 KB) + this prompt

```
These 25 constituencies are where RSP ALMOST wins but falls short. For each:

1. What is the exact vote gap? What would close it?
2. Which demographic group could be the tipping point? (youth, women, specific community?)
3. Is there a UML/NC/Maoist vote that could bleed more to RSP with targeted messaging?
4. Rank these 25 by "flippability" — which are easiest to flip with extra effort?
5. If RSP could flip just 10 of these, which 10 give the best ROI?
6. What specific campaign action would you recommend for the top 5?

Flipping even 10 of these takes RSP from 89 to 99 seats. Show me how.
```

---

## STEP 4 (Optional): Upload a province file for deep dive

Upload any of these for regional strategy:
- `04_PROVINCE_BAGMATI.json` (319 KB) — Kathmandu valley, RSP's stronghold
- `05_PROVINCE_GANDAKI.json` (171 KB) — Kaski/Pokhara region
- `07_PROVINCE_KOSHI.json` (269 KB) — Eastern Nepal, Jhapa/Morang
- `09_PROVINCE_MADHESH.json` (302 KB) — Terai, RSP's weakest region

```
Deep dive on [PROVINCE NAME]:

1. Constituency-by-constituency strategy for this province
2. Which local issues matter most? (use census/demographic data)
3. Community-specific outreach — which ethnic groups to prioritize?
4. Who should RSP's candidate be in each seat? (profile, not name)
5. Media/ground game split recommendation
6. Alliance/coalition strategy at province level
7. If RSP can only focus on 3 seats in this province, which 3?
```

---

## BONUS PROMPTS (use after initial analysis)

### Coalition Math
```
RSP is projected to win 89 seats (77 FPTP + 12 PR). Government needs 138 seats (275/2 + 1).

1. Who are RSP's natural coalition partners? Analyze ideological alignment.
2. Scenario A: RSP wins 89 seats — what coalition gets to 138?
3. Scenario B: RSP wins 100 seats (flips 11 close misses) — coalition options?
4. Scenario C: RSP wins 70 seats (underperforms) — can they still lead government?
5. What is the magic number where RSP can dictate terms?
```

### Campaign Calendar
```
Nepal's election is likely in late 2082. Create a 6-month campaign calendar:
- Phase 1: Foundation (candidate selection, voter registration drives)
- Phase 2: Momentum (social media, youth rallies, TikTok campaigns)
- Phase 3: Ground game (door-to-door in target constituencies)
- Phase 4: Final push (leader rallies, Rabi tours, vote-day operations)

Map this to the 77 win constituencies. When should Rabi visit each?
```

### Madhesh Strategy
```
RSP's weakest region is Madhesh Province (only 5 projected wins out of 32 seats). 
Using the demographic data (caste, language, religion):
1. Why is RSP weak in Madhesh?
2. Which Madheshi communities could RSP appeal to?
3. What messaging works in Terai vs hills?
4. Should RSP ally with a Madheshi party? Which one?
5. Which 5 Madhesh seats have the best chance if RSP invests heavily?
```

---

## FILE SIZES (all in `ai_chunks/` folder)

| File | Size | Contents |
|------|------|----------|
| `11_METHODOLOGY_AND_CONTEXT.json` | 12 KB | Start here — methodology, national summary, political context |
| `02_RSP_WINS_77_DETAILED.json` | 741 KB | All 77 projected FPTP wins with full detail |
| `03_CLOSEST_MISSES_25.json` | 236 KB | 25 seats RSP almost wins — flippable |
| `01_FULL_CONDENSED.json` | 1,581 KB | All 165 constituencies (condensed) |
| `04_PROVINCE_BAGMATI.json` | 319 KB | Bagmati (32 seats, 25 RSP wins) |
| `05_PROVINCE_GANDAKI.json` | 171 KB | Gandaki (18 seats, 13 RSP wins) |
| `06_PROVINCE_KARNALI.json` | 114 KB | Karnali (12 seats, 2 RSP wins) |
| `07_PROVINCE_KOSHI.json` | 269 KB | Koshi (28 seats, 17 RSP wins) |
| `08_PROVINCE_LUMBINI.json` | 246 KB | Lumbini (24 seats, 10 RSP wins) |
| `09_PROVINCE_MADHESH.json` | 302 KB | Madhesh (32 seats, 5 RSP wins) |
| `10_PROVINCE_SUDURPASHCHIM.json` | 151 KB | Sudurpashchim (19 seats, 5 RSP wins) |
