# Election Prediction & Zone Classification Algorithm Documentation

This document outlines the methodology, parameters, and algorithms used in the KTM-7 Election Analytics system to predict election outcomes and classify wards into strategic zones.

## 1. Core Definitions

The system categorizes voters based on specific demographic criteria to identify potential supporters.

### **Swing Voters**
"Swing Voters" are defined as young, unmarried individuals who are considered more likely to change their voting preference or be open to new political alternatives.
*   **Parameters:**
    *   **Age:** 30 years or younger (≤ 30).
    *   **Marital Status:** Unmarried (identified by missing or empty "Spouse Name" in the voter roll).
    *   **Logic:** `Age <= 30 AND Spouse_Name is Empty/Null`

### **First-Time Voters**
Voters who are likely voting for the first time in a major election.
*   **Parameters:**
    *   **Age:** Between 18 and 22 years inclusive (18-22).

### **Young Voters**
A broader category of youth electorate.
*   **Parameters:**
    *   **Age:** 18 to 35 years.

---

## 2. Zone Classification Algorithm

Wards are classified into **Green**, **Yellow**, or **Red** zones based on a comprehensive Scoring System (0-100 points). This score indicates the "Win Probability" for the candidate.

### **Scoring Factors (Total 100 Points)**

| Factor | Max Points | Description | Calculation Logic |
| :--- | :--- | :--- | :--- |
| **RSP Member Strength** | **30** | Measures the grassroots network strength. | 12.5 members = 1 point (Capped at 375 members = 30 points). |
| **Opposition Analysis** | **30** | Evaluates the weakness and fragmentation of the opposition. | **Dominance Score:** (100 - Top Party %)/4.<br>**Fragmentation Bonus:** +5 points if top party < 45% AND 2nd party > 25%. |
| **Swing Potential** | **20** | Higher swing voter % increases opportunity. | Swing Voter % × 0.5 |
| **First-Time Impact** | **15** | New voters are easier to capture. | First-Time Voter % × 0.3 |
| **Youth Demographic** | **5** | General youth population align with new leadership. | Young Voter % × 0.15 |

### **Opposition Analysis (Detailed Breakdown)**

This metric determines how "beatable" the current incumbents are. It relies on the principle that it is easier to win against a divided opposition than a unified one.

#### **1. Dominance Score**
*   **Formula:** `Dominance % = (Votes for Top Party / Total Votes) * 100`
*   **Scoring:** We convert this to a weakness score: `(100 - Dominance %) / 4`.
*   *Logic:* The lower the dominance of the top party, the higher our score. If a party usually wins with 70% of the vote, it's very hard to beat. If they win with only 35%, it's much easier.

#### **2. Fragmentation Bonus (+5 Points)**
*   **Definition:** The opposition is considered "Fragmented" if:
    *   Top Party has **< 45%** vote share.
    *   Second Party has **> 25%** vote share.
*   *Logic:* When two big parties (e.g., NC and UML) are fighting closely, they split the traditional vote bank. A third emerging force (RSP) can sneak through and win with a smaller consolidated base (often around 30-35%).

---

### **Real-World Examples from KTM-7**

#### **Scenario A: The "Fragmented" Opportunity (High Score)**
*   **Location:** **Kathmandu Ward 16**
*   **Data:**
    *   Top Party (UML): **37.1%**
    *   Second Party (NC): **35.9%**
*   **Analysis:**
    *   **Dominance:** Low (37.1%). The winner barely scraped by.
    *   **Fragmentation:** **YES**. Both parties are neck-and-neck.
    *   **Result:** This ward gets a **High Priority** classification (Green Zone). RSP only needs to turn a small percentage of voters to overtake both, as they are busy fighting each other.

#### **Scenario B: The "Unified" Fortress (Low Score)**
*   **Location:** **Kathmandu Ward 18**
*   **Data:**
    *   Top Party (UML): **58.9%**
    *   Second Party: ~30%
*   **Analysis:**
    *   **Dominance:** High (Almost 60%). The incumbent is very strong.
    *   **Fragmentation:** **NO**. One party has a clear majority.
    *   **Result:** This ward gets a **Low Priority** classification (Red Zone). It would take massive resources to swing 10-15% of loyal voters away from the dominant party.

---


### **Zone Thresholds**

Based on the total score calculated above, wards are assigned a color code:

*   **🟢 GREEN ZONE (High Probability)**
    *   **Score:** ≥ 50 points
    *   **Confidence:** High (60% - 95%)
    *   **Strategy:** Maximize turnout, protect base.

*   **🟡 YELLOW ZONE (Competitive)**
    *   **Score:** 30 - 49.9 points
    *   **Confidence:** Medium (40% - 70%)
    *   **Strategy:** Aggressive Swing Voter conversion, exploit fragmented opposition.

*   **🔴 RED ZONE (Difficult)**
    *   **Score:** < 30 points
    *   **Confidence:** Low (10% - 40%)
    *   **Strategy:** Long-term groundwork, focus on specific pockets/communities.

---

## 3. Vote Projection Algorithm

The "Projected Vote" calculation estimates the potential total votes a candidate might receive by combining their solid base with a conversion of target demographics.

### **The Formula**

$$ \text{Projected Votes} = \text{Base Votes} + \text{Target Conversion} $$

**Where:**

1.  **Base Votes (`rspBase`):**
    *   Currently calculated as the total number of **Registered Gen-Z/RSP Members** in that ward.
    *   *Assumption:* Registered members are confirmed votes.

2.  **Target Conversion (`targetVoters`):**
    *   The system attempts to "capture" the undecided/new vote.
    *   **Potential Pool:** Sum of (Swing Voters + First-Time Voters + Young Voters).
        *   *Note: Overlaps are handled by capping at the total non-base population.*
    *   **Cap:** The conversion cannot exceed the number of available voters who are NOT already members (Non-RSP Voters).

### **Execution In Code**
```python
# Pseudo-code representation of the logic found in app.js & analyze_zones.py

Potential_Votes = (Swing_Voters_Count + First_Time_Voters_Count + Young_Voters_Count)
Available_Non_Member_Voters = Total_Voters - Registered_Members

# We take the minimum to ensure we don't project more votes than exist
Target_Conversion = MIN(Potential_Votes, Available_Non_Member_Voters)

Final_Projection = Registered_Members + Target_Conversion
```

---

## 4. Confidence Score

The confidence score represents the algorithm's certainty in the categorization, not just the vote count.

*   **Green Zone Confidence:** `MIN(95, 60 + Score * 0.35)`
*   **Yellow Zone Confidence:** `40 + (Score - 30) * 1.5`
*   **Red Zone Confidence:** `MAX(10, Score * 1.3)`

---

## Summary of Data Sources used for this Algorithm

1.  **Voter Roll (2082):** Used to extract Age, Gender, Marital Status (for Swing calculation), and Community (Surname).
2.  **RSP Membership Data:** "ktm 7.xlsx" used for Base Vote calculation.
3.  **Local Election Results (2079):** Used to calculate Opposition Dominance and Fragmentation.
