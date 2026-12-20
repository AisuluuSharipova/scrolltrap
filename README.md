# ScrollTrap — what makes students addicted to social media?

**Team:** Aisuluu Sharipova, Roza Karimova (group Comse-23) · **Teacher:** Ms. Bufatima Nurmuhammad kyzy

Final project, **Data Mining and Storage**. Two data sources (CSV + JSON) → cleaning with pandas →
SQLite database → SQL and charts → two mining tasks with baselines and leakage checks → dashboard.

The project has **two parts**:

| Part | File | What it does |
|---|---|---|
| Analysis | `analysis.ipynb` | everything from raw files to models, step by step, with explanations in simple English |
| Dashboard | `app/app.py` | an interactive app (Streamlit) that shows the results; it only reads what the notebook created |

## How to run (Windows, macOS, Linux)

Open a terminal **in the project folder** (on Windows: open the folder, click the address bar,
type `cmd`, press Enter). Then:

```bash
python -m pip install -r requirements.txt     # 1. install the libraries (once)
python -m notebook analysis.ipynb             # 2. opens the notebook in the browser -> Run > Run All Cells
python -m streamlit run app/app.py            # 3. starts the dashboard at http://localhost:8501
```

**Analysis in Google Colab instead of step 2:** zip the project folder (`scrolltrap_team.zip`), open
[colab.research.google.com](https://colab.research.google.com) → *Upload* → `analysis.ipynb` → *Runtime → Run all*.
When asked, upload the zip. The last cell downloads `scrolltrap_outputs.zip`: unzip it into the project folder
(it replaces `db/`, `models/`, `reports/`, `data/clean/`) and start the dashboard (step 3). If Colab has another
scikit-learn version than your computer, the dashboard retrains the same models in a few seconds.

- Step 2 can also be done in **VS Code** (open `analysis.ipynb` → *Run All*), or without a browser:
  `python -m jupyter nbconvert --to notebook --execute --inplace analysis.ipynb`.
- The World Bank files are downloaded by the notebook if `data/raw/worldbank/` is empty; saved files are never changed.
- Use `python -m streamlit ...`, not just `streamlit ...`. On Windows the short command often fails
  with *"streamlit is not recognized"*, because the Scripts folder is not in PATH.
  If `python` is not found, use `py` instead.
- The world map on the *Countries* page needs an internet connection (Plotly downloads the map
  shapes). Everything else works offline.

## Data sources

| # | Source | Format | Size | Where from |
|---|---|---|---|---|
| 1 | Students' Social Media Addiction (Adil Shamim) | CSV | 705 rows × 13 columns | Kaggle `adilshamim8/social-media-addiction-vs-relationships` (now **private**). We used public copies: Kaggle `pratyushpuri/students-social-media-addiction` and `github.com/rizanpradiya/Analyzing-Social-Media-Addiction-Among-Students` — the two files are byte-for-byte identical (same SHA-256) |
| 2 | World Bank Open Data API | JSON | 5 files: 296 countries/regions + 4 indicators × 2015–2024 | `api.worldbank.org/v2/country?format=json` and `api.worldbank.org/v2/country/all/indicator/<CODE>?date=2015:2024&format=json` |

World Bank indicators: `IT.NET.USER.ZS` (internet users, % of population), `IT.CEL.SETS.P2`
(mobile subscriptions per 100 people), `NY.GDP.PCAP.CD` (GDP per capita, US$),
`SP.URB.TOTL.IN.ZS` (urban population, %). Raw files are in `data/raw/` and are never changed.

## Project structure

```
scrolltrap/
├── analysis.ipynb            the whole analysis (run this first)
├── app/app.py                the dashboard
├── requirements.txt
├── data/
│   ├── raw/                  students_addiction.csv + worldbank/*.json  (never changed)
│   └── clean/                cleaned tables (written by the notebook)
├── db/
│   ├── schema.sql            CREATE TABLE / CREATE VIEW (keys, foreign keys, CHECK rules)
│   ├── queries.sql           the SQL queries used by the dashboard (the same SQL is written out in the notebook)
│   ├── draw_schema.py        optional: redraws schema.png from the database (needs Graphviz)
│   ├── schema.png            schema picture
│   └── scrolltrap.db         the SQLite database (written by the notebook)
├── models/                   trained models (written by the notebook)
├── reports/
│   ├── figures/              all charts (PNG)
│   ├── metrics.json          all results (read by the dashboard)
│   └── cleaning_log.txt      every cleaning step and what it changed
├── REPORT.md / REPORT.pdf    project report
├── AI_LOG.md                 AI usage log
└── docs/DEFENCE_GUIDE_RU.md  defence preparation (in Russian)
```

## Notebook sections

1. Setup · 2. Load raw data (CSV + JSON) · 3. Clean students · 4. Clean World Bank and connect the
sources · 5. Database · 6. SQL questions (every SELECT is written in the cell, with a plain-English
explanation before it and the finding after it) · 7. Charts · 8. Task 1: classification + leakage checks ·
9. Task 2: clustering · 10. Save models · 11. Results and limitations

## Main results

| What | Result | Baseline |
|---|---|---|
| Task 1: high-risk classification, honest features (Logistic Regression) | test F1 **0.898**, ROC-AUC **0.956** | always "high risk": F1 0.735, AUC 0.500 · one rule "hours ≥ 4.5": F1 0.855, AUC 0.920 |
| Same with leaky features (mental health, conflicts…) | F1 0.994 — fake, not used | — |
| Random Forest + World Bank features: random split vs split by country | CV F1 0.955 vs **0.857** — memorises countries | without them: 0.887 vs 0.859 |
| Task 2: student segments by hours + sleep, k = 3 | silhouette **0.413**, stable (ARI 1.00); high-risk share 15 % → 62 % → 100 % | 0.364 (shuffled data), ≈ 0 (random labels) |
| Countries (24 with 10+ students): mobile phones vs average addiction | Spearman ρ = **−0.57**, p = 0.004 | — |

Details and limitations: `REPORT.md`.
