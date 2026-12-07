-- Bronze: raw CSV files, read as they are.
CREATE OR REPLACE TABLE bronze_results AS
SELECT row_number() OVER () AS row_id, *
FROM read_csv('{RAW}/results.csv', header = true, nullstr = 'NA');

CREATE OR REPLACE TABLE bronze_shootouts AS
SELECT * FROM read_csv('{RAW}/shootouts.csv', header = true);

-- Silver: typed, trimmed, flagged (no row is silently dropped, except null scores).
CREATE OR REPLACE TABLE silver_matches AS
WITH base AS (
    SELECT row_id, date,
           trim(home_team) AS home_team, trim(away_team) AS away_team,
           home_score::INT AS home_score, away_score::INT AS away_score,
           trim(tournament) AS tournament, trim(city) AS city, trim(country) AS country,
           neutral
    FROM bronze_results
    WHERE date IS NOT NULL AND home_score IS NOT NULL AND away_score IS NOT NULL
), keyed AS (
    SELECT *, count(*) OVER (PARTITION BY date, home_team, away_team) > 1 AS is_conflicting_key
    FROM base
)
SELECT k.row_id, k.date, year(k.date) AS year, (year(k.date) // 10) * 10 AS decade,
       k.home_team, k.away_team, k.home_score, k.away_score,
       CASE WHEN k.home_score > k.away_score THEN 'H'
            WHEN k.home_score < k.away_score THEN 'A' ELSE 'D' END AS result,
       k.tournament,
       CASE WHEN k.tournament = 'Friendly' THEN 'Friendly'
            WHEN k.tournament LIKE '%qualification%' THEN 'Qualification'
            WHEN k.tournament = 'FIFA World Cup' THEN 'World Cup'
            ELSE 'Other tournament' END AS competition_group,
       k.city, k.country, k.neutral,
       k.is_conflicting_key,
       abs(k.home_score - k.away_score) >= 20 AS is_outlier_score,
       s.winner IS NOT NULL AS had_shootout,
       s.winner AS shootout_winner,
       (s.winner IS NOT NULL AND k.home_score <> k.away_score) AS is_shootout_inconsistent
FROM keyed k
LEFT JOIN bronze_shootouts s
  ON k.date = s.date AND k.home_team = s.home_team AND k.away_team = s.away_team;

-- Data quality report: real counts, computed by the pipeline.
CREATE OR REPLACE TABLE dq_report AS
SELECT 'rows_read_results_csv' AS issue, count(*) AS rows_affected,
       'Input row count' AS treatment FROM bronze_results
UNION ALL
SELECT 'rows_with_null_score_or_date', count(*),
       'Removed from silver (match not played or incomplete)'
FROM bronze_results WHERE date IS NULL OR home_score IS NULL OR away_score IS NULL
UNION ALL
SELECT 'rows_with_conflicting_key (same date + teams, different rows)', count(*),
       'Kept and flagged (is_conflicting_key): may be two real matches the same day'
FROM silver_matches WHERE is_conflicting_key
UNION ALL
SELECT 'rows_with_outlier_score (goal difference >= 20)', count(*),
       'Kept and flagged (is_outlier_score): extreme but plausible vs weak opponents; to be checked manually'
FROM silver_matches WHERE is_outlier_score
UNION ALL
SELECT 'shootouts_without_matching_match', count(*),
       'Ignored: no match in results.csv to attach them to'
FROM bronze_shootouts s ANTI JOIN bronze_results r
  ON s.date = r.date AND s.home_team = r.home_team AND s.away_team = r.away_team
UNION ALL
SELECT 'shootouts_attached_to_non_draw_score', count(*),
       'Kept and flagged (is_shootout_inconsistent): reason unknown (not a draw in results.csv)'
FROM silver_matches WHERE is_shootout_inconsistent
UNION ALL
SELECT 'rows_written_to_silver', count(*), 'Output row count' FROM silver_matches;
