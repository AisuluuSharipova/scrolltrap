# ScrollTrap: what makes students addicted to social media?

**Course:** Data Mining and Storage — Final Project\
**Team:** Aisuluu Sharipova, Roza Karimova (group Comse-23)\
**Teacher:** Ms. Bufatima Nurmuhammad kyzy\
**Date:** December 2026

## 1. Problem

Social media addiction is linked to poor sleep, lower mental health and lower grades.
We ask three questions:

1. Can we predict which students are at **high risk** of addiction from information known
   *before* addiction is measured (usage time, platform, age…)?
2. Are there natural **groups of students** with different usage and wellbeing profiles?
3. Does the **country** matter — are students more addicted where there is more internet,
   more phones or more money?

All code is in `analysis.ipynb` (one notebook, run from top to bottom); the results are shown in
a Streamlit dashboard (`app/app.py`).

## 2. Data (2 sources, 2 formats)

| | Source 1: Students' Social Media Addiction | Source 2: World Bank Open Data |
|---|---|---|
| Format | CSV | JSON (API answers) |
| Size | 705 students × 13 columns | 296 countries/regions; 4 indicators × 10 years (2015–2024) |
| Origin | Kaggle (author: Adil Shamim). The original page is now private; we used public copies (Kaggle `pratyushpuri/students-social-media-addiction` and a GitHub copy) — both files are byte-for-byte identical (same SHA-256) | `api.worldbank.org`, downloaded 16.12.2026 |
| Key variables | daily usage hours, platform, sleep, mental health, conflicts, **Addicted_Score (1–10)** | internet users %, mobile subscriptions per 100 people, GDP per capita (US$), urban population % |

The sources describe different things (people vs countries). They are linked by **country**:
every student gets the World Bank data of their country.

## 3. Cleaning (pandas, notebook sections 3–4)

| Check | Result / action |
|---|---|
| Missing values (students) | 0 |
| Duplicates (ignoring the ID) | **1 duplicate student** (IDs 242 and 274, Italy) removed: 705 → 704. A copy could land in both train and test |
| Ranges | ages, hours (0–24), scores (1–10), usage + sleep ≤ 24 h — no problems |
| Types | Yes/No → 1/0; target `high_risk` = Addicted_Score ≥ 7 (57.8% of students) |
| World Bank aggregates | 79 of 296 rows are regions or groups ("World", "Euro area"), not countries → removed, **217 countries** left |
| Extra spaces | some region names end with a space (`"Latin America & Caribbean "`) → stripped |
| Missing values (World Bank) | internet 13.4%, mobile 9.3%, GDP 3.7%, urban 0% of country-years are empty → dropped, **never invented**; we use the latest year that has data. 8,107 values kept |
| Ranges (World Bank) | percentages inside 0–100; mobile subscriptions are above 100 per 100 people in 64% of rows — normal (2+ SIM cards). But **Fiji 2024 = 574** (2023: 361; the real maximum elsewhere is Macao, 416) is an impossible jump → removed (limit 450). **8,106 values** left |
| Country names | 18-name dictionary (`USA` → `United States`, `Turkey` → `Turkiye`, `South Korea` → `Korea, Rep.`…) fixes 143 students. Taiwan and Vatican City are not in the World Bank list → 2 students kept, without country data |

Every step is written to `reports/cleaning_log.txt`.

## 4. Storage (SQLite)

**Why a database.** Two sources must be linked by country, and the World Bank part is a time series
(country × indicator × year). Tables with keys keep it tidy (no repeated text, clear links) and SQL
answers questions with JOIN, GROUP BY and window functions.
**Why SQLite.** About 9,700 rows in all tables; one file, no server, runs on every laptop, and the
dashboard opens it read-only. It still supports primary keys, foreign keys, CHECK rules, views
and window functions.

![schema](db/schema.png)

- `countries` — **the bridge** between the sources (219 rows: 217 World Bank + 2 extra)
- `indicators` (4) and `country_indicators` (8,106) — the World Bank time series, primary key (country, indicator, year)
- `platforms` (12) and `students` (704) — the survey
- `student_segments` — clustering results written back to the database
- views `country_latest` (latest year per country and indicator, `ROW_NUMBER() OVER`) and
  `country_profile` (one row per country with the 4 latest values)

After loading: **0 foreign-key problems**.

