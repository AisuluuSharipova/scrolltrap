-- ScrollTrap database schema (SQLite)
-- Source 1: students survey (CSV)  -> students
-- Source 2: World Bank API (JSON)  -> countries, indicators, country_indicators
-- The two sources meet in the table "countries".

PRAGMA foreign_keys = ON;

DROP VIEW  IF EXISTS country_profile;
DROP VIEW  IF EXISTS country_latest;
DROP TABLE IF EXISTS student_segments;
DROP TABLE IF EXISTS students;
DROP TABLE IF EXISTS country_indicators;
DROP TABLE IF EXISTS indicators;
DROP TABLE IF EXISTS platforms;
DROP TABLE IF EXISTS countries;

-- ---------- shared dimension: one row per country ----------
CREATE TABLE countries (
    country_id   INTEGER PRIMARY KEY,
    country_name TEXT NOT NULL UNIQUE,   -- World Bank name, e.g. 'Korea, Rep.'
    iso3         TEXT UNIQUE,            -- NULL for 2 student countries that the World Bank does not list
    region       TEXT,
    income_level TEXT
);

-- ---------- Source 2: World Bank ----------
CREATE TABLE indicators (
    indicator_code TEXT PRIMARY KEY,     -- e.g. 'IT.NET.USER.ZS'
    indicator_name TEXT NOT NULL,        -- full World Bank name
    short_name     TEXT NOT NULL UNIQUE  -- e.g. 'internet_users_pct'
);

-- one value per country, indicator and year (2015-2024) = a time series
CREATE TABLE country_indicators (
    country_id     INTEGER NOT NULL REFERENCES countries(country_id),
    indicator_code TEXT    NOT NULL REFERENCES indicators(indicator_code),
    year           INTEGER NOT NULL CHECK (year BETWEEN 1960 AND 2030),
    value          REAL    NOT NULL,
    PRIMARY KEY (country_id, indicator_code, year)
);

-- ---------- Source 1: students ----------
CREATE TABLE platforms (
    platform_id   INTEGER PRIMARY KEY,
    platform_name TEXT NOT NULL UNIQUE
);

CREATE TABLE students (
    student_id                   INTEGER PRIMARY KEY,
    age                          INTEGER NOT NULL,
    gender                       TEXT    NOT NULL,
    academic_level               TEXT    NOT NULL,
    country_id                   INTEGER NOT NULL REFERENCES countries(country_id),
    platform_id                  INTEGER NOT NULL REFERENCES platforms(platform_id),
    avg_daily_usage_hours        REAL    NOT NULL CHECK (avg_daily_usage_hours BETWEEN 0 AND 24),
    sleep_hours_per_night        REAL    NOT NULL CHECK (sleep_hours_per_night BETWEEN 0 AND 24),
    mental_health_score          INTEGER NOT NULL CHECK (mental_health_score BETWEEN 1 AND 10),
    relationship_status          TEXT    NOT NULL,
    conflicts_over_social_media  INTEGER NOT NULL,
    affects_academic_performance INTEGER NOT NULL CHECK (affects_academic_performance IN (0, 1)),
    addicted_score               INTEGER NOT NULL CHECK (addicted_score BETWEEN 1 AND 10),
    high_risk                    INTEGER NOT NULL CHECK (high_risk IN (0, 1))
);

-- ---------- results written back by the clustering step ----------
CREATE TABLE student_segments (
    student_id   INTEGER PRIMARY KEY REFERENCES students(student_id),
    segment_id   INTEGER NOT NULL,
    segment_name TEXT    NOT NULL
);

CREATE INDEX idx_students_country  ON students(country_id);
CREATE INDEX idx_students_platform ON students(platform_id);

-- ---------- views ----------
-- Latest available year for every country and indicator (window function).
CREATE VIEW country_latest AS
SELECT country_id, indicator_code, year, value
FROM (
    SELECT ci.*,
           ROW_NUMBER() OVER (PARTITION BY country_id, indicator_code
                              ORDER BY year DESC) AS rn
    FROM country_indicators ci
)
WHERE rn = 1;

-- One row per country with the 4 latest indicator values side by side.
CREATE VIEW country_profile AS
SELECT c.country_id, c.country_name, c.iso3, c.region, c.income_level,
       MAX(CASE WHEN i.short_name = 'internet_users_pct' THEN l.value END) AS internet_users_pct,
       MAX(CASE WHEN i.short_name = 'mobile_subs_per100' THEN l.value END) AS mobile_subs_per100,
       MAX(CASE WHEN i.short_name = 'gdp_per_capita_usd' THEN l.value END) AS gdp_per_capita_usd,
       MAX(CASE WHEN i.short_name = 'urban_pop_pct'      THEN l.value END) AS urban_pop_pct
FROM countries c
LEFT JOIN country_latest l ON l.country_id = c.country_id
LEFT JOIN indicators i     ON i.indicator_code = l.indicator_code
GROUP BY c.country_id;
