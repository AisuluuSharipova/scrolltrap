# AI usage log

Tools: **Claude** (planning, code, debugging, report drafts) and an AI assistant used for the first
dataset search. We reviewed every piece of code, ran it and checked the numbers ourselves.
Both team members can explain every cell of `analysis.ipynb` and every page of the dashboard.


## Cases where AI was wrong (14)

| # | Our question | What AI said / did | Why it was wrong | What we did |
|---|---|---|---|---|
| 1 | Where do we download the students dataset? | Gave the Kaggle link `adilshamim8/social-media-addiction-vs-relationships` with download steps | The page shows "We can't find that page": the author made the dataset private. AI did not check the link | Found public GitHub copies, compared two independent copies (identical), wrote the source in README |
| 2 | How do we start the dashboard? | Told us to type `streamlit run app/app.py` | On Windows: *"streamlit is not recognized as an internal or external command"* — the Scripts folder is not in PATH | Use `python -m streamlit run app/app.py`; README now uses `python -m …` everywhere |
| 3 | Write the cleaning script (first version, with the Time-Wasters dataset) | Assumed `UserID` becomes `user_id` after renaming | It became `userid` → `KeyError` | Added an explicit rename |
| 4 | Write an SQL query comparing countries | Left a placeholder query with `WHERE 1 = 0` | It always returns an empty table | Rewrote it with CTEs and a join through `countries` |
| 5 | Draw a correlation chart (first version) | Selected `age` and `income` from the wrong table | They were in another table after we split it → `KeyError` | Added the missing JOIN |
| 6 | Find the most addictive platform in each country (window function) | `RANK() OVER (PARTITION BY country …)` on all platform–country pairs | "Top" platforms were based on 1 student (Mexico–Instagram, score 9) | Added `HAVING COUNT(*) >= 3` |
| 7 | Load the students from the database for modelling | The SQL query had no `ORDER BY` | Row order depends on the query plan, so the train/test split (and all scores) could change between computers | Added `ORDER BY s.student_id`; results are now the same everywhere |
| 8 | Do World Bank features help the model? | First conclusion: "country features make the model worse for new countries" | Too strong. True for Random Forest (0.859 → 0.857), but Logistic Regression gets a small real gain (0.878 → 0.888) | Rewrote the conclusion to match the table exactly |
| 9 | Draw the random-split vs by-country chart | Bar chart y-axis started at 0.75 | Bars that do not start at 0 make small differences look huge | Axis now starts at 0, values written on the bars |
| 10 | Explain why SQLite is enough | Notebook text said "about 7,500 rows" | Real total is about 9,700 rows (8,107 World Bank values alone) | Corrected in notebook and report |
| 11 | Build the Streamlit app | Used `use_container_width=True` | Deprecated in current Streamlit | Replaced with `width="stretch"`, required `streamlit>=1.50` |
| 12 | Test the app automatically | Moved the 4th slider expecting "usage hours" | It was the "sleep" slider, so the test result looked wrong | Checked slider labels and re-tested: 2 h → 0%, 5 h → 77%, 8 h → 100% |
| 13 | Set range checks for the World Bank data | First limit for mobile subscriptions: 400 per 100 people | It removed Macao (416), a real value | Looked at the removed values; limit 450 now removes only Fiji 2024 = 574 (361 a year before) |
| 14 | Choose the columns for clustering | Used mental health and conflicts together with hours and sleep | In Task 1 we call them *results* of addiction (r = −0.95 / +0.93). Groups built on them are built on almost the score, so "the score differs between groups" proves nothing | Found when we merged our two versions; clustering now uses hours and sleep only |

## Suggestions we changed or rejected

| AI suggestion | Our decision | Why |
|---|---|---|
| Use "Time-Wasters on Social Media" as the second dataset | **Replaced** by World Bank JSON (our teammate's idea) | We showed it is synthetic: `satisfaction = 10 − productivity_loss` in 1000/1000 rows. World Bank data is real, a different format (JSON) and links to students by country |
| Add the World Bank API as a third source (first plan) | First rejected to keep things simple, later used as the second source | See above |
| Keep the analysis in 5 Python scripts | Changed to one notebook + a separate dashboard | Easier to read and to explain at the defence |
| Treat sleep as an "honest" feature | Changed: separate experiment "honest + sleep" | Poor sleep can be a result of addiction, not only a cause |
| Choose k by the highest silhouette (k = 2) | Changed to k = 3 | Gives a useful middle segment ("Warning zone") for early warning |
| Only the majority-class baseline | Added a one-rule baseline "hours ≥ t" (t chosen on train) | A model must beat a simple rule, not only a constant answer |
| Keep the analysis in Jupyter only | Added Google Colab support (project upload, World Bank download, results zip) | Our team is used to working in Colab |
| Use country World Bank features in the final model | Rejected | Small gain only for Logistic Regression; Random Forest just memorised countries |
| Use PostgreSQL | Rejected | ~9,700 rows; SQLite needs no server and supports everything we need |

## Things AI got right that we verified ourselves

- Mental health and conflicts are consequences of addiction → leakage (r = −0.95 and +0.93;
  F1 0.898 → 0.994 with them).
- Country features act like a country name tag → we confirmed it with StratifiedGroupKFold.
