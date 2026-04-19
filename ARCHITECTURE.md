# Nepal Election Analytics Dashboard — System Architecture

## Overview

The Nepal Election Analytics Dashboard is a **static-first web application** that provides comprehensive election intelligence for all 165 House of Representatives (HoR) constituencies in Nepal. It runs entirely on pre-built JSON files with no backend server required.

---

## System Architecture

```mermaid
graph TB
    subgraph Sources["Data Sources"]
        CSV["Voter Roll CSVs<br/>(per constituency)"]
        ELEC["2079 Election Results<br/>(VictoryMargins.csv)"]
        RSP["RSP Membership Lists<br/>(rsp_members_full.csv)"]
        CAND["2082 Candidate Data<br/>(ktm7_candidates_2082.json)"]
        GEO["GeoJSON Boundaries<br/>(Ward + National)"]
    end

    subgraph Processing["Processing Pipeline"]
        LOAD["integrate_analytics.py"]
        FIX["fix_names.py"]
        COMM["fix_communities.py"]
        QA["qa_audit.py"]
    end

    subgraph Output["Generated Data"]
        IDX["index.json<br/>(165 entries, summary)"]
        CONST["165 constituency JSONs<br/>(Kathmandu_7.json, etc.)"]
        ZONES["zones.json<br/>(KTM-7 specific)"]
        SWOT["swot_analysis.json<br/>(KTM-7 specific)"]
    end

    subgraph Frontend["Dashboard (Static)"]
        HTML["index.html"]
        CSS["styles.css"]
        JS["app.js"]
        LEAFLET["Leaflet Maps"]
        CHART["Chart.js"]
    end

    CSV --> LOAD
    ELEC --> LOAD
    RSP --> LOAD
    LOAD --> CONST
    LOAD --> IDX
    FIX --> CONST
    COMM --> CONST
    QA --> CONST
    CONST --> JS
    IDX --> JS
    ZONES --> JS
    SWOT --> JS
    CAND --> JS
    GEO --> LEAFLET
    JS --> HTML
    CSS --> HTML
    LEAFLET --> HTML
    CHART --> HTML
```

---

## Data Pipeline

### Phase 1: Voter Data Extraction

Each constituency's voter data comes from Election Commission of Nepal CSV files. The script `integrate_analytics.py` processes them in 4 phases:

```mermaid
flowchart LR
    A["Phase 1<br/>Name Mapping"] --> B["Phase 2<br/>Election Results"]
    B --> C["Phase 3<br/>Migration Risk"]
    C --> D["Phase 4<br/>Path to Victory"]
```

**Phase 1 — Name Mapping**: Builds a Nepali-to-English constituency name map from the CSV headers, then uses it to identify correct JSON files.

**Phase 2 — Election 2079 Integration**: Reads `VictoryMargins.csv` to add winner, runner-up, margin, and RSP-specific results to each constituency.

**Phase 3 — Migration Risk Flags**: Analyzes polling station data for demographic patterns suggesting high out-migration risk.

**Phase 4 — Path to Victory Calculation**: Computes the strategic metrics needed to assess RSP's chances in each constituency.

---

## Core Calculations

### Path to Victory Formula

This is the key strategic metric. For each constituency:

```
estimated_turnout = int(total_voters × 0.65)
win_target        = int(estimated_turnout × 0.33) + 1
votes_needed      = max(win_target - rsp_base_votes, 0)
capture_rate      = (votes_needed / swing_pool) × 100
```

**Worked Example — Kathmandu 7:**

| Variable | Value | How Computed |
|----------|-------|--------------|
| `total_voters` | 66,579 | Sum of all polling station totals |
| `rsp_base_votes` | 1,417 | Sum of RSP members across all wards |
| `estimated_turnout` | 43,276 | `int(66579 × 0.65)` |
| `win_target` | 14,282 | `int(43276 × 0.33) + 1` |
| `swing_pool` | 65,162 | `66579 - 1417` |
| `votes_needed` | 12,865 | `14282 - 1417` |
| `capture_rate` | 19.7% | `(12865 / 65162) × 100` |
| `difficulty` | competitive | 15% ≤ 19.7% < 25% |

### Difficulty Tiers

| Tier | Capture Rate | Interpretation |
|------|-------------|----------------|
| Favorable | < 15% | Strong RSP base, high chance |
| Competitive | 15% – 24.9% | Winnable with focused campaign |
| Challenging | 25% – 39.9% | Requires significant swing |
| Difficult | ≥ 40% | Uphill battle, low base |

### Swing Voters

```
swing_voters = sum(voters with no party affiliation or weak commitment per station)
```

These are voters who changed their vote between 2074 and 2079 elections, or first-time voters who haven't shown party loyalty.

### First-Time Voters

```
first_time_voters = count(voters in 18-25 age band who were not registered in 2079)
```

---

## Data Schema

### Constituency JSON Structure

Each constituency file (e.g., `Kathmandu_7.json`) contains:

