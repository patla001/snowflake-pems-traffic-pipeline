"""Runs the dbt models' SQL on DuckDB, so load logic is tested without a warehouse.

The Jinja is rendered with small stand-ins for dbt's functions and sqlglot
translates Snowflake SQL to DuckDB. This checks logic, not Snowflake itself.
"""

import re
from pathlib import Path

import duckdb
import jinja2
import pytest
import sqlglot

ROOT = Path(__file__).resolve().parents[2]
MARTS = ROOT / "dbt/models/marts"
MACRO = (ROOT / "dbt/macros/incremental_window_start.sql").read_text()


def build(con, model, key, **variables):
    """Full build the first time, then an incremental merge on `key`."""
    exists = con.execute(
        "select count(*) from information_schema.tables where table_name = ?", [model]
    ).fetchone()[0]
    values = {"lookback_days": 7, **variables}
    env = jinja2.Environment(extensions=["jinja2.ext.do"])
    sql = env.from_string(MACRO + (MARTS / f"{model}.sql").read_text()).render(
        config=lambda **_: "",
        ref=lambda name: name,
        source=lambda _schema, name: name,
        this=model,
        is_incremental=lambda: bool(exists),
        var=lambda name, default=None: values.get(name, default),
    )
    query = sqlglot.transpile(sql, read="snowflake", write="duckdb")[0]
    if not exists:
        con.execute(f"create table {model} as {query}")
        return
    con.execute(f"create or replace temp table new_rows as {query}")
    match = " and ".join(f"t.{c} = n.{c}" for c in key)
    con.execute(f"delete from {model} t using new_rows n where {match}")
    con.execute(f"insert into {model} select * from new_rows")


def run(con, **variables):
    build(con, "fact_traffic_hour", ["station_sk", "sample_datetime"], **variables)
    build(con, "agg_traffic_daily", ["station_sk", "posted_date_sk"], **variables)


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


def test_holiday_seed_covers_every_full_year_once():
    sql = (ROOT / "sql/03_seed_dim_holiday.sql").read_text()
    dates = re.findall(r"\(DATE '(\d{4}-\d\d-\d\d)'", sql)
    assert len(dates) == len(set(dates))
    for year in range(2016, 2027):
        assert sum(d.startswith(str(year)) for d in dates) >= 12
