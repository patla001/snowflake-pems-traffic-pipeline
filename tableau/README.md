# Tableau workbook — build, refresh, publish

**Published:** [San Diego Freeway Delay: Where to Act First](https://public.tableau.com/views/SanDiegoFreewayDelayWheretoActFirst/WhereshouldSanDiegoactfirsttocutfreewaydelay?Year=2025).
The workbook is [`pems_decision_dashboard.twbx`](pems_decision_dashboard.twbx). Its data is
packaged inside, so it opens in Tableau without a Snowflake connection.

The rest of this page covers the earlier `dashboard.twb` and the larger plan.

The plan for a 4-dashboard story (not published yet) built on the PeMS pipeline's
`TRAFFIC_PEMS_DB.ANALYTICS` views, packaged for Tableau Public.

- **Build spec** — [`spec.md`](spec.md) — worksheet-by-worksheet recipe
  (calcs, marks, filters, tooltips, action filters, story slides)
- **Workbook** — `dashboard.twb` (Tableau live XML, sanitized — no creds)
- **Screenshots** — `screenshots/*.png` (committed after each dashboard rev)

## Prereqs

- Tableau Desktop 2024.1+ (Public version of Desktop, free, is fine)
- A free [public.tableau.com](https://public.tableau.com) account
- The Snowflake `ANALYTICS` schema populated (run the pipeline once first)
- `v_wait_by_pattern` view created — it's the only new SQL the polish
  needed. Apply it the same way as every other view in `sql/04_views.sql`
  (the file is idempotent — `CREATE OR REPLACE VIEW`, safe to re-run):

  ```bash
  # Uses the snowsql `pems` connection in ~/.snowsql/config; password
  # comes from the SNOWSQL_PWD env var.
  SNOWSQL_PWD="$(grep '^SNOWSQL_PWD=' .env | cut -d= -f2-)" \
    snowsql -c pems -f sql/04_views.sql
  ```

  Then sanity-check the row count:

  ```bash
  SNOWSQL_PWD="$(grep '^SNOWSQL_PWD=' .env | cut -d= -f2-)" \
    snowsql -c pems -q "SELECT COUNT(*) FROM TRAFFIC_PEMS_DB.ANALYTICS.v_wait_by_pattern;"
  ```

## Refreshing the extracts

The published `.twbx` carries embedded extracts. To pick up new data:

1. Open `dashboard.twb` in Tableau Desktop
2. **Data → Edit Data Source** → re-enter the Snowflake server / username /
   role (the workbook is sanitized — these fields are intentionally blank)
3. **Data → <data source> → Extract → Refresh** for each of the 5 sources
4. **File → Save As** → `.twbx`
5. **Server → Tableau Public → Save to Tableau Public As…** → overwrite

## Sanitization (what's already done in `dashboard.twb`)

The `.twb` XML had embedded credentials that would leak when published. The
`<connection class='snowflake'>` element now ships with **empty values** for:

- `username`
- `server` (the Snowflake account hostname)
- `service` (the role)
- `caption` (was a duplicate of the server hostname)

To verify before any future commit (substitute your own account/user/role tokens):

```bash
grep -E "(<your-snowflake-account-id>|<your-snowflake-user>|<your-role>)" \
  tableau/dashboard.twb && \
  echo "WARN: credentials present — re-sanitize before publishing" || \
  echo "clean"
```

When you refresh the extract in Desktop, you'll re-enter these. They live
in your local Tableau Desktop session — they're not written back to the
`.twb`. Tableau Public's `.twbx` carries the extract, not the connection,
so the credentials don't leave your machine.

## Publishing to Tableau Public

Tableau Public **cannot connect to Snowflake live** — it only accepts
packaged workbooks (`.twbx`) with embedded extracts. The 5 data sources
are sized so all 5 extracts fit comfortably under Tableau Public's 15M-row
ceiling. See `spec.md` § "Data sources to add" for the extract sizing
table.

1. In Tableau Desktop: **Server → Tableau Public → Save to Tableau Public As…**
2. Sign in with your Tableau Public account
3. Use the metadata in `spec.md` § "Saving for Tableau Public"
4. After publish, copy the URL — paste it into the **Live demo** section
   of the root `README.md`

## Capturing screenshots

After the workbook is published:

1. Open each dashboard on `public.tableau.com` at 1440px+ window width
2. Browser zoom 100% (`Cmd+0`)
3. macOS: `Cmd+Shift+4` → drag over the dashboard frame only (no browser chrome)
4. Save as `tableau/screenshots/01-overview.png`, `02-bottlenecks.png`,
   `03-time-patterns.png`, `04-holiday-anomalies.png`
5. Aim for ≤ 600 KB each; Tableau Public's static export is around 1600px
   wide which is fine
6. Commit:

   ```bash
   git add tableau/screenshots/*.png
   git commit -m "Tableau: add dashboard screenshots"
   ```

Then add them to the root `README.md`.

## Known constraints

- **`v_wait_by_freeway_hour` is unused** in the polish workbook — its
  date×hour×freeway grain (~100M rows) doesn't fit in a Tableau Public
  extract. `v_wait_by_pattern` collapses the date dimension and stands in.
- **Schema changes invalidate extracts.** If new ANALYTICS columns appear,
  re-edit the data source, refresh the extract, re-publish.
- **The .twb is XML; Tableau Desktop owns the file.** If you edit
  `dashboard.twb` by hand (e.g. another credential scrub), back up first —
  malformed XML produces silent errors when Desktop next opens it.
