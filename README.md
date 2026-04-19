# Nepal Election Analytics: "Path to Victory" Calculator

![License](https://img.shields.io/badge/License-MIT-blue.svg)
![Status](https://img.shields.io/badge/Status-Sanitized-green.svg)
![Coverage](https://img.shields.io/badge/Coverage-165%20Constituencies-orange.svg)

A comprehensive data-driven dashboard analyzing the 2082 (2026) electoral landscape of Nepal. This system provides a "Path to Victory" (P2V) framework for 165 Federal constituencies, leveraging demographic shifts, youth sentiment (the "Balen/Rabi Factor"), and historical fragmentation patterns.

---

## ≡ƒôè Core Analytical Frameworks

### 1. The Path to Victory (P2V) Formula
The system calculates a realistic "Win Target" for a challenger (RSP) based on two competing metrics:
1.  **Incumbency Floor**: 85% of the 2079 election winner's total votes, adjusted for projected turnout.
2.  **Fragmentation Floor**: Estimated Turnout divided by the **Effective Number of Parties (ENP)**.

$$\text{Win Target} = \max\left( \text{Winner}_{2079} \times 0.85, \frac{\text{Estimated Turnout}}{\text{ENP} + 1} \right)$$

### 2. Electoral Indices (HHI & ENP)
The system uses the **Herfindahl-Hirschman Index (HHI)** — traditionally a market concentration metric — to measure political dominance.
*   **HHI**: Calculated as the sum of squared vote shares $\sum (s_i^2)$.
*   **ENP (Effective Number of Parties)**: Calculated as the reciprocal of HHI ($1/\text{HHI}$).
    *   *High ENP (>4.0)*: Highly fragmented; a third party can win with ~25% of the vote.
    *   *Low ENP (<2.5)*: Two-party dominance; extremely difficult for new entrants.

### 3. Voter Persona Classification
*   **Swing Voters**: Individuals ≤ 30 years old AND unmarried. This demographic is identified as the most persuadable "anti-establishment" block.
*   **First-Time Voters**: Age 18–22. Pure "Clean Slate" voters with no prior party baggage.
*   **Capture Rate**: The percentage of the "Swing Pool" a candidate must secure to reach the Win Target after counting their base members.

---

## ≡ƒûí∩╕Å Dashboard Features

### ≡ƒ📍 Electoral Zoning
Wards are classified into three strategic zones based on a 0-100 probability score:
*   ≡ƒƒó **Green Zone (High Probability)**: Score ΓëÑ 50. Strong base + divided opposition.
*   ≡ƒƒí **Yellow Zone (Competitive)**: Score 30-49. High swing potential; requires heavy ground mobilization.
*   ≡ƒö┤ **Red Zone (Difficult)**: Score < 30. Hardened incumbency; focus on long-term narrative shifts.

### ≡ƒôè Demographic Deep-Dives
*   **Surname-based Community Maps**: Top 20 ethnic/caste blocks per constituency.
*   **Age Pyramids**: Visualizing the "Youth Bulge" across all 7 provinces.
*   **Migration Risk Score**: Estimated percentage of absent voters (abroad).

---

## ≡ƒèù Repository Structure

```text
Γö£ΓöÇΓöÇ website/               # Main Dashboard App (Static JS)
Γöé   Γö£ΓöÇΓöÇ data/            # Pre-computed Analytics Engine
Γöé   Γöé   Γö£ΓöÇΓöÇ constituencies/ # 165 JSON files (Sanitized)
Γöé   Γöé   ΓööΓöÇΓöÇ index.json      # National master index
Γöé   Γö£ΓöÇΓöÇ styles.css       # Premium Glassmorphism UI
Γöé   ΓööΓöÇΓöÇ app.js           # Core calculation & Visualization logic
Γö£ΓöÇΓöÇ scripts/               # Data Pipeline (Python)
Γöé   Γö£ΓöÇΓöÇ calculate_demographics.py
Γöé   ΓööΓöÇΓöÇ fix_enp.py        # HHI/ENP implementation
ΓööΓöÇΓöÇ README.md              # Documentation
```

---

## ≡ƒöÆ Security & Privacy (Sanitization)
This repository has been sanitized to protect PII (Personally Identifiable Information):
*   **RSP Members List**: All individual names and phone numbers have been removed from the constituency JSON files.
*   **Voter Records**: No individual voter roll data is included.
*   **Aggregate Data**: Only statistical counts (e.g., total members, community counts) are retained for analytical integrity.

---

## ≡ƒÜÇ Getting Started
The dashboard is static and can be run without a backend:
1.  Clone the repository.
2.  Open `website/index.html` in any modern browser.
3.  Select a Province -> District -> Constituency to begin the analysis.

---
*Developed for the "Path to Victory" Strategic Initiative.*