**SQL** (written out in notebook section 6, nine questions Q1–Q9 plus the segment check; the dashboard reads the same queries from `db/queries.sql`): GROUP BY/HAVING, CASE bands, CTEs, multi-table JOINs,
`RANK()`, `LAG()`, `FIRST_VALUE()`/`LAST_VALUE()`, both sources in one answer (`country_context`),
data-quality queries (`data_coverage`, `unmatched_countries`).

## 5. Exploration

| Figure | Finding |
|---|---|
| `eda_01` | Addicted_Score is 2–9; 57.8% high risk — classes are balanced enough |
| `eda_02` | usage hours vs score: r = 0.83 |
| `eda_03` | mental health (r = −0.95) and conflicts (r = +0.93) are almost copies of the target → leakage warning |
| `eda_04` | highest scores: Snapchat and WhatsApp 7.46, TikTok 7.43; lowest: LinkedIn 3.81, LINE 3.00 |
| `eda_05` | under 3 h/day: score 3.9, sleep 8.2 h; over 7 h/day: score 8.5, sleep 5.1 h |
| `eda_06` | 24 countries with 10+ students: more mobile phones, internet, GDP and city life go with a **lower** average score (Spearman ρ −0.57 for mobile phones, p = 0.004; −0.36 to −0.40 for the others, p 0.05–0.08). USA 8.60, Japan 3.48 |
| `eda_07` | by income group: lower-middle 7.27, upper-middle 6.75, high income 6.09 |
| `eda_08` | World Bank coverage per year: the internet and mobile indicators have the most gaps, 2024 is not complete yet |

SQL also shows the time series: internet users in India grew from 14.9% (2015) to 64.9% (2024).

![countries](reports/figures/eda_06_country_context.png)

## 6. Mining

### Task 1 — Classification: high addiction risk

- **Target:** `high_risk` (Addicted_Score ≥ 7). **Split first:** 80/20 stratified (563 / 141).
  5-fold stratified CV on the training part only. Scaling and one-hot encoding inside a `Pipeline`.
- **Baselines:** (1) always predict the most frequent class; (2) **one rule** "daily hours ≥ t", with t chosen on the
  training part (t = 4.5) — a much harder baseline to beat. **Models:** Logistic Regression, Random Forest.
- **Feature sets:** *honest* (age, gender, academic level, platform, relationship status, usage
  hours); *honest + sleep*; *leaky* (+ mental health, conflicts, affects academics).
- **Metrics:** F1 and ROC-AUC (accuracy alone hides mistakes).

| Features | Model | CV F1 | Test F1 | Test ROC-AUC | Test accuracy |
|---|---|---|---|---|---|
| honest | Baseline: most frequent | 0.732 | 0.735 | 0.500 | 0.582 |
| honest | Baseline: rule hours ≥ 4.5 | 0.845 | 0.855 | 0.920 | 0.837 |
| honest | **Logistic Regression** | **0.905** | **0.898** | **0.956** | **0.879** |
| honest | Random Forest | 0.887 | 0.893 | 0.955 | 0.872 |
| honest + sleep | Logistic Regression | 0.923 | 0.901 | 0.959 | 0.887 |
| honest + sleep | Random Forest | 0.934 | 0.908 | 0.967 | 0.894 |
| leaky | Logistic Regression | 1.000 | 0.994 | 0.998 | 0.993 |

The final model is chosen by **CV F1 on honest features** (never by the test set): Logistic
Regression. On the test set: 49 true low, 75 true high, 10 false alarms, 7 missed high-risk
students. Permutation importance: usage hours (F1 drop 0.26) ≫ platform (0.05) > academic level
(0.02); gender ≈ 0.

![task 1](reports/figures/mining_01_classification_comparison.png)

### Task 2 — Clustering: student segments

- **Features:** behaviour only — daily usage hours and sleep (scaled). Addicted_Score is **not** used, and
  neither are mental health and conflicts: Task 1 shows they are *results* of addiction (r = −0.95 / +0.93),
  so groups built on them would be built on almost the score itself, and checking them with the score would prove nothing.
- **Baselines:** silhouette with random labels; K-Means on shuffled data (each column shuffled on
  its own, so links between columns disappear).
- **Choosing k:** silhouette is highest at k = 2 (0.537). We chose **k = 3** (0.413) because the middle group
  is the useful one for early warning. Stable: mean ARI 1.00 over 10 random seeds.
- **Baselines, read honestly:** random labels ≈ 0 → the groups are far from random. Shuffled data reaches 0.364,
  only a little lower: with two columns K-Means can always cut a cloud into parts. So the groups are **cuts along one
  strong trend** (more hours ↔ less sleep, r = −0.79), not separate islands. They are still useful: the
  addiction score, which K-Means never saw, rises clearly from group to group.

