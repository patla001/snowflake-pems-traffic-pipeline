# Tableau workbook build spec

This is the worksheet-by-worksheet recipe for the 4-dashboard story. Open
`dashboard.twb` in Tableau Desktop, connect to `TRAFFIC_PEMS_DB.ANALYTICS`,
and follow each section. Save as `.twbx` when done so the extract travels
with the workbook to Tableau Public.

## Data sources to add

Connect each of the following as a separate data source (Data → New Data
Source → Snowflake → pick the ANALYTICS view). All are in
`TRAFFIC_PEMS_DB.ANALYTICS`.

| Data source             | Source view             | Connection mode  |
| ----------------------- | ----------------------- | ---------------- |
| District scorecard      | `v_district_summary`    | Extract (~600 rows) |
| Top bottlenecks         | `v_top_bottlenecks`     | Extract (~40k rows) |
| Hourly pattern          | `v_wait_by_pattern`     | Extract (~400k rows) |
| Holiday vs normal       | `v_holiday_vs_normal`   | Extract (~150k rows) |
| Day vs night            | `v_day_vs_night`        | Extract — **filter to last 24 months** (data → edit extract → add filter on `YEAR >= YEAR(TODAY())-2`) |

> `v_wait_by_freeway_hour` is intentionally NOT used — its grain (date × hour
> × freeway, ~100M rows) exceeds the Tableau Public extract ceiling. The
> Dashboard 3 heatmap reads `v_wait_by_pattern` instead, which collapses
> the date dimension and fits comfortably.

## Global style conventions

- **Font family**: Tableau Book (default), one family only. No mixing.
- **Type hierarchy**: 18pt bold dashboard title / 14pt worksheet title / 11pt captions / 10pt tooltips.
- **Palette**: muted slate background (`#F4F4F2`), single accent (Caltrans-orange `#E68A2E`) for highlighted marks, sequential `Orange-Blue Diverging` palette for the heatmap, Tableau `Color Blind 10` for categorical splits.
- **Number formats**: `#,##0` for veh-hours; `#,##0.0` for speeds; `mm/yyyy` for monthly axis.
- **Tooltip pattern**: 1 bold metric line, then 2–3 thin context lines, then a footer caption (always `<Sheet>` action mark).
- **Title pattern**: phrase each title as a **question the chart answers**, e.g. *"Where does California's freeway delay actually concentrate?"* — not *"Delay by district"*.
- **One headline insight per dashboard** in a `Text` annotation, top-right or top-left, ~70 words max.
- **Caption footer** on every dashboard (Layout → Floating → Text):  
  `Caltrans PeMS, 2022–2025 · Snowflake + Airflow 3 + dbt · Refreshed {YYYY-MM-DD} · github.com/patla001/snowflake-pems-traffic-pipeline`

---

## Dashboard 1 — California Freeway Delay: A Statewide Overview

*Source: `v_district_summary`*

### Calculated fields to add

| Name                  | Formula                                                      |
| --------------------- | ------------------------------------------------------------ |
| `Total Delay (MM Vh-Hr)` | `SUM([Total Delay Veh Hours]) / 1000000`                  |
| `Year-Month`          | `DATE(DATEPARSE('yyyy-M', STR([Year]) + '-' + STR([Month])))` |

### Worksheet 1.1 — `KPI: Total Delay`
- Mark type: Text (BAN)
- Add `[Total Delay (MM Vh-Hr)]` to Text → format as `#,##0.0 MM Vh-Hr`
- Filter: Year-Month → last 12 months
- Title: hidden (the dashboard caption serves as label)

### Worksheet 1.2 — `KPI: Avg Speed`
- Same shape, `AVG([Avg Speed Mph])`, format `##.0 mph`

### Worksheet 1.3 — `KPI: Stations Observed`
- `SUM([Stations Observed])`, format `#,##0`

### Worksheet 1.4 — `KPI: Total VMT`
- `SUM([Total Vmt]) / 1000000`, format `#,##0 MM`

### Worksheet 1.5 — `Delay by district (bar)`
- Bar chart: `[District Name]` (rows), `[Total Delay (MM Vh-Hr)]` (cols)
- Sort: descending
- Color: single accent
- Title: *"Where does California's freeway delay concentrate?"*
- Quick filter: `[Year]` (drop-down, single-select)

### Worksheet 1.6 — `Monthly trend (area)`
- Area chart: `[Year-Month]` (cols) × `[Total Delay (MM Vh-Hr)]` (rows)
- Color: `[Region]` (stacked)
- Title: *"How has delay shifted month over month?"*

### Dashboard assembly
- Layout: Floating dashboard, 1200×900 px
- Row 1: 4 KPI tiles, equal width
- Row 2 (left 60%): District bar chart
- Row 2 (right 40%): Monthly trend
- Row 3 (full width): Caption footer
- Insight callout (floating, top-right): *"District 7 (Los Angeles) generates ~38% of statewide freeway delay-hours — roughly 3× the next-most-congested district, even after normalizing for VMT."*

