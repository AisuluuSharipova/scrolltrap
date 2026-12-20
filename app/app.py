"""
ScrollTrap - Streamlit dashboard.

Run from the project folder:   python -m streamlit run app/app.py
The dashboard only READS results. Run analysis.ipynb first (Run All) - it creates
db/scrolltrap.db, models/ and reports/metrics.json.
"""
import json
import re
import sqlite3
from pathlib import Path

import joblib
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "db" / "scrolltrap.db"

# ---------------------------------------------------------------- design tokens
INK = "#13203B"        # text and sidebar
PAPER = "#F4F6F9"      # page background
CARD = "#FFFFFF"       # panels
LINE = "#E2E6ED"       # borders, grid
MUTED = "#5A6478"      # secondary text
BLUE = "#257DE0"       # neutral data
ORANGE = "#F47230"     # risk
AQUA = "#00B894"       # healthy
RISK_RAMP = ["#FDEBDF", "#F9B48C", ORANGE, "#B3470F"]   # one hue, light -> dark
FONT = "Onest, 'Segoe UI', system-ui, -apple-system, sans-serif"

SEG_COLORS = {"Balanced users": AQUA, "Warning zone": "#F9A66C", "Heavy scrollers": "#C2501A"}
WB_LABELS = {"internet_users_pct": "Internet users, % of people",
             "mobile_subs_per100": "Mobile subscriptions per 100 people",
             "gdp_per_capita_usd": "GDP per person, US$",
             "urban_pop_pct": "Urban population, %"}

st.set_page_config(page_title="ScrollTrap", page_icon="📱", layout="wide")

# one Plotly look for every chart (passed with theme=None so Streamlit does not override it)
pio.templates["scrolltrap"] = go.layout.Template(layout=dict(
    font=dict(family=FONT, color=INK, size=13),
    title=dict(font=dict(size=15, color=INK), x=0, xanchor="left", y=0.97),
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    colorway=[BLUE, ORANGE, AQUA, "#8E6BD8", MUTED],
    xaxis=dict(gridcolor=LINE, linecolor=LINE, zerolinecolor=LINE, tickfont=dict(color=MUTED),
               title=dict(font=dict(color=MUTED, size=12))),
    yaxis=dict(gridcolor=LINE, linecolor=LINE, zerolinecolor=LINE, tickfont=dict(color=MUTED),
               title=dict(font=dict(color=MUTED, size=12))),
    hoverlabel=dict(bgcolor=INK, bordercolor=INK, font=dict(color="white", family=FONT, size=12)),
    legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color=MUTED, size=12), title=dict(font=dict(color=MUTED))),
    margin=dict(l=8, r=8, t=48, b=8),
    coloraxis=dict(colorbar=dict(outlinewidth=0, tickfont=dict(color=MUTED))),
))
pio.templates.default = "plotly_white+scrolltrap"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Onest:wght@400;500;600;700;800&display=swap');

/* text only: icon spans keep their own icon font */
.stApp, .stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp input, .stApp textarea, .stApp button, .stApp div[data-baseweb="select"] {{ font-family: {FONT}; }}
.stApp {{ background: {PAPER}; color: {INK}; }}
.block-container {{ padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1240px; }}
h1, h2, h3 {{ color: {INK}; letter-spacing: -0.02em; }}
h1 {{ font-weight: 800; }}
h2, h3 {{ font-weight: 700; }}

