-- ScrollTrap analytical queries.
-- Each query starts with "-- name:" so the notebook and the app can load it by name.

-- name: platform_risk
-- desc: Which platform has the most addicted students? (only platforms with 10+ students)
SELECT p.platform_name,
       COUNT(*)                               AS students,
       ROUND(AVG(s.addicted_score), 2)        AS avg_addicted_score,
       ROUND(100.0 * AVG(s.high_risk), 1)     AS pct_high_risk,
       ROUND(AVG(s.avg_daily_usage_hours), 2) AS avg_usage_hours
FROM students s
JOIN platforms p ON p.platform_id = s.platform_id
GROUP BY p.platform_name
HAVING COUNT(*) >= 10
ORDER BY avg_addicted_score DESC;

-- name: usage_bands
-- desc: How sleep and mental health change as daily usage grows (CASE bands)
SELECT CASE
         WHEN avg_daily_usage_hours < 3 THEN '1) under 3h'
         WHEN avg_daily_usage_hours < 5 THEN '2) 3-5h'
         WHEN avg_daily_usage_hours < 7 THEN '3) 5-7h'
         ELSE '4) 7h+'
       END                                  AS usage_band,
       COUNT(*)                             AS students,
       ROUND(AVG(sleep_hours_per_night), 2) AS avg_sleep,
       ROUND(AVG(mental_health_score), 2)   AS avg_mental_health,
       ROUND(AVG(addicted_score), 2)        AS avg_addicted_score
FROM students
GROUP BY usage_band
ORDER BY usage_band;

-- name: level_gender
-- desc: Addiction by academic level and gender
SELECT academic_level, gender,
       COUNT(*)                           AS students,
       ROUND(AVG(addicted_score), 2)      AS avg_addicted_score,
       ROUND(100.0 * AVG(high_risk), 1)   AS pct_high_risk
FROM students
GROUP BY academic_level, gender
ORDER BY academic_level, gender;

-- name: top_platform_per_country
-- desc: Window function - the most addictive platform inside each big country (20+ students, platform used by 3+)
WITH by_pair AS (
    SELECT c.country_name, p.platform_name,
           COUNT(*) AS students,
           ROUND(AVG(s.addicted_score), 2) AS avg_addicted_score
    FROM students s
    JOIN countries c ON c.country_id = s.country_id
    JOIN platforms p ON p.platform_id = s.platform_id
    WHERE s.country_id IN (SELECT country_id FROM students
                           GROUP BY country_id HAVING COUNT(*) >= 20)
    GROUP BY c.country_name, p.platform_name
    HAVING COUNT(*) >= 3          -- ignore pairs with 1-2 students
),
ranked AS (
    SELECT *, RANK() OVER (PARTITION BY country_name
                           ORDER BY avg_addicted_score DESC, students DESC) AS rnk
    FROM by_pair
)
SELECT country_name, platform_name, students, avg_addicted_score
FROM ranked
WHERE rnk = 1
ORDER BY avg_addicted_score DESC;

-- name: country_context
-- desc: Both sources together - student addiction next to World Bank data (countries with 10+ students)
SELECT cp.country_name, cp.income_level,
       COUNT(*)                                AS students,
       ROUND(AVG(s.addicted_score), 2)         AS avg_addicted_score,
       ROUND(cp.internet_users_pct, 1)         AS internet_users_pct,
       ROUND(cp.mobile_subs_per100, 1)         AS mobile_subs_per100,
       ROUND(cp.gdp_per_capita_usd, 0)         AS gdp_per_capita_usd,
       ROUND(cp.urban_pop_pct, 1)              AS urban_pop_pct
FROM students s
JOIN country_profile cp ON cp.country_id = s.country_id
GROUP BY cp.country_id
HAVING COUNT(*) >= 10
ORDER BY avg_addicted_score DESC;

-- name: income_level_risk
-- desc: Student addiction by the World Bank income group of their country
SELECT COALESCE(c.income_level, '(not in World Bank)') AS income_level,
       COUNT(DISTINCT c.country_id)       AS countries,
       COUNT(*)                           AS students,
       ROUND(AVG(s.addicted_score), 2)    AS avg_addicted_score,
       ROUND(100.0 * AVG(s.high_risk), 1) AS pct_high_risk
FROM students s
JOIN countries c ON c.country_id = s.country_id
GROUP BY c.income_level
ORDER BY avg_addicted_score DESC;

-- name: internet_growth
-- desc: Time series - internet users 2015 vs latest year, and growth (LAG window function), for countries with 20+ students
WITH series AS (
    SELECT c.country_name, ci.year, ci.value,
           LAG(ci.value)         OVER w AS prev_value,
           FIRST_VALUE(ci.value) OVER w AS first_value,
           LAST_VALUE(ci.value)  OVER (PARTITION BY ci.country_id ORDER BY ci.year
                                       ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS last_value
    FROM country_indicators ci
    JOIN countries c ON c.country_id = ci.country_id
    WHERE ci.indicator_code = 'IT.NET.USER.ZS'
      AND ci.country_id IN (SELECT country_id FROM students
                            GROUP BY country_id HAVING COUNT(*) >= 20)
    WINDOW w AS (PARTITION BY ci.country_id ORDER BY ci.year)
)
SELECT country_name,
       MIN(year)                                   AS first_year,
       MAX(year)                                   AS last_year,
       ROUND(MAX(first_value), 1)                  AS first_value_pct,
       ROUND(MAX(last_value), 1)                   AS last_value_pct,
       ROUND(MAX(last_value) - MAX(first_value), 1) AS growth_points,
       ROUND(MAX(value - prev_value), 1)           AS biggest_one_year_jump
FROM series
GROUP BY country_name
ORDER BY growth_points DESC;

-- name: data_coverage
-- desc: Missing-data check - how many real countries have a value, per indicator and year
SELECT i.short_name, ci.year, COUNT(*) AS countries_with_value
FROM country_indicators ci
JOIN indicators i ON i.indicator_code = ci.indicator_code
GROUP BY i.short_name, ci.year
ORDER BY i.short_name, ci.year;

-- name: unmatched_countries
-- desc: Students whose country is not in the World Bank list (no iso3)
SELECT c.country_name, COUNT(*) AS students
FROM students s
JOIN countries c ON c.country_id = s.country_id
WHERE c.iso3 IS NULL
GROUP BY c.country_name;

-- name: segment_profiles
-- desc: Student segments from the clustering step
SELECT g.segment_name,
       COUNT(*) AS students,
       ROUND(AVG(s.avg_daily_usage_hours), 2) AS avg_usage,
       ROUND(AVG(s.sleep_hours_per_night), 2) AS avg_sleep,
       ROUND(AVG(s.mental_health_score), 2)   AS avg_mental_health,
       ROUND(AVG(s.addicted_score), 2)        AS avg_addicted_score
FROM student_segments g
JOIN students s ON s.student_id = g.student_id
GROUP BY g.segment_name
ORDER BY avg_addicted_score;
