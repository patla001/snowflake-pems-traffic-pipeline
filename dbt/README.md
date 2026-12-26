# dbt project — pems_pipeline

A parallel transform layer being introduced alongside the existing Snowflake
Scripting procs. The procs (called by the Airflow DAG) still own production
data in the `EDW` schema; dbt builds run into a separate `DBT_DEV_MARTS` schema
so the two can be diffed safely.

## One-time setup

Use a **separate** Python venv from the Airflow one — `dbt-core` pins on
different dependency versions than Airflow 3.x and the two clobber each
other if installed in the same env.

```bash
python3 -m venv .venv-dbt
source .venv-dbt/bin/activate
pip install --upgrade pip
pip install 'dbt-core>=1.8,<2' 'dbt-snowflake>=1.8,<2'
```

## Configure credentials

Add these lines to the gitignored `.env` at the repo root (the same file
that already holds `AIRFLOW_CONN_SNOWFLAKE_DEFAULT`):

```bash
SNOWSQL_PWD=your-snowflake-password
DBT_SNOWFLAKE_ACCOUNT=myorg-myaccount
DBT_SNOWFLAKE_USER=MYUSER
```

Use the **plain** password — not URL-encoded. `profiles.yml` reads it at
runtime via `{{ env_var('SNOWSQL_PWD') }}`, so nothing sensitive is ever
committed.

## Run from the repo root

Use the `scripts/dbt.sh` wrapper — it sources `.env` and pins
`--profiles-dir`/`--project-dir` so you don't have to.

```bash
./scripts/dbt.sh deps                              # install dbt-utils
./scripts/dbt.sh debug                             # "All checks passed!"
./scripts/dbt.sh run  --select dim_freeway         # build into DBT_DEV_MARTS
./scripts/dbt.sh test --select dim_freeway         # not_null tests
```

Equivalent raw form if you'd rather not use the wrapper:

```bash
export SNOWSQL_PWD='your-snowflake-password'
export DBT_SNOWFLAKE_ACCOUNT='myorg-myaccount' DBT_SNOWFLAKE_USER='MYUSER'
dbt debug --profiles-dir ./dbt --project-dir ./dbt
```

## Verify the port is correct

`dim_freeway` is a one-for-one port of `EDW.merge_dim_freeway()`. The
rowcounts should match exactly:

```sql
SELECT 'proc' AS source, COUNT(*) AS n FROM TRAFFIC_PEMS_DB.EDW.dim_freeway
UNION ALL
SELECT 'dbt',  COUNT(*) FROM TRAFFIC_PEMS_DB.DBT_DEV_MARTS.dim_freeway;
```

## What's here

| Model | Built from | Type |
|---|---|---|
| `dim_freeway` | `EDW.merge_dim_freeway` | table |
| `dim_station` | `dim_station_snapshot` + station metadata | table over an SCD2 snapshot |
| `fact_traffic_hour` | `EDW.load_fact_traffic_hour` | incremental merge |
| `agg_traffic_daily` | `EDW.refresh_agg_traffic_daily` | incremental merge |

`fact_traffic_hour` still joins the station and freeway dimensions built by the
stored procedures, so the Airflow pipeline must run at least once first.

## Incremental runs and backfills

Each run re-reads the last `lookback_days` (7) and merges on the model's key, so
late hours are picked up. To load data older than that, pass a start date:

```bash
./scripts/dbt.sh build --vars '{backfill_start_date: "2018-01-01"}'
```

## Refresh the docs site (`docs-site/index.html`)

The repo ships a pre-built `docs-site/index.html` for GitHub Pages. To refresh it
after editing models:

```bash
./scripts/dbt.sh docs generate --static
cp dbt/target/static_index.html docs-site/index.html
git add docs-site/index.html && git commit -m "Refresh dbt docs site"
```

Or trigger the **dbt docs → GitHub Pages** workflow (requires `SNOWSQL_PWD`
as a repository secret) to regenerate and deploy it. It is started by hand because it needs an
active Snowflake account.
