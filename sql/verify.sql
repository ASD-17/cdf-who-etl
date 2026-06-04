-- ── Verification Query 1: Row counts ─────────────────────────
SELECT 'countries'         AS table_name, COUNT(*) AS row_count FROM countries
UNION ALL
SELECT 'indicators',        COUNT(*) FROM indicators
UNION ALL
SELECT 'health_expenditure', COUNT(*) FROM health_expenditure;

-- ── Verification Query 2: Top 10 countries by avg health spend ──
SELECT
    c.country_name,
    c.region,
    c.income_group,
    ROUND(AVG(he.value), 2)   AS avg_health_spend,
    COUNT(DISTINCT he.year)   AS years_covered
FROM health_expenditure he
JOIN countries  c ON he.country_id   = c.country_id
JOIN indicators i ON he.indicator_id = i.indicator_id
WHERE i.indicator_code = 'che_gdp'
  AND he.value IS NOT NULL
GROUP BY c.country_name, c.region, c.income_group
ORDER BY avg_health_spend DESC
LIMIT 10;

-- ── Verification Query 3: Global health spend trend by year ──
SELECT
    he.year,
    ROUND(AVG(he.value), 2)   AS global_avg_spend,
    COUNT(DISTINCT he.country_id) AS countries_reporting
FROM health_expenditure he
JOIN indicators i ON he.indicator_id = i.indicator_id
WHERE i.indicator_code = 'che_gdp'
  AND he.value IS NOT NULL
GROUP BY he.year
ORDER BY he.year;