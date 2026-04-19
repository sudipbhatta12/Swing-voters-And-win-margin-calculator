# Data Methodology — Kathmandu Constituency 1

This document explains how each number in the constituency briefing is calculated, using Kathmandu-1 as an example.

---

## Where the data comes from

All voter data comes from the Nepal Election Commission's voter registration database. Each voter is registered at a specific polling station (called a "registration center"), within a ward of a municipality. Wards are grouped into parliamentary constituencies.

Kathmandu-1 covers **4 wards** (10, 11, 29, 31) of Kathmandu Metropolitan City, with **22 polling stations** total.


## Total Voters

We add up every registered voter from all 22 polling stations in this constituency.

**Example:**

| Ward | Stations | Voters |
|------|----------|--------|
| 10 | 4 | 12,828 |
| 11 | 4 | 6,557 |
| 29 | 3 | 9,171 |
| 31 | 11 | 19,933 |
| **Total** | **22** | **48,489** |

The male and female counts work the same way — we add up the male and female numbers from each polling station separately.

- Male: 23,237
- Female: 25,252
- Check: 23,237 + 25,252 = 48,489 (matches total)


## Swing Voters

The Election Commission's voter roll has a full record for each registered voter — including their name, age, gender, and spouse's name. We use two of these fields to identify swing voters.

A "swing voter" in this system is someone who is:
- **Age 30 or younger**, AND
- **Unmarried** (the "Spouse Name" field in the voter roll is empty)

The idea is simple: young, unmarried voters do not have a fixed voting pattern yet. They are more open to new parties and candidates, unlike older married voters who tend to vote the same way every election.

**How it works per voter:**
```
For each voter in the EC voter roll:
    If voter's Age <= 30 AND voter's Spouse Name is blank:
        → Count as swing voter
```

We run this check across every voter in every polling station, then add them up per station.

**Example (Ward 10 stations):**

| Station | Total | Swing | Swing % |
|---------|-------|-------|---------|
| एस‍,भि,एकेडेमी,बुद्धनगर | 3,967 | 394 | 9.9% |
| मेरीगोल्ड बोर्डिङ स्कुल | 2,326 | 243 | 10.4% |
| रत्नराज्य मा.वि. | 4,474 | 507 | 11.3% |
| सानोगौचरण पार्क | 2,061 | 198 | 9.6% |
| **Ward 10 Total** | **12,828** | **1,342** | **10.5%** |

We do this for all 22 stations, then add up:
- Total swing voters: **4,811** (9.9% of all voters)


## First-Time Voters

A "first-time voter" is anyone between **age 18 and 22**. These voters were too young to vote in the last general election (2079). This is a subset of swing voters — most first-time voters are also unmarried and under 30, so they get counted in both categories.

**Rule:** `Age >= 18 AND Age <= 22`

Same method as above — add up the first-time count from each station.
- Total first-time voters: **1,261** (2.6% of all voters)


## Where does this raw voter data come from?

The starting point is the Election Commission of Nepal's voter registration database. A scraper downloads the full voter roll — every registered voter's record — from the EC website. Each record contains:
- Voter ID
- Full name and surname
- Age
- Gender
- Spouse name (empty if unmarried)
- Municipality, ward, and polling station

This data is processed per polling station, counting how many voters meet the swing voter rule (age ≤ 30, no spouse) and the first-time voter rule (age 18-22). Those counts become the `swing_voters` and `first_time` fields in each station's record.


## Age Distribution

The age distribution divides voters into 5 age bands based on their date of birth in the voter roll:

| Age Band | Voters | Share |
|----------|--------|-------|
| 18–25 | 2,873 | 5.9% |
| 26–35 | 8,335 | 17.2% |
| 36–50 | 15,334 | 31.6% |
| 51–65 | 12,967 | 26.7% |
| 65+ | 8,980 | 18.5% |
| **Total** | **48,489** | **100%** |

**Average Age: 49.7** — This is the weighted average using the midpoint of each age band.


## Top Communities

Community names (surnames/castes) come from the voter registration records. We count how many voters share each surname across all 22 stations.