```
{
  // Basic Info
  "province": "Bagmati Province",
  "district": "Kathmandu",
  "constituency": 7,
  "local_levels": ["Kathmandu", "Nagarjun", "Tarakeshwor"],

  // Demographics
  "total_voters": 66579,
  "total_male": 31948,
  "total_female": 34631,
  "swing_voters": 7963,
  "first_time_voters": 1983,
  "average_age": 49.7,

  // Age Distribution
  "age_distribution": {
    "18-25": 3944, "26-35": 11444, "36-50": 21055,
    "51-65": 17805, "65+": 12330
  },

  // Top Communities (ethnic/caste groups)
  "top_communities": {
    "श्रेष्ठ": 9505, "महर्जन": 4700, ...
  },

  // Polling Stations (per-station breakdown)
  "polling_stations": [
    {
      "name": "...", "municipality": "Nagarjun", "ward": "1",
      "total": 3769, "male": 1802, "female": 1967,
      "swing_voters": 488, "first_time": 117,
      "top_community": {...}, "female_ratio": 52.2,
      "migration_risk": "none"
    }, ...
  ],

  // RSP Membership (ward-level)
  "rsp_members": { "Kathmandu||16": 377, ... },

  // 2079 Election Results
  "election_2079": {
    "winner_party": "RSP", "runner_up_party": "UML",
    "margin_absolute": 1943, "margin_pct": 5.39,
    "rsp_candidate": "गणेश पराजुली",
    "rsp_votes": 8743, "rsp_vote_share": 24.25, "rsp_rank": 1
  },

  // Strategic Analysis
  "path_to_victory": { ... },
  "migration_risk_score": 0.0
}
```

### Index JSON

`index.json` contains summary data for all 165 constituencies, enabling fast national-level views without loading individual files:

```
[
  {
    "id": "Kathmandu_7", "file": "Kathmandu_7.json",
    "province": "Bagmati Province", "district": "Kathmandu",
    "constituency": 7,
    "total_voters": 66579, "total_male": 31948, "total_female": 34631,
    "total_stations": 29,
    "swing_voters": 7963, "first_time_voters": 1983,
    "winner_2079": "RSP", "margin_2079": 5.39,
    "rsp_vote_share_2079": 24.25, "rsp_rank_2079": 1,
    "required_capture_rate": 19.7, "difficulty": "competitive",
    "local_levels": [...], "migration_risk_score": 0.0
  }, ...
]
```

---

## Dashboard Components

```mermaid
graph LR
    subgraph National["National View"]
        N1["Constituency Explorer<br/>(filter, search, sort)"]
        N2["Province Overview<br/>(aggregated stats)"]
        N3["National Map<br/>(165 boundaries)"]
    end

    subgraph Constituency["Constituency View"]
        C1["Dashboard KPIs"]
        C2["Demographics<br/>(age, gender, community)"]
        C3["Polling Stations<br/>(searchable grid)"]
        C4["Election Intelligence<br/>(2079 results, margin)"]
        C5["Swing Voter Analysis"]
        C6["Path to Victory"]
    end

    subgraph KTM7["KTM-7 Specific"]
        K1["Zone Analysis<br/>(green/yellow/red)"]
        K2["Ward Map<br/>(Leaflet + GeoJSON)"]
        K3["SWOT Analysis"]
        K4["Vote Projection"]
        K5["2082 Candidates"]
    end
```

### Rendering Flow

1. On page load, `index.json` is fetched and the constituency selector populates
2. When a constituency is selected, its JSON file is loaded
3. Each dashboard section renders independently from the loaded data
4. Charts use Chart.js; maps use Leaflet with GeoJSON overlays
5. KTM-7 gets additional sections (zones, SWOT, candidates) loaded from separate data files

---

## Data Integrity

| Check | Formula | Tolerance |
|-------|---------|-----------|
| Voter Total | `total == male + female` | Exact |
| Age Sum | `sum(age_bands) == total` | Exact |
| Station Sum | `sum(station.total) == total` | Exact |
| Station Math | `station.total == station.male + station.female` | Exact |
| P2V Turnout | `int(total × 0.65)` | Exact |
| P2V Win Target | `int(turnout × 0.33) + 1` | Exact |
| Index Sync | All index fields match JSON | Exact |

Automated QA runs validate all 165 constituencies with **0 tolerance for errors**.

---

## File Structure

```
KTM-7/
├── website/
│   ├── index.html          # Main dashboard page
│   ├── app.js              # All dashboard logic (1782 lines)
│   ├── styles.css          # Full styling (94KB)
│   └── data/
│       ├── constituencies/
│       │   ├── index.json                # Summary of all 165
│       │   ├── Kathmandu_7.json          # Per-constituency data
│       │   ├── Chitawan_2.json
│       │   └── ... (165 files)
│       ├── ward_boundaries/              # GeoJSON per constituency
│       ├── nepal_constituencies.geojson  # National boundary data
│       ├── ktm7_wards.geojson           # KTM-7 ward boundaries
│       ├── ktm7_candidates_2082.json    # 2082 candidate data
│       ├── zones.json                   # KTM-7 zone classification
│       ├── swot_analysis.json           # KTM-7 SWOT
│       └── constituency_name_map.json   # Nepali↔English mapping
├── scripts/
│   ├── integrate_analytics.py    # Main processing pipeline
│   ├── fix_names.py              # Name mismatch fixes
│   ├── fix_communities.py        # ZWNJ duplicate fix
│   ├── qa_audit.py               # Automated QA (165 checks)
│   └── qa_manual_15.py           # Manual fact-check (15 deep)
├── server.js                     # Simple HTTP server
├── ARCHITECTURE.md               # This document
└── README.md
```