| Segment | Students | Usage h | Sleep h | Mental health | Conflicts | Addicted_Score | High risk |
|---|---|---|---|---|---|---|---|
| Balanced users | 236 | 3.64 | 8.06 | 7.23 | 2.04 | 4.94 | 15% |
| Warning zone | 257 | 4.92 | 6.83 | 6.21 | 2.75 | 6.45 | 62% |
| Heavy scrollers | 211 | 6.35 | 5.59 | 5.14 | 3.87 | 8.09 | 100% |

![segments](reports/figures/mining_05_segments.png)

## 7. Data leakage check

| Risk | What we did | Evidence |
|---|---|---|
| Duplicate rows in train and test | removed 1 duplicate in cleaning; checked "twins" (same features, other ID) | 6 test students have a twin in train; final-model F1 without them 0.906 (with them 0.898) → twins do not explain the score |
| Preprocessing learns from test data | split first; scaler and encoder inside `Pipeline` | notebook section 8 |
| Model choice on test data | final model chosen by CV on the training part; the rule threshold t is also chosen on train | CV table |
| IDs and the target as features | `student_id`, `addicted_score`, raw `country` excluded | feature lists |
| **Consequence features** | mental health, conflicts, "affects academics" are results of addiction | F1 0.898 → 0.994 when added: too good to be true |
| Sleep | can be cause or consequence → separate experiment, not in the final model | F1 0.908 (RF) |
| **Group leakage (country features)** | all students of one country share the same World Bank numbers, so the numbers act like a country name tag. We compared random-split CV with CV split **by country** (StratifiedGroupKFold) | Random Forest: honest 0.887 / 0.859, with World Bank **0.955 / 0.857** (random / by country) → the gain disappears for new countries. Logistic Regression: 0.905 / 0.878 → 0.917 / 0.888, a small real gain. Final model: no country features |

![group leakage](reports/figures/mining_03_country_leakage.png)

## 8. Application

`python -m streamlit run app/app.py` — six pages: **Overview** (KPIs and charts with filters),
**Am I at risk?** (honest model + nearest segment by hours and sleep), **Student segments**, **Countries** (world map,
World Bank indicator vs addiction, income groups, internet time series), **SQL explorer** (prepared
queries + own SELECT queries on a read-only connection) and **Models & leakage**. The dashboard
does not analyse anything; it reads the database, the saved models and `reports/metrics.json`. If the models were
saved by another scikit-learn version (e.g. trained in Google Colab), it retrains the **same** final models from the
database — same columns, settings, split and seed — instead of loading an incompatible file.

## 9. Limitations and mistakes

- **The students data looks synthetic or simplified:** Addicted_Score follows usage hours almost in a
  straight line and many rows repeat one pattern. The *methods* are valid; the *findings* are not
  facts about real students.
- **Self-reported scores and an uneven sample** (India 53 students, many countries 1 student);
  country results use only countries with 10+ students.
- **Country results are correlation, not cause,** with only 24 countries; only the mobile-phone
  link is clearly not chance. A country average says nothing sure about one person (ecological fallacy).
- **World Bank gaps:** the "latest year" is not the same for all countries (mostly 2024, for a few countries 2015–2023).
- **k = 3** is a judgement call (k = 2 has the higher silhouette), and the groups are cuts along one trend, not islands.
- **Few students with unusual habits:** for e.g. 10+ hours a day the model has almost no examples, so its answer there is a guess.
- **Mistakes we made and fixed:** a placeholder SQL query; wrong column names; clustering first used mental health and conflicts (results of addiction); a window-function query
  that ranked platforms with 1 student; an SQL result without ORDER BY, so the row order (and the train/test
  split) could differ between computers; a first conclusion about country features that was too strong. Details in `AI_LOG.md`.

## 10. Conclusion

The strongest honest predictor of student addiction risk is **daily usage time** (F1 0.90 vs 0.74
majority baseline, 0.86 for the one rule "hours ≥ 4.5"). By behaviour alone students fall into three segments, from
*Balanced users* (15 % high-risk) to *Heavy scrollers* (100 %), who sleep about 2.5 hours less. Students from countries with more mobile phones and higher income have
a lower average score, but country data does not help to predict a single student in a new country.
The main lesson: the most impressive scores (F1 0.99, Random Forest 0.955 with country data) came
from leakage, and only careful checks showed it.