---

## Dashboard 2 — Where the Pain Is: Top Bottlenecks

*Source: `v_top_bottlenecks`*

### Calculated fields

| Name                       | Formula                                                                    |
| -------------------------- | -------------------------------------------------------------------------- |
| `Total Delay (Vh-Hr)`      | `SUM([Sum Delay Veh Hours])`                                               |
| `Avg Peak Speed (mph)`     | `AVG([Avg Peak Hour Speed Mph])`                                           |

### Worksheet 2.1 — `Bottleneck map`
- Mark type: Map (background map: Tableau Light)
- Lat/Lon: `[Latitude]`, `[Longitude]`
- Detail: `[Station Id]`
- Size: `[Total Delay (Vh-Hr)]`
- Color: `[Avg Peak Speed (mph)]` → reverse the palette so **slow = red**
- Filter: `[Year]` (single-select), `[District Name]` (multi-select), Top N by `[Total Delay (Vh-Hr)]` → 250
- Tooltip:  
  ```
  <Station Name> (<Station Id>)
  <Freeway> · <Direction Of Travel>
  ─────────────
  Total delay     <Total Delay (Vh-Hr)> Vh-Hr
  Avg peak speed  <Avg Peak Speed (mph)> mph
  Days observed   <Days Observed>
  ```
- Title: *"Where on the network does delay concentrate?"*

### Worksheet 2.2 — `Top 20 stations (table)`
- Mark type: Bar / Text
- Rows: `[Station Name]`, `[Freeway]`, `[Direction Of Travel]`
- Cols: `[Total Delay (Vh-Hr)]`
- Sort: descending by delay
- Filter: Top 20
- Title: *"Which 20 stations cost drivers the most?"*

### Dashboard assembly
- 1200×900 px floating
- Map (top, 70% height) + table (bottom-right, 30%) + insight callout (bottom-left)
- **Action filter**: clicking a map dot → highlights matching row in the table (Dashboard → Actions → Highlight; Source = map, Target = table, Target Field = `[Station Id]`)
- Insight: *"The ten worst-ranked stations alone produce more annual delay-hours than entire Caltrans districts outside the LA basin."*

---

## Dashboard 3 — When the Pain Hits: Time Patterns

*Source: `v_wait_by_pattern` (heatmap + peak-period bars), `v_day_vs_night` (small bar)*

### Calculated fields (on `v_wait_by_pattern`)

| Name                   | Formula                                                                                                                                            |
| ---------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| `Day-of-Week order`    | `CASE [Day Name] WHEN 'Monday' THEN 1 WHEN 'Tuesday' THEN 2 WHEN 'Wednesday' THEN 3 WHEN 'Thursday' THEN 4 WHEN 'Friday' THEN 5 WHEN 'Saturday' THEN 6 ELSE 7 END` |
| `Hour-of-Day order`    | `INT(LEFT([Hour Label], 2))` — or use `[Hour Sk]` directly                                                                                          |

### Worksheet 3.1 — `Heatmap: dow × hod`
- Mark type: Square
- Rows: `[Day Name]` (sort by `[Day-of-Week order]` ascending)
- Cols: `[Hour Label]` (sort by `[Hour-of-Day order]` ascending)
- Color: `AVG([Avg Delay Min Per Veh])` → sequential diverging palette, white at 0
- Filter: `[District Name]` (multi-select), `[Freeway Label]` (optional, multi-select)
- Tooltip: bold delay value + day/hour/peak-period context
- Title: *"When does delay actually happen across a week?"*
- Size: cell size ~26×26 px so the grid reads at-a-glance

### Worksheet 3.2 — `Peak-period bars`
- Bar: `[Peak Period]` (cols, custom sort: AM_PEAK, MIDDAY, PM_PEAK, EVENING, OVERNIGHT), `SUM([Total Delay Veh Hours])` (rows)
- Color: single accent; highlight PM_PEAK
- Title: *"Which window dominates the total?"*

### Worksheet 3.3 — `Daylight vs Night` (uses `v_day_vs_night`)
- Bar: `[Time Class]` (cols), `SUM([Total Delay Veh Hours])` (rows)
- Color: light slate vs dark slate
- Title: *"How much delay happens after dark?"*

### Dashboard assembly
- 1200×900 px floating
- Top 70%: heatmap (hero)
- Bottom-left 60%: peak-period bars
- Bottom-right 40%: daylight vs night
- Insight: *"The PM peak (15:00–18:00) accounts for ~41% of weekly delay-hours despite covering only 17% of the week's hours. Tuesday–Thursday afternoons are the worst."*

---

## Dashboard 4 — Holiday & Travel Anomalies (with San Diego deep-dive)