Top 5 for Kathmandu-1:
| Community | Voters | Share |
|-----------|--------|-------|
| श्रेष्ठ (Shrestha) | 20,126 | 41.5% |
| महर्जन (Maharjan) | 14,049 | 29.0% |
| थापा (Thapa) | 2,326 | 4.8% |
| मानन्धर (Manandhar) | 1,690 | 3.5% |
| शाही (Shahi) | 1,392 | 2.9% |

The strong Newar community presence (Shrestha, Maharjan, Manandhar) is typical of central Kathmandu.


## Census 2082 Data

Census data comes from the National Population and Housing Census 2082. We map census ward-level data to the constituency's wards (10, 11, 29, 31), then add up.

**Gender:** Male 23,237, Female 25,252 — These match the voter registration data.

**Marital Status:**
- With spouse: 32,765 (67.6%)
- Without spouse: 15,724 (32.4%)
- Total: 48,489

**Ethnicity (top 5 groups from census):**
| Group | Voters |
|-------|--------|
| Brahmin (Bahun) | 14,294 |
| Newar | 14,272 |
| Chhetri | 10,589 |
| Magar | 1,597 |
| Rai | 1,563 |

The census reports 25 ethnic groups in this constituency.


## Election History

### 2079 (2022) General Election

These results come directly from the Election Commission's published results.

- Winner: Prakash Man Singh (Nepali Congress) — 7,143 votes
- Runner-up: Rabindra Mishra (RPP) — 7,018 votes
- RSP candidate: Pukar Bam — 4,115 votes (15.73%), 3rd place
- Winning margin: 125 votes (0.48%)

### 2074 (2017) General Election

- Winner: Prakash Man Singh (NC) — 10,936 votes (39.51%)
- Runner-up: Rabindra Mishra (Bibeksheel Sajha) — 10,118 votes (36.55%)
- 22 total candidates, 27,682 total votes cast
- Winning margin: 818 votes (2.95%)


## RSP Members

RSP party membership data comes from the party's internal records. Members are mapped to wards based on their registration address.

| Ward | Members |
|------|---------|
| 10 | 111 |
| 11 | 44 |
| 29 | 85 |
| 31 | 165 |
| **Total** | **405** |


## Path to Victory

This section calculates how many votes the RSP candidate needs to win.

**Step 1 — Estimate turnout:**
- Total voters: 48,489
- Assumed turnout rate: 65% (based on historical average)
- Expected turnout: 48,489 x 0.65 = **31,517 voters**

**Step 2 — Calculate win target ("magic number"):**
- Effective Number of Parties (ENP): 4.0 (based on 2079 results)
- Win target = turnout / (ENP + 1) = 31,517 / 5 = **6,303 votes**
- This is the minimum votes needed to win in a multi-party race

**Step 3 — Calculate votes still needed:**
- RSP base (party members): 405
- Votes needed: 6,303 - 405 = **5,898**

**Step 4 — Assess difficulty:**
- Swing pool available: 4,811
- Required capture rate: 5,898 / 4,811 = **122.6%**
- Difficulty rating: **competitive**

**Why is the capture rate above 100%?**
Because RSP needs 5,898 votes but the swing pool (young unmarried voters) is only 4,811. Even if RSP wins over every single swing voter, that's still not enough — they still need about 1,087 more votes from older or married voters who normally stick with their party. A rate above 100% is a signal that the candidate cannot rely on swing voters alone and needs a broader campaign that also pulls traditional voters away from other parties.

The briefing's slider lets you change the turnout assumption and see how it affects the magic number.


## RSP 2082 Candidate

The candidate for the 2082 election is **रञ्जु दर्शना (Ranju Darshana)**.

---

## Verification

All numbers in this document have been cross-checked:
- Every total matches the sum of its parts (station-level data adds up to constituency totals)
- Male + Female = Total for every polling station and for the constituency overall
- Census totals match voter totals
- Election results match Election Commission published data
- Ward assignments confirmed against Election Commission and Wikipedia

24 automated checks were run. All 24 pass.
