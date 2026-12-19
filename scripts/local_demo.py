"""Run the pipeline on this machine: raw PeMS files -> star schema -> results.

No Snowflake or Airflow needed. Loads the Station Hour files with DuckDB, then
builds the fact and daily rollup from the same dbt SQL used on Snowflake.
Dimensions are simplified: one current row per station, no SCD2 history.

    pip install -r requirements-test.txt
    python scripts/local_demo.py data/station-hour --years 2019-2020
"""

import argparse
import sys
import time
from pathlib import Path

import duckdb

from duckdb_models import build_marts

COLUMNS = [
    "sample_datetime", "station_id", "district", "freeway", "direction_of_travel", "lane_type",
    "station_length_mi", "samples", "pct_observed", "total_flow_veh", "avg_occupancy", "avg_speed_mph",
]


def find_files(folder, years):
    first, _, last = years.partition("-")
    wanted = range(int(first), int(last or first) + 1)
    return [f for f in sorted(folder.glob("*_station_hour_*.txt.gz")) if int(f.name.split("_")[-2]) in wanted]


def load_staging(con, files):
    con.execute("""
        create table stg_pems_hour_deduped (
            sample_datetime timestamp, station_id int, district smallint, freeway smallint,
            direction_of_travel varchar, lane_type varchar, station_length_mi decimal(6,3), samples int,
            pct_observed decimal(5,2), total_flow_veh decimal(10,2), avg_occupancy decimal(8,6),
            avg_speed_mph decimal(6,2))""")
    for f in files:  # one file = one month, so duplicates can only occur within a file
        source = "read_csv(?, header=false, all_varchar=true, null_padding=true, names=?)"
        fields = ", ".join(COLUMNS[1:])
        con.execute(f"""
            insert into stg_pems_hour_deduped
            select strptime(sample_datetime, '%m/%d/%Y %H:%M:%S'), {fields} from {source}
            qualify row_number() over (partition by station_id, sample_datetime) = 1""", [str(f), COLUMNS])


def build_dimensions(con):
    con.execute("""
        create table dim_station as
            select row_number() over (order by station_id) station_sk, station_id station_nk, true is_current
            from (select distinct station_id from stg_pems_hour_deduped);
        create table dim_freeway as
            select row_number() over (order by freeway, direction_of_travel) freeway_sk,
                   freeway freeway_number, direction_of_travel
            from (select distinct freeway, direction_of_travel from stg_pems_hour_deduped);
        create table dim_date as
            select cast(strftime(d, '%Y%m%d') as int) date_sk, cast(d as date) full_date
            from range(timestamp '2015-01-01', timestamp '2031-01-01', interval 1 day) r(d)""")


def check(con):
    """The same rules as the dbt tests: complete keys and one row per grain."""
    tests = {
        "fact: one row per station and hour":
            "select count(*) from (select 1 from fact_traffic_hour group by station_sk, sample_datetime having count(*) > 1)",
        "daily: one row per station and day":
            "select count(*) from (select 1 from agg_traffic_daily group by station_sk, posted_date_sk having count(*) > 1)",
        "fact: no missing keys":
            "select count(*) from fact_traffic_hour where station_sk is null or freeway_sk is null or posted_date_sk is null",
        "no staged rows lost":
            "select abs((select count(*) from stg_pems_hour_deduped) - (select count(*) from fact_traffic_hour))",
    }
    failed = 0
    for name, sql in tests.items():
        bad = con.execute(sql).fetchone()[0]
        failed += bool(bad)
        print(f"      {'PASS' if not bad else f'FAIL ({bad:,} rows)'}  {name}", flush=True)
    return failed


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder", type=Path)
    p.add_argument("--years", default="2019-2020", help="one year or a range (default: 2019-2020)")
    p.add_argument("--db", default=":memory:", help="DuckDB file; use one for many years")
    args = p.parse_args()

    files = find_files(args.folder, args.years)
    if not files:
        sys.exit(f"No Station Hour files for {args.years} in {args.folder}")
    if args.db != ":memory:" and Path(args.db).exists():
        sys.exit(f"{args.db} already exists; choose a new file name")
    con = duckdb.connect(args.db)
    con.execute("set memory_limit = '8GB'; set threads = 8; set preserve_insertion_order = false")
    count = lambda table: con.execute(f"select count(*) from {table}").fetchone()[0]

    def step(number, label, action):
        print(f"[{number}/4] {label}", flush=True)
        start = time.perf_counter()
        result = action()
        return result, time.perf_counter() - start

    _, s = step(1, f"Load and deduplicate {len(files)} raw files", lambda: load_staging(con, files))
    print(f"      {count('stg_pems_hour_deduped'):,} rows  ({s:.1f}s)", flush=True)
    _, s = step(2, "Build dimensions", lambda: build_dimensions(con))
    print(f"      {count('dim_station'):,} stations, {count('dim_freeway')} freeway directions  ({s:.1f}s)", flush=True)
    _, s = step(3, "Build dbt models: fact_traffic_hour, agg_traffic_daily", lambda: build_marts(con))
    print(f"      {count('fact_traffic_hour'):,} hourly rows, {count('agg_traffic_daily'):,} daily rows  ({s:.1f}s)", flush=True)
    failed, _ = step(4, "Run data tests", lambda: check(con))

    print("\nSan Diego freeway delay (million vehicle-hours)", flush=True)
    rows = con.execute("""
        select posted_date_sk // 10000, sum(total_delay_veh_hours) / 1e6
        from agg_traffic_daily group by 1 order by 1""").fetchall()
    top = max(r[1] for r in rows)
    for year, delay in rows:
        print(f"  {year}  {'█' * round(delay / top * 40):<40} {delay:5.1f}", flush=True)
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