/* sidebar: dark, like a phone screen at night */
[data-testid="stSidebar"] {{ background: {INK}; }}
[data-testid="stSidebar"] * {{ color: #DCE3EF; }}
[data-testid="stSidebar"] [role="radiogroup"] label {{
    padding: 0.45rem 0.7rem; border-radius: 10px; margin-bottom: 2px; width: 100%;
}}
[data-testid="stSidebar"] [role="radiogroup"] label:hover {{ background: rgba(255,255,255,0.06); }}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {{ background: rgba(37,125,224,0.28); }}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p {{ color: #FFFFFF; font-weight: 600; }}
/* hide the radio circles (new and older Streamlit markup) */
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child:not([data-testid="stMarkdownContainer"]),
[data-testid="stSidebar"] label[data-baseweb="radio"] > div:first-child {{ display: none; }}
[data-testid="stSidebar"] [role="radiogroup"] label p {{ font-size: 0.98rem; }}
[data-testid="stSidebar"] p.side-brand {{ font-size: 1.6rem !important; line-height: 1.1; font-weight: 800; letter-spacing: -0.03em; color: #FFFFFF !important; margin: 0; }}
[data-testid="stSidebar"] p.side-tag {{ font-size: 0.92rem !important; color: #9FB0CC !important; margin: 0.2rem 0 1.4rem; line-height: 1.4; }}
[data-testid="stSidebar"] p.side-note {{ font-size: 0.82rem !important; color: #8797B3 !important; line-height: 1.5; margin-top: 1.5rem;
              border-top: 1px solid rgba(255,255,255,0.12); padding-top: 1rem; }}

/* panels: white, thin border, no shadow */
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"]) {{ background: {CARD}; }}
div[data-testid="stForm"] {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 14px; }}
[data-testid="stDataFrame"] {{ border: 1px solid {LINE}; border-radius: 10px; }}

/* page header */
.stMarkdown p.page-lede {{ color: {MUTED}; font-size: 1.05rem; max-width: 70ch; margin: -0.4rem 0 1.4rem; line-height: 1.5; }}

/* hero: the scroll trap */
.trap {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 18px; padding: 1.6rem 1.8rem 1.4rem; margin-bottom: 1.4rem; }}
.trap h2 {{ font-size: clamp(1.5rem, 2.6vw, 2.15rem); line-height: 1.15; margin: 0 0 0.4rem; max-width: 24ch; }}
.stMarkdown .trap p.sub {{ color: {MUTED}; margin: 0 0 1.4rem; max-width: 68ch; }}
.steps {{ display: grid; grid-template-columns: repeat(6, 1fr); gap: 6px; align-items: end; }}
.step {{ border-radius: 10px; padding: 0.75rem 0.8rem 0.7rem; display: flex; flex-direction: column;
         justify-content: flex-end; min-height: 74px; }}
.step .pct {{ font-size: 1.55rem; font-weight: 800; letter-spacing: -0.03em; line-height: 1; font-variant-numeric: tabular-nums; }}
.step .lbl {{ font-size: 0.82rem; margin-top: 0.35rem; opacity: 0.85; }}
.axis {{ display: grid; grid-template-columns: repeat(6, 1fr); gap: 6px; margin-top: 0.5rem; }}
.axis span {{ font-size: 0.85rem; color: {MUTED}; font-variant-numeric: tabular-nums; }}
.axis span.gate {{ color: {INK}; font-weight: 700; border-left: 2px solid {INK}; padding-left: 0.45rem; margin-left: -0.55rem; }}

/* stat strip: one row, divided, not separate cards */
.stats {{ display: grid; grid-template-columns: repeat(var(--n), 1fr); background: {CARD};
          border: 1px solid {LINE}; border-radius: 14px; margin: 0.4rem 0 1.2rem; }}
.stat {{ padding: 0.95rem 1.2rem; border-left: 1px solid {LINE}; }}
.stat:first-child {{ border-left: none; }}
.stat .v {{ font-size: 1.7rem; font-weight: 800; letter-spacing: -0.03em; font-variant-numeric: tabular-nums; line-height: 1.1; }}
.stat .k {{ color: {MUTED}; font-size: 0.88rem; margin-top: 0.2rem; }}

/* risk meter */
.meter {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 14px; padding: 1.3rem 1.4rem; }}
.meter .big {{ font-size: 3.2rem; font-weight: 800; letter-spacing: -0.04em; line-height: 1; font-variant-numeric: tabular-nums; }}
.meter .track {{ position: relative; height: 12px; border-radius: 999px; margin: 1rem 0 0.4rem;
                 background: linear-gradient(90deg, {AQUA} 0%, #F9B48C 50%, {ORANGE} 75%, #B3470F 100%); }}
.meter .dot {{ position: absolute; top: -5px; width: 22px; height: 22px; border-radius: 50%; background: {CARD};
               border: 4px solid {INK}; transform: translateX(-50%); }}
.meter .ends {{ display: flex; justify-content: space-between; color: {MUTED}; font-size: 0.82rem; }}
.meter .verdict {{ margin-top: 0.9rem; font-size: 1rem; }}

.findings {{ padding-left: 1.1rem; margin: 0; }}
.findings li {{ margin-bottom: 0.55rem; line-height: 1.5; max-width: 78ch; }}

@media (max-width: 760px) {{
  .steps, .axis {{ grid-template-columns: repeat(3, 1fr); }}
  .stats {{ grid-template-columns: repeat(2, 1fr); }}
  .stat:nth-child(3) {{ border-left: none; }}
}}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------- helpers
def html(s):
    st.markdown(s, unsafe_allow_html=True)


def page_header(title, lede):
    st.title(title)
    html(f'<p class="page-lede">{lede}</p>')


def stat_strip(items):
    cells = "".join(f'<div class="stat"><div class="v">{v}</div><div class="k">{k}</div></div>' for v, k in items)
    html(f'<div class="stats" style="--n:{len(items)}">{cells}</div>')


def show(fig, where=st, height=None):
    if height:
        fig.update_layout(height=height)
    where.plotly_chart(fig, width="stretch", theme=None)


def panel():
    return st.container(border=True)


if not DB_PATH.exists() or not (ROOT / "models" / "risk_model.joblib").exists():
    st.error("No database or models yet. Open analysis.ipynb, run all cells, then restart the dashboard.")
    st.stop()


@st.cache_data
def sql(query):
    # read-only connection: the dashboard can never change the database
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    try:
        return pd.read_sql_query(query, con)
    finally:
        con.close()


def load_queries():
    """Read db/queries.sql: every query starts with '-- name:' and '-- desc:'."""
    text = (ROOT / "db" / "queries.sql").read_text(encoding="utf-8")
    out = {}
    for block in re.split(r"^-- name:\s*", text, flags=re.M)[1:]:
        name, _, rest = block.partition("\n")
        m = re.match(r"-- desc:\s*(.*)\n", rest)
        desc = m.group(1).strip() if m else ""
        out[name.strip()] = (desc, rest[m.end():].strip().rstrip(";") if m else rest.strip())
    return out


def retrain_models():
    """The models were saved by another scikit-learn version (for example in Google Colab) and cannot be
    loaded safely here. Train the SAME models again from the database: the same columns, settings,
    train/test split and seed as in analysis.ipynb (sections 8-9). Takes a few seconds."""
    from sklearn.cluster import KMeans
    from sklearn.compose import ColumnTransformer
    from sklearn.impute import SimpleImputer
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import OneHotEncoder, StandardScaler

    seed = 42
    num, cat = ["age", "avg_daily_usage_hours"], ["gender", "academic_level", "platform_name", "relationship_status"]
    df = sql("""SELECT s.*, p.platform_name FROM students s
                JOIN platforms p ON p.platform_id = s.platform_id ORDER BY s.student_id""")
    train, _ = train_test_split(df, test_size=0.2, stratify=df["high_risk"], random_state=seed)
    prep = ColumnTransformer([
        ("numbers", Pipeline([("fill_empty", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), num),
        ("text", OneHotEncoder(handle_unknown="ignore"), cat)])
    pipe = Pipeline([("prepare", prep), ("model", LogisticRegression(max_iter=1000))])
    pipe.fit(train[num + cat], train["high_risk"])

    cols = ["avg_daily_usage_hours", "sleep_hours_per_night"]
    scaler = StandardScaler().fit(df[cols])
    km = KMeans(n_clusters=3, n_init=10, random_state=seed).fit(scaler.transform(df[cols]))
    order = df.groupby(km.labels_)["addicted_score"].mean().sort_values().index      # lowest score first
    names = dict(zip(order, ["Balanced users", "Warning zone", "Heavy scrollers"]))
    return ({"pipeline": pipe, "features": {"num": num, "cat": cat}, "model_name": "Logistic Regression"},
            {"scaler": scaler, "kmeans": km, "features": cols, "names": names})


@st.cache_resource
def models():
    """Load the models saved by the notebook; retrain them if they come from another scikit-learn version."""
    import sklearn
    try:
        risk = joblib.load(ROOT / "models" / "risk_model.joblib")
        seg = joblib.load(ROOT / "models" / "segments.joblib")
        if risk.get("sklearn_version") == sklearn.__version__:
            return risk, seg
    except Exception:
        pass
    return retrain_models()


QUERIES = load_queries()
METRICS = json.loads((ROOT / "reports" / "metrics.json").read_text())
risk_bundle, seg_bundle = models()

students = sql("""
    SELECT s.*, p.platform_name, cp.country_name, cp.iso3, cp.income_level,
           cp.internet_users_pct, cp.mobile_subs_per100, cp.gdp_per_capita_usd, cp.urban_pop_pct,
           g.segment_name
    FROM students s
    JOIN platforms p        ON p.platform_id = s.platform_id
    JOIN country_profile cp ON cp.country_id = s.country_id
    LEFT JOIN student_segments g ON g.student_id = s.student_id
    ORDER BY s.student_id""")

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    html('<p class="side-brand">ScrollTrap</p>'
         '<p class="side-tag">What makes students addicted to social media?</p>')
    page = st.radio("Page", ["Overview", "Am I at risk?", "Student segments", "Countries",
                             "SQL explorer", "Models & leakage"], label_visibility="collapsed")
    html('<p class="side-note">704 students from a survey (CSV) and World Bank data for 217 countries, '
         '2015–2024 (JSON), in one SQLite database. A study project, not a medical test.</p>')

# ---------------------------------------------------------------- Overview
if page == "Overview":
    # the hero: share of high-risk students for every hour of daily use
    bands = pd.cut(students.avg_daily_usage_hours, [0, 3, 4, 5, 6, 7, 24], right=False,
                   labels=["under 3 h", "3–4 h", "4–5 h", "5–6 h", "6–7 h", "7 h +"])
    steps = students.groupby(bands, observed=False).agg(n=("student_id", "size"), risk=("high_risk", "mean"))

    def step_style(r):
        if r < 0.2:
            return RISK_RAMP[0], INK
        if r < 0.6:
            return RISK_RAMP[1], INK
        if r < 0.97:
            return RISK_RAMP[2], "#FFFFFF"
        return RISK_RAMP[3], "#FFFFFF"

    blocks, axis = [], []
    for i, (label, row) in enumerate(steps.iterrows()):
        bg, fg = step_style(row.risk)
        height = 74 + int(row.risk * 86)            # taller step = more students at risk
        blocks.append(f'<div class="step" style="background:{bg};color:{fg};height:{height}px">'
                      f'<span class="pct">{row.risk:.0%}</span><span class="lbl">{int(row.n)} students</span></div>')
        axis.append(f'<span class="{"gate" if label == "5–6 h" else ""}">{label}</span>')
    html(f"""
<div class="trap">
  <h2>After five hours a day, almost every student is in the high-risk group.</h2>
  <p class="sub">Share of students with an addiction score of 7 or more, by daily time on social media.
  Between 4–5 and 5–6 hours it jumps from {steps.risk.iloc[2]:.0%} to {steps.risk.iloc[3]:.0%}.</p>
  <div class="steps">{''.join(blocks)}</div>
  <div class="axis">{''.join(axis)}</div>
</div>""")

    c1, c2 = st.columns(2)
    platforms = c1.multiselect("Platform", sorted(students.platform_name.unique()), placeholder="All platforms")
    levels = c2.multiselect("Academic level", sorted(students.academic_level.unique()), placeholder="All levels")
    f = students
    if platforms:
        f = f[f.platform_name.isin(platforms)]
    if levels:
        f = f[f.academic_level.isin(levels)]
    if f.empty:
        st.info("No students match these filters. Remove a platform or a level to see data.")
        st.stop()

    stat_strip([(f"{len(f)}", "students"), (f"{f.high_risk.mean():.0%}", "high risk (score 7+)"),
                (f"{f.avg_daily_usage_hours.mean():.1f} h", "average daily use"),
                (f"{f.sleep_hours_per_night.mean():.1f} h", "average sleep")])

    left, right = st.columns(2)
    with left, panel():
        jitter = pd.Series([(i * 7919) % 41 / 100 - 0.2 for i in range(len(f))], index=f.index)  # small fixed spread
        f = f.assign(score_jitter=f.addicted_score + jitter)
        fig = px.scatter(f, x="avg_daily_usage_hours", y="score_jitter", opacity=0.45,
                         color_discrete_sequence=[BLUE],
                         hover_data={"platform_name": True, "country_name": True, "sleep_hours_per_night": True,
                                     "addicted_score": True, "score_jitter": False},
                         labels={"avg_daily_usage_hours": "daily use, hours", "score_jitter": "addiction score",
                                 "platform_name": "platform", "country_name": "country",
                                 "sleep_hours_per_night": "sleep, h", "addicted_score": "score"},
                         title="More hours, higher score")
        fig.update_traces(marker=dict(size=8, line=dict(width=1, color=CARD)))
        show(fig, height=380)
    with right, panel():
        by_p = (f.groupby("platform_name").agg(students=("student_id", "size"), avg=("addicted_score", "mean"))
                .reset_index().sort_values("avg"))
        fig = px.bar(by_p, x="avg", y="platform_name", orientation="h", hover_data=["students"],
                     color="avg", color_continuous_scale=RISK_RAMP, range_color=(3, 8.5),
                     labels={"avg": "average addiction score", "platform_name": ""},
                     title="Average score by most-used platform")
        fig.update_traces(marker_cornerradius=4)
        fig.update_layout(coloraxis_showscale=False)
        show(fig, height=380)

    t1 = pd.DataFrame(METRICS["task1"]["table"])
    best = t1[(t1.features == "honest") & (t1.model == METRICS["task1"]["final_model"])].iloc[0]
    base = t1[(t1.features == "honest") & t1.model.str.startswith("Baseline")].iloc[0]
    mob = METRICS["countries"]["spearman"]["mobile_subs_per100"]
    with panel():
        st.subheader("What we found")
        html(f"""<ul class="findings">
<li><b>Daily time is the strongest honest predictor.</b> The final model reaches F1 {best.test_f1:.2f}
    on new students (ROC-AUC {best.test_auc:.2f}); always guessing "high risk" gives {base.test_f1:.2f}.</li>
<li><b>Students form three clear groups:</b> balanced users, a warning zone and heavy scrollers, who sleep
    about two hours less.</li>
<li><b>Students from countries with more mobile phones and more money score lower on average</b>
    (24 countries; Spearman ρ = {mob['rho']:.2f}, p = {mob['p']:.3f}). This is about countries, not people.</li>
<li><b>The best-looking scores were fake.</b> Answers that are results of addiction, and country data with
    a random split, made the models look better than they are. See <i>Models &amp; leakage</i>.</li>
</ul>""")

# ---------------------------------------------------------------- Predictor
elif page == "Am I at risk?":
    page_header("Am I at risk?", "The model uses only things you know before any test: age, study level, "
                "platform, relationship status and daily time. It is a study demo, not a medical test.")
    feats = risk_bundle["features"]
    left, right = st.columns([1.15, 1])
    with left:
        with st.form("risk"):
            c1, c2 = st.columns(2)
            age = c1.slider("Age", 16, 30, 20)
            usage = c2.slider("Daily time on social media, hours", 0.0, 12.0, 4.0, 0.5)
            c3, c4 = st.columns(2)
            gender = c3.selectbox("Gender", sorted(students.gender.unique()))
            level = c4.selectbox("Academic level", sorted(students.academic_level.unique()))
            c5, c6 = st.columns(2)
            platform = c5.selectbox("Most used platform", sorted(students.platform_name.unique()))
            rel = c6.selectbox("Relationship status", sorted(students.relationship_status.unique()))
            submitted = st.form_submit_button("Estimate my risk", type="primary", width="stretch")
    with right:
        if submitted:
            row = pd.DataFrame([{"age": age, "gender": gender, "academic_level": level,
                                 "platform_name": platform, "relationship_status": rel,
                                 "avg_daily_usage_hours": usage}])[feats["num"] + feats["cat"]]
            p = float(risk_bundle["pipeline"].predict_proba(row)[0, 1])
            verdict = ("High risk: most students like you have an addiction score of 7 or more."
                       if p >= 0.5 else "Low risk: most students like you score below 7.")
            html(f"""<div class="meter">
  <div class="big">{p:.0%}</div>
  <div style="color:{MUTED}">chance of high addiction risk ({risk_bundle['model_name']})</div>
  <div class="track"><div class="dot" style="left:{p * 100:.1f}%"></div></div>
  <div class="ends"><span>low</span><span>high</span></div>
  <div class="verdict"><b>{verdict}</b></div>
</div>""")
            if usage > students.avg_daily_usage_hours.max():
                st.info(f"Nobody in the data uses social media more than {students.avg_daily_usage_hours.max():.1f} "
                        "hours a day, so this estimate is a guess outside the data.")
        else:
            html(f'<div class="meter" style="color:{MUTED}">Fill in the form and press '
                 '<b>Estimate my risk</b> to see your result here.</div>')

    st.subheader("Which group am I closest to?")
    with panel():
        c1, c2 = st.columns(2)
        vals = {
            "avg_daily_usage_hours": c1.slider("Use, hours a day", 0.0, 12.0, 4.0, 0.5, key="u2"),
            "sleep_hours_per_night": c2.slider("Sleep, hours a night", 3.0, 10.0, 7.0, 0.5),
        }
        x = pd.DataFrame([vals])[seg_bundle["features"]]
        seg = seg_bundle["names"][int(seg_bundle["kmeans"].predict(seg_bundle["scaler"].transform(x))[0])]
        prof = sql(QUERIES["segment_profiles"][1]).set_index("segment_name")
        html(f'<p style="font-size:1.15rem;margin:0.3rem 0 0">Closest group: '
             f'<b style="color:{SEG_COLORS[seg]}">{seg}</b> ({int(prof.loc[seg, "students"])} students, '
             f'average score {prof.loc[seg, "avg_addicted_score"]:.1f}).</p>')

# ---------------------------------------------------------------- Segments
elif page == "Student segments":
    t2 = METRICS["task2"]
    k3 = next(r for r in t2["k_table"] if r["k"] == 3)
    page_header("Three kinds of students", "K-Means grouped students by behaviour only: daily time and sleep. "
                "The addiction score (and mental health and arguments, which are results of addiction) were not used, "
                "so we can use the score to check the groups.")
    prof = sql(QUERIES["segment_profiles"][1])
    stat_strip([(f"{t2['silhouette']:.2f}", "silhouette, k = 3"),
                (f"{k3['baseline_shuffled_data']:.2f}", "silhouette on shuffled data"),
                (f"{t2['stability_ari']:.2f}", "stability across 10 runs (ARI)")]
               + [(f"{r.avg_addicted_score:.1f}", f"{r.segment_name}: average score") for r in prof.itertuples()])
    c1, c2 = st.columns(2)
    with c1, panel():
        fig = px.scatter(students, x="avg_daily_usage_hours", y="sleep_hours_per_night", color="segment_name",
                         color_discrete_map=SEG_COLORS, opacity=0.7,
                         category_orders={"segment_name": list(SEG_COLORS)},
                         labels={"avg_daily_usage_hours": "daily use, hours", "sleep_hours_per_night": "sleep, hours",
                                 "segment_name": ""},
                         title="Daily use vs sleep")
        fig.update_traces(marker=dict(size=8, line=dict(width=1, color=CARD)))
        fig.update_layout(legend=dict(orientation="h", y=-0.18))
        show(fig, height=400)
    with c2, panel():
        fig = px.box(students, x="segment_name", y="addicted_score", color="segment_name",
                     color_discrete_map=SEG_COLORS, category_orders={"segment_name": list(SEG_COLORS)},
                     labels={"segment_name": "", "addicted_score": "addiction score"},
                     title="Addiction score in each group")
        fig.update_layout(showlegend=False)
        show(fig, height=400)
    with panel():
        mix = students.groupby(["platform_name", "segment_name"]).size().reset_index(name="students")
        fig = px.bar(mix, x="platform_name", y="students", color="segment_name", color_discrete_map=SEG_COLORS,
                     category_orders={"segment_name": list(SEG_COLORS)},
                     labels={"platform_name": "", "segment_name": ""}, title="Groups on each platform")
        fig.update_traces(marker_cornerradius=3)
        fig.update_layout(legend=dict(orientation="h", y=1.12, x=1, xanchor="right"), bargap=0.3)
        show(fig, height=380)
    st.dataframe(prof, hide_index=True, width="stretch")

# ---------------------------------------------------------------- Countries
elif page == "Countries":
    page_header("Countries", "Each student is linked to World Bank data about their country (latest year with data). "
                "A country average describes the country, not any one person.")
    min_n = st.slider("Show countries with at least this many students", 1, 30, 10)
    by_c = (students.dropna(subset=["iso3"]).groupby(["country_name", "iso3", "income_level"])
            .agg(students=("student_id", "size"), avg_score=("addicted_score", "mean"),
                 pct_high_risk=("high_risk", "mean"), **{c: (c, "first") for c in WB_LABELS})
            .reset_index())
    by_c = by_c[by_c.students >= min_n]
    stat_strip([(f"{len(by_c)}", "countries shown"), (f"{int(by_c.students.sum())}", "students in them"),
                (f"{int(students.iso3.isna().sum())}", "students without World Bank data")])

    with panel():
        fig = px.choropleth(by_c, locations="iso3", color="avg_score", hover_name="country_name",
                            hover_data={"students": True, "iso3": False, "avg_score": ":.2f"},
                            color_continuous_scale=RISK_RAMP, range_color=(3, 9),
                            labels={"avg_score": "average score"},
                            title="Average addiction score (the map needs an internet connection)")
        fig.update_geos(showframe=False, showcoastlines=False, landcolor="#E9EDF3", showland=True,
                        bgcolor="rgba(0,0,0,0)", projection_type="natural earth")
        show(fig, height=430)

    c1, c2 = st.columns([1.25, 1])
    with c1, panel():
        ind = st.selectbox("World Bank indicator", list(WB_LABELS), format_func=WB_LABELS.get)
        if len(by_c) >= 3:
            rho, p = spearmanr(by_c[ind], by_c["avg_score"])
            st.caption(f"Spearman ρ = {rho:.2f}, p = {p:.3f}, {len(by_c)} countries")
        fig = px.scatter(by_c, x=ind, y="avg_score", size="students", hover_name="country_name",
                         color_discrete_sequence=[BLUE], log_x=(ind == "gdp_per_capita_usd"),
                         labels={ind: WB_LABELS[ind], "avg_score": "average score"})
        fig.update_traces(marker=dict(line=dict(width=1, color=CARD), opacity=0.8))
        fig.update_layout(margin=dict(t=10))
        show(fig, height=360)
    with c2, panel():
        inc = sql(QUERIES["income_level_risk"][1])
        inc = inc[inc.students >= 10].sort_values("avg_addicted_score")
        fig = px.bar(inc, x="avg_addicted_score", y="income_level", orientation="h",
                     hover_data=["students", "countries"], color="avg_addicted_score",
                     color_continuous_scale=RISK_RAMP, range_color=(3, 8.5),
                     labels={"avg_addicted_score": "average score", "income_level": ""},
                     title="By World Bank income group")
        fig.update_traces(marker_cornerradius=4)
        fig.update_layout(coloraxis_showscale=False)
        fig.update_xaxes(range=[0, 10])
        fig.update_layout(bargap=0.45)
        show(fig, height=330)

    with panel():
        series = sql("""
            SELECT c.country_name, ci.year, ci.value
            FROM country_indicators ci JOIN countries c ON c.country_id = ci.country_id
            WHERE ci.indicator_code = 'IT.NET.USER.ZS'
              AND ci.country_id IN (SELECT country_id FROM students GROUP BY country_id HAVING COUNT(*) >= 10)
            ORDER BY c.country_name, ci.year""")
        pick = st.multiselect("Internet users over time: pick countries", sorted(series.country_name.unique()),
                              default=["India", "United States", "Japan"])
        if pick:
            fig = px.line(series[series.country_name.isin(pick)], x="year", y="value", color="country_name",
                          markers=True, labels={"value": "internet users, %", "country_name": ""},
                          color_discrete_sequence=[BLUE, ORANGE, AQUA, "#8E6BD8", MUTED, "#D4A017"])
            fig.update_yaxes(range=[0, 100])
            fig.update_layout(margin=dict(t=10), legend=dict(orientation="h", y=1.08))
            show(fig, height=340)
    st.dataframe(by_c.sort_values("avg_score", ascending=False).round(2), hide_index=True, width="stretch")

# ---------------------------------------------------------------- SQL
elif page == "SQL explorer":
    page_header("SQL explorer", "Run the project's prepared queries or write your own. "
                "The connection is read-only, so nothing in the database can change.")
    with st.expander("Database schema", expanded=False):
        st.image(str(ROOT / "db" / "schema.png"), width="stretch")
    name = st.selectbox("Prepared query", list(QUERIES), format_func=lambda n: f"{n}: {QUERIES[n][0]}")
    st.code(QUERIES[name][1], language="sql")
    st.dataframe(sql(QUERIES[name][1]), hide_index=True, width="stretch")
    st.subheader("Your own query")
    q = st.text_area("Only SELECT or WITH queries run here.",
                     "SELECT country_name, internet_users_pct, gdp_per_capita_usd\n"
                     "FROM country_profile\nWHERE iso3 IN ('KGZ', 'KAZ', 'UZB')\nORDER BY country_name;", height=140)
    if st.button("Run query", type="primary"):
        if not q.strip().lower().startswith(("select", "with")):
            st.error("This query does not start with SELECT or WITH, so it was not run.")
        else:
            try:
                st.dataframe(sql(q), hide_index=True, width="stretch")
            except Exception as e:  # show the SQL error instead of crashing
                st.error(f"SQLite could not run this query: {e}")

# ---------------------------------------------------------------- Models
elif page == "Models & leakage":
    m1 = METRICS["task1"]
    t1 = pd.DataFrame(m1["table"])
    best = t1[(t1.features == "honest") & (t1.model == m1["final_model"])].iloc[0]
    base = t1[(t1.features == "honest") & t1.model.str.startswith("Baseline")].iloc[0]
    leaky = t1[t1.features == "leaky (all columns)"].sort_values("cv_f1").iloc[-1]
    page_header("Models and leakage checks", "How we tested the models, and which good-looking scores turned out to be fake.")
    stat_strip([(f"{best.test_f1:.3f}", f"test F1, {m1['final_model']}"), (f"{base.test_f1:.3f}", "test F1, baseline"),
                (f"{best.test_auc:.3f}", "test ROC-AUC"), (f"{leaky.test_f1:.3f}", "test F1 with leaky columns (fake)")])
    with panel():
        st.subheader("Task 1: who is at high risk")
        st.image(str(ROOT / "reports" / "figures" / "mining_01_classification_comparison.png"))
        st.dataframe(t1, hide_index=True, width="stretch")
    with panel():
        st.subheader("How we checked for leakage")
        html(f"""<ul class="findings">
<li><b>Split first.</b> Scaling and encoding sit inside a pipeline, so they learn from training data only.</li>
<li><b>The test set chooses nothing.</b> The final model was picked by cross-validation on the training part.</li>
<li><b>No IDs, no answer.</b> <code>student_id</code> and <code>addicted_score</code> are never inputs; one duplicate student was removed.</li>
<li><b>Twins.</b> {m1['test_rows_with_twin']} test students have an identical twin in training. Without them F1 is
    {m1['test_f1_without_twins']:.3f}, so they do not explain the score.</li>
<li><b>Results of addiction.</b> Mental health, arguments and "affects my studies" happen because of addiction.
    With them F1 jumps to {leaky.test_f1:.3f}, which is too good to be true.</li>
<li><b>Country data.</b> All students of one country share the same World Bank numbers, so the numbers work like
    a country name tag. Splitting by country shows what is real:</li>
</ul>""")
        st.image(str(ROOT / "reports" / "figures" / "mining_03_country_leakage.png"))
        st.dataframe(pd.DataFrame(m1["country_experiment"]), hide_index=True, width="stretch")
    with panel():
        st.subheader("Final model: errors and what it relies on")
        st.image(str(ROOT / "reports" / "figures" / "mining_02_final_model.png"))
    with panel():
        st.subheader("Task 2: choosing the number of groups")
        st.image(str(ROOT / "reports" / "figures" / "mining_04_choose_k.png"))
        st.image(str(ROOT / "reports" / "figures" / "mining_05_segments.png"))
