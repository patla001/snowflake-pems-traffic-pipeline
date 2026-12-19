-- ============================================================
-- 05_check_duplicate_facts.sql — Find hours loaded twice for one station
-- Read-only. Expected result: 0 extra rows.
-- ============================================================
--
-- Before the fix in 03_pipeline_fact_load.sql, re-running a batch after a
-- station changed could load its hours again under the new station_sk.
-- The raw files for Dec 2015 - Apr 2026 hold 132,573,207 rows.
-- ============================================================

SELECT COUNT(*)                                              AS fact_rows,
       COUNT(DISTINCT st.station_nk, f.sample_datetime)      AS station_hours,
       COUNT(*) - COUNT(DISTINCT st.station_nk, f.sample_datetime) AS extra_rows
FROM TRAFFIC_PEMS_DB.EDW.fact_traffic_hour f
JOIN TRAFFIC_PEMS_DB.EDW.dim_station st ON st.station_sk = f.station_sk;
