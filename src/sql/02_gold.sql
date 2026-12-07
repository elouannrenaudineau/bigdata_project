-- Gold: final dataset answering the research question.
-- venue = 'home'    -> the home team plays in its own country (neutral = FALSE)
-- venue = 'neutral' -> control group: "home" team is arbitrary, no advantage expected
CREATE OR REPLACE TABLE gold_home_advantage AS
SELECT decade,
       CASE WHEN neutral THEN 'neutral' ELSE 'home' END AS venue,
       count(*) AS matches,
       round(avg((result = 'H')::INT), 4) AS home_win_rate,
       round(avg((result = 'D')::INT), 4) AS draw_rate,
       round(avg((result = 'A')::INT), 4) AS away_win_rate,
       round(avg(home_score - away_score), 3) AS avg_goal_diff
FROM silver_matches
GROUP BY decade, venue
ORDER BY decade, venue;
