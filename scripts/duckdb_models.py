"""Run the repo's dbt models on DuckDB, with no warehouse account.

The Jinja is rendered with small stand-ins for dbt's functions and sqlglot
translates Snowflake SQL to DuckDB. Used by scripts/local_demo.py and
tests/transform. This runs the models' logic, not Snowflake itself.
"""

from pathlib import Path

import jinja2
import sqlglot

ROOT = Path(__file__).resolve().parents[1]
MARTS = ROOT / "dbt/models/marts"
MACRO = ROOT / "dbt/macros/incremental_window_start.sql"


def build(con, model, key, **variables):
    """Full build the first time, then an incremental merge on `key`."""
    exists = con.execute(
        "select count(*) from information_schema.tables where table_name = ?", [model]
    ).fetchone()[0]
    values = {"lookback_days": 7, **variables}
    env = jinja2.Environment(extensions=["jinja2.ext.do"])
    sql = env.from_string(MACRO.read_text() + (MARTS / f"{model}.sql").read_text()).render(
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


def build_marts(con, **variables):
    build(con, "fact_traffic_hour", ["station_sk", "sample_datetime"], **variables)
    build(con, "agg_traffic_daily", ["station_sk", "posted_date_sk"], **variables)
