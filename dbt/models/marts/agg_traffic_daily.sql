{{ config(
    materialized='incremental',
    unique_key=['station_sk', 'posted_date_sk'],
    incremental_strategy='merge',
    cluster_by=['posted_date_sk', 'district_sk'],
    on_schema_change='fail'
) }}

-- Port of TRAFFIC_PEMS_DB.EDW.refresh_agg_traffic_daily(batch_id)
-- (sql/03_pipeline_fact_load.sql:84-140).
--
-- Aggregates fact_traffic_hour to one row per (station, day). On incremental
-- runs, re-aggregates whole days in the same window as fact_traffic_hour, so a
-- day that was partly loaded is corrected on the next run.

with fact as (
    select * from {{ ref('fact_traffic_hour') }}

    {% if is_incremental() %}
    where posted_date_sk >= to_number(to_char({{ incremental_window_start(
        "select to_date(coalesce(max(posted_date_sk), 19000101)::varchar, 'YYYYMMDD') from " ~ this
    ) }}, 'YYYYMMDD'))
    {% endif %}
)

select
    station_sk,
    -- Caltrans can change a station's freeway or direction mid-day. Keep the latest,
    -- so the grain stays one row per station and day.
    max_by(freeway_sk, sample_datetime)  as freeway_sk,
    max_by(district_sk, sample_datetime) as district_sk,
    posted_date_sk,
    count(*)                  as hours_observed,
    sum(total_flow_veh)       as total_flow_veh,
    avg(avg_occupancy)        as avg_occupancy,
    avg(avg_speed_mph)        as avg_speed_mph,
    min(avg_speed_mph)        as peak_hour_speed_mph,
    sum(delay_veh_hours)      as total_delay_veh_hours,
    sum(vmt)                  as total_vmt,
    sum(vht)                  as total_vht
from fact
group by station_sk, posted_date_sk
