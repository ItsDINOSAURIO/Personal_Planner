# Research Audit Report (40 Primary Records)

Audit date: **2027-01-01**. All 40 primary records listed in `discovery/topics/*/files/sources.md` were checked online against PubMed / AHA.

## Summary

| Topic | Verified | Corrected | Verified w/ Note | Unverified PMID | Total |
|---|---:|---:|---:|---:|---:|
| Nutrition | 10 | 0 | 0 | 0 | 10 |
| Biomechanics & Strength | 10 | 0 | 0 | 0 | 10 |
| Sleep & Recovery | 9 | 1 | 0 | 0 | 10 |
| Leisure & Scheduling | 8 | 0 | 1 | 1 | 10 |
| **Total** | **37** | **1** | **1** | **1** | **40** |

## Notable Findings & Planner Rule Links

1. **FLAG — Unverified PMID (`leisure-scheduling` #4):** `PMID:40812042` **does not resolve** in PubMed. It is stored in the DB with `audit_status='unverified-pmid'` and excluded from active rules until replaced with a verified citation (candidate replacement found: *World Psychiatry* June 2025 meta-review on physical activity as adjunctive treatment in mental disorders).
2. **RESOLVED — Search lead upgraded (`sleep-recovery` #8):** Watson, Badr et al. (2015) AASM/SRS joint consensus verified as **`PMID:26039963`** (companion methodology paper: `PMID:26194576`). Establishes ≥7 h/night guideline (`Day 2` 7.5 h meets minimum; `Day 1`/`Day 3` 8 h optimal).
3. **RESOLVED — Unassessed reference verified (`sleep-recovery` #10):** Hachenberger, Li & Lemola (2023), **`PMID:36116773`**, studied young adults aged **18–25** (matches user age 23). Physical activity **before 14:00** predicted longer sleep duration; moderate PA predicted better sleep quality in males — directly supporting the 06:00 / 08:00 gym slots.
4. **Quantitative Nutrition Guardrails:**
   - **Deficit cap (`PMID:34623696`, Murphy & Koehler 2022):** energy deficits >~500 kcal/day impair lean mass gains during resistance training.
   - **Protein threshold (`PMID:36057893`, Tagawa et al. 2022):** strength benefit rose 0.72% per +0.1 g/kg/d and plateaued near **1.5 g/kg/day** (~134 g at 89 kg), whereas the original HTML used **1.8 g/kg** (160 g). The rules engine exposes `protein_g_per_kg` as a configurable setting and displays both numbers.
   - **Volume (`PMID:35146569`, Roth, Schoenfeld & Behringer 2022):** moderate volume (3–4 sets) suffices during recomposition.
5. **Safety & Machine Equivalence:**
   - **ACSM Position Stand (`PMID:41843416`, Currier et al.):** free weights vs machines showed minimal difference in primary strength/hypertrophy outcomes when volume/effort are matched — supporting leg press and chest-supported rows for cervical comfort.
   - **AHA warning signs:** chest symptoms lock loaded/high-effort sessions until clinically cleared.
6. **Sleep-Loss Adjustment (`PMID:35708888`, Craven et al. 2022; `PMID:36472094`, Lopes et al. 2023):** acute sleep loss (≤6 h) drops performance (~7.56%, worse in PM and endurance >30 min), triggering an automatic recovery reduction when logged.
7. **Indirect Applicability Note (`leisure-scheduling` #8):** Timonen et al. (2025, `PMID:40791916`) focuses on adolescents; kept as contextual evidence only.
