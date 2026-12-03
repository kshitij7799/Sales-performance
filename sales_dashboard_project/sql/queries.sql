-- Analytical queries run by src/sql_analysis.py against the SQLite table `sales`.
-- Each query starts with a "-- name: <id>" line.

-- name: kpi_overview
SELECT COUNT(*)                                   AS transactions,
       ROUND(SUM(revenue), 2)                     AS total_revenue,
       ROUND(SUM(net_revenue), 2)                 AS net_revenue,
       ROUND(SUM(target), 2)                      AS total_target,
       ROUND(SUM(revenue) * 100.0 / SUM(target), 2) AS achievement_pct,
       ROUND(AVG(discount_pct), 2)                AS avg_discount_pct,
       ROUND(AVG(target_met) * 100, 2)            AS lines_meeting_target_pct
FROM sales;

-- name: revenue_by_region
SELECT region,
       ROUND(SUM(revenue), 2)                                        AS revenue,
       ROUND(SUM(revenue) * 100.0 / SUM(SUM(revenue)) OVER (), 2)    AS share_pct,
       ROUND(SUM(revenue) * 100.0 / SUM(target), 2)                  AS achievement_pct,
       RANK() OVER (ORDER BY SUM(revenue) DESC)                      AS revenue_rank
FROM sales
GROUP BY region
ORDER BY revenue_rank;

-- name: monthly_trend_mom
WITH monthly AS (
    SELECT year_month, SUM(revenue) AS revenue, SUM(target) AS target
    FROM sales
    GROUP BY year_month
)
SELECT year_month,
       ROUND(revenue, 2) AS revenue,
       ROUND(target, 2)  AS target,
       ROUND((revenue - LAG(revenue) OVER (ORDER BY year_month)) * 100.0
             / LAG(revenue) OVER (ORDER BY year_month), 2) AS mom_growth_pct
FROM monthly
ORDER BY year_month;

-- name: cumulative_revenue_by_year
WITH monthly AS (
    SELECT year, month, SUM(revenue) AS revenue
    FROM sales
    GROUP BY year, month
)
SELECT year, month,
       ROUND(revenue, 2) AS revenue,
       ROUND(SUM(revenue) OVER (PARTITION BY year ORDER BY month), 2) AS ytd_revenue
FROM monthly
ORDER BY year, month;

-- name: top_10_products
SELECT product_id,
       ROUND(SUM(revenue), 2)    AS revenue,
       SUM(units_sold)           AS units,
       ROUND(SUM(revenue) * 100.0 / SUM(target), 2) AS achievement_pct
FROM sales
GROUP BY product_id
ORDER BY revenue DESC
LIMIT 10;

-- name: rep_leaderboard
SELECT rep_alias,
       ROUND(SUM(revenue), 2) AS revenue,
       ROUND(SUM(revenue) * 100.0 / SUM(target), 2) AS achievement_pct,
       RANK() OVER (ORDER BY SUM(revenue) * 1.0 / SUM(target) DESC) AS achievement_rank
FROM sales
GROUP BY rep_alias
ORDER BY achievement_rank;

-- name: category_by_region
SELECT region,
       ROUND(SUM(CASE WHEN category = 'Electronics' THEN revenue ELSE 0 END), 0) AS electronics,
       ROUND(SUM(CASE WHEN category = 'Apparel'     THEN revenue ELSE 0 END), 0) AS apparel,
       ROUND(SUM(CASE WHEN category = 'Furniture'   THEN revenue ELSE 0 END), 0) AS furniture,
       ROUND(SUM(CASE WHEN category = 'FMCG'        THEN revenue ELSE 0 END), 0) AS fmcg
FROM sales
GROUP BY region
ORDER BY region;

-- name: quarterly_seasonality
SELECT quarter,
       ROUND(AVG(units_sold), 2)  AS avg_units_per_line,
       ROUND(AVG(revenue), 0)     AS avg_revenue_per_line,
       COUNT(*)                   AS lines
FROM sales
WHERE anomaly_flag = 0
GROUP BY quarter
ORDER BY quarter;

-- name: anomaly_summary
SELECT anomaly_type,
       COUNT(*)                   AS lines,
       ROUND(SUM(revenue), 2)     AS revenue_at_stake
FROM sales
WHERE anomaly_flag = 1
GROUP BY anomaly_type
ORDER BY lines DESC;