*Sources: `v_holiday_vs_normal` + the existing 3 D11 worksheets (case-study panel)*

### Calculated fields (on `v_holiday_vs_normal`)

| Name              | Formula                                                  |
| ----------------- | -------------------------------------------------------- |
| `Holiday Class`   | `IF [Day Class] = 'HOLIDAY' THEN [Holiday Name] ELSE 'Non-holiday' END` |
| `Delay (MM Vh-Hr)`| `SUM([Total Delay Veh Hours]) / 1000000`                 |

### Worksheet 4.1 — `Holiday vs normal (bars)`
- Bar: `[Holiday Name]` (rows, filter out empty), `[Delay (MM Vh-Hr)]` (cols)
- Color: `[Is Travel Heavy]` (true = accent, false = grey)
- Sort: descending
- Filter: `[Day Class] = 'HOLIDAY'`
- Title: *"Which holidays actually move traffic?"*

### Worksheet 4.2 — `Reference: matched non-holiday baseline`
- Bar: same shape but `[Day Class] = 'NON_HOLIDAY'`, matched on `[Day Name]` and `[Month Name]`
- Display alongside 4.1 with a calculated field to compute lift (`(holiday - non_holiday) / non_holiday`)

### Worksheet 4.3 — `San Diego deep-dive` (case-study panel)
- Re-use the existing 3 worksheets (`Daily total delay across December`,
  `Day-of-week x Time-of-day Delay Heatmap`, `Weekday vs Weekend split`) —
  they already exist in the workbook
- Group them on a single container with a "Case study: San Diego (District 11), December 2022" header
- Title pattern: *"Drill into a single corridor: how a one-month sample looks under the same model"*

### Dashboard assembly
- 1200×900 px floating
- Top 50%: holiday vs normal comparison
- Bottom 50%: SD case-study container with a small header
- Insight: *"Thanksgiving and Memorial Day are the only holidays that consistently exceed matched-weekday baselines statewide; the July 4 effect is concentrated in coastal districts (D7, D11)."*

---

## Story tab

Use Tableau's **Story** feature (top toolbar → New Story) to stitch the 4 dashboards into a guided narrative:

1. **Title slide**: *"California Freeway Delay — what costs Californians 800M hours a year, and where"*. Single paragraph context + author byline + GitHub link.
2. **Statewide overview** → Dashboard 1
3. **Where it concentrates** → Dashboard 2
4. **When it happens** → Dashboard 3
5. **What causes spikes** → Dashboard 4
6. **Closing slide**: pipeline architecture diagram (the one already in the root README) + tech stack + LinkedIn handle

Each story point gets a one-sentence caption above the dashboard explaining *what to look at*.

---

## Action filters across dashboards

Set up these dashboard actions (Dashboard → Actions → Add Action):

- **D1 → D2**: clicking a district bar in D1 navigates to D2 filtered to that district (Action type: *Filter*, Run on: *Select*, Source: D1 district chart, Target: D2)
- **D2 map → D2 table**: highlight (described above)
- **D3 heatmap → D3 peak-period bars**: filter (clicking a cell filters the peak-period bars to that day-of-week)

---

## Saving for Tableau Public

1. **File → Save As** → choose `.twbx` (Packaged Workbook). This embeds all extracts.
2. Filename: `pems-traffic-delay-california.twbx` (Tableau Public uses this as the slug)
3. **Publish**: File → Save to Tableau Public As… → sign in → fill metadata:
   - **Title**: *"California Freeway Delay (Caltrans PeMS, 2022–2025)"*
   - **Description**: *"Statewide analysis of freeway delay built on a Snowflake + Airflow 3 + dbt pipeline. ~1B detector-hours of Caltrans PeMS data, dimensional model with SCD2 stations, daily rollup. Source: github.com/patla001/snowflake-pems-traffic-pipeline."*
   - **Tags**: `caltrans`, `pems`, `traffic`, `california`, `snowflake`, `airflow`, `dbt`
   - **Show sheets as tabs**: ✓
4. After publish, copy the URL (format: `https://public.tableau.com/views/<workbook>/<story>`).
5. Capture screenshots — see `tableau/README.md` for the screenshot recipe.

## Acceptance checklist

- [ ] All 4 dashboards rendered, no broken refs, no red `!` icons
- [ ] Every dashboard has: 1 title that asks a question, 1 insight callout, 1 caption footer
- [ ] Action filters (D1→D2, D2 map→table, D3 heatmap→bars) all fire on click
- [ ] Story has 6 points with captions
- [ ] `.twbx` opens cleanly on a machine without Snowflake credentials (the extract proves it)
- [ ] Tableau Public URL renders the story on first load with no auth required
- [ ] 4 screenshots committed to `tableau/screenshots/` (one per dashboard, 1600px wide PNG)
