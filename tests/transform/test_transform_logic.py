"""Tests the dbt models' load logic on DuckDB, without a warehouse."""

import re
import sys
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from duckdb_models import build_marts as run  # noqa: E402


def add_hour(con, ts, speed=32.5, flow=1000):
    con.execute(
        "insert into stg_pems_hour_deduped values (1, ?, 11, 5, 'N', 1.0, 10, 100, ?, 0.1, ?)",
        [ts, flow, speed],
    )


@pytest.fixture
def con():
    c = duckdb.connect()
    c.execute("""
        create table stg_pems_hour_deduped (
            station_id int, sample_datetime timestamp, district int, freeway int,
            direction_of_travel varchar, station_length_mi double, samples int,
            pct_observed double, total_flow_veh double, avg_occupancy double, avg_speed_mph double);
        create table dim_station as select 10 station_sk, 1 station_nk, true is_current;
        create table dim_freeway as select 20 freeway_sk, 5 freeway_number, 'N' direction_of_travel;
        create table dim_date as
            select cast(strftime(d, '%Y%m%d') as int) date_sk, cast(d as date) full_date
            from range(timestamp '2018-01-01', timestamp '2025-01-01', interval 1 day) r(d);
    """)
    return c


def hours(con, day):
    row = con.execute(
        "select hours_observed from agg_traffic_daily where posted_date_sk = ?", [day]
    ).fetchone()
    return row[0] if row else None


def test_delay_formula_and_clamp(con):
    add_hour(con, "2024-06-10 08:00", speed=32.5)  # half of free flow
    add_hour(con, "2024-06-10 09:00", speed=80)    # faster than free flow
    run(con)
    rows = con.execute(
        "select delay_veh_hours from fact_traffic_hour order by sample_datetime"
    ).fetchall()
    assert rows[0][0] == pytest.approx(1000 * (1 / 32.5 - 1 / 65))
    assert rows[1][0] == 0


def test_late_hour_updates_fact_and_daily_total(con):
    add_hour(con, "2024-06-10 08:00")
    add_hour(con, "2024-06-10 10:00")
    run(con)
    add_hour(con, "2024-06-10 09:00")
    run(con)
    assert hours(con, 20240610) == 3


def test_older_year_needs_backfill_date(con):
    add_hour(con, "2024-06-10 08:00")
    run(con)
    add_hour(con, "2018-03-01 08:00")
    run(con)
    assert hours(con, 20180301) is None
    run(con, backfill_start_date="2018-01-01")
    assert hours(con, 20180301) == 1


def test_rerun_is_idempotent(con):
    add_hour(con, "2024-06-10 08:00")
    run(con)
    before = con.execute("select * from fact_traffic_hour").fetchall()
    run(con)
    assert con.execute("select * from fact_traffic_hour").fetchall() == before


def test_station_changing_freeway_midday_stays_one_daily_row(con):
    con.execute("insert into dim_freeway values (21, 805, 'N')")
    add_hour(con, "2024-06-10 08:00")
    add_hour(con, "2024-06-10 09:00")
    con.execute("update stg_pems_hour_deduped set freeway = 805 where hour(sample_datetime) = 9")
    run(con)
    rows = con.execute("select freeway_sk, hours_observed from agg_traffic_daily").fetchall()
    assert rows == [(21, 2)]


def test_holiday_seed_covers_every_full_year_once():
    sql = (ROOT / "sql/03_seed_dim_holiday.sql").read_text()
    dates = re.findall(r"\(DATE '(\d{4}-\d\d-\d\d)'", sql)
    assert len(dates) == len(set(dates))
    for year in range(2016, 2027):
        assert sum(d.startswith(str(year)) for d in dates) >= 12
