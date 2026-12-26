# Where should San Diego act first to cut freeway delay?

**I turned 133 million freeway sensor readings into a recommendation: which ten locations to fix first, when, and what it would be worth.** This project covers the whole path, from raw Caltrans files to a cloud data warehouse to an interactive dashboard.

**Built by Ezer Patlan**, San Diego State University capstone · [LinkedIn](https://www.linkedin.com/in/ezer-patlan/) · [GitHub](https://github.com/patla001)

[![CI](https://github.com/patla001/snowflake-pems-traffic-pipeline/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/patla001/snowflake-pems-traffic-pipeline/actions/workflows/ci.yml)
![Snowflake](https://img.shields.io/badge/Snowflake-29B5E8?logo=snowflake&logoColor=white)
![Airflow](https://img.shields.io/badge/Airflow-3.2-017CEE?logo=apacheairflow&logoColor=white)
![dbt](https://img.shields.io/badge/dbt--snowflake-1.8-FF694A?logo=dbt&logoColor=white)
![Tableau](https://img.shields.io/badge/Tableau-E97627?logo=tableau&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)

### [▶ Open the live dashboard](https://public.tableau.com/views/SanDiegoFreewayDelayWheretoActFirst/WhereshouldSanDiegoactfirsttocutfreewaydelay?Year=2025) (no sign-in needed)

[![Interactive Tableau dashboard: map, corridor ranking, value of each fix, and delay by day and hour](tableau/screenshots/decision-dashboard.png)](https://public.tableau.com/views/SanDiegoFreewayDelayWheretoActFirst/WhereshouldSanDiegoactfirsttocutfreewaydelay?Year=2025)

Click a freeway or location to filter the charts. Move the sliders to test how many locations to fix, and by how much.

## The recommendation

| Question | Answer (2025 data) |
|---|---|
| **Where?** | Ten locations on I-15, I-5, SR-78 and I-805: 2% of the stations studied, 13% of the delay |
| **When?** | Weekdays from 2 to 7 PM, when 60% of the delay happens |
| **What is the problem costing?** | About **$442 million** a year in travelers' time, at the 441 stations studied |
| **What is a fix worth?** | About **$5.8 million a year** if delay at those ten locations fell by 10% |

<details>
<summary><b>How these numbers were calculated, and their limits</b></summary>

The figures cover mainline stations with at least 50% observed sensor data, so they are lower than the all-station totals further down. Delay is valued at $29.15 per vehicle-hour, the federal all-purpose value in [Caltrans' 2026 comparison table](https://dot.ca.gov/-/media/dot-media/programs/transportation-planning/documents/division-transportation-planning/transportation-economics/cal-bc-federal-comparison-of-value-matrix-2026-a11y.pdf). Savings are what-if estimates of public benefit before project costs, not a forecast for a specific project.

</details>

## How it works

```mermaid
flowchart LR
    A["Caltrans files<br/>133M hourly readings"] --> B["Snowflake<br/>clean and store"]
    B --> C["Star schema<br/>SQL and dbt"]
    C --> D["Tableau<br/>dashboard"]
    E["Airflow<br/>runs the steps"] -.-> B
    E -.-> C
```

1. **Collect:** ten years of hourly speed and traffic counts from San Diego-area freeway sensors.
2. **Clean:** load the files into Snowflake and remove duplicates.
3. **Model:** organize the data so questions about place, time and holidays are fast to answer.
4. **Decide:** put a dollar value on delay and rank where action would help most.

## Skills shown

| Skill | What I did | See it |
|---|---|---|
| **Business analysis** | Turned sensor data into a recommendation with a dollar value and stated limits | [Live dashboard](https://public.tableau.com/views/SanDiegoFreewayDelayWheretoActFirst/WhereshouldSanDiegoactfirsttocutfreewaydelay?Year=2025) |
| **Data modeling** | Star schema with station history (SCD Type 2) and a daily summary table | [Data model](docs/TECHNICAL.md#data-model) |
| **SQL and Snowflake** | Loaded and transformed 133M rows in about 3 minutes | [`sql/`](sql) |
| **Orchestration** | 8-step Airflow pipeline with retries and traceable batches | [`dags/`](dags) |
| **dbt** | 4 models with 20 data tests | [`dbt/`](dbt) · [live docs](https://patla001.github.io/snowflake-pems-traffic-pipeline) |
| **Testing and CI** | SQL logic, dbt and pipeline checks run on every change | [CI runs](https://github.com/patla001/snowflake-pems-traffic-pipeline/actions) |

## Another finding: delay fell 66% in 2020, then climbed back

| Year | Hourly readings | Total delay (vehicle-hours) | Note |
|------|------------------|-------------------------|------|
| 2019 | 13.1 M | **30.0 M** | before COVID |
| 2020 | 12.9 M | **10.3 M** | lockdown: **down 66%** |
| 2021 | 12.1 M | 18.3 M | partial recovery |
| 2022 | 12.5 M | 19.8 M | |
| 2023 | 12.6 M | 24.2 M | |
| 2024 | 12.6 M | 24.8 M | about 17% below 2019 |

*All stations, compared with driving at 65 mph. One vehicle-hour is one vehicle delayed for one hour.*

## See the pipeline run

![Demo: raw files, full local run, dbt lineage graph, and delay by year and by hour](docs/demo.gif)

*Recorded from a real run on the full dataset. You can [run it yourself without Snowflake](docs/TECHNICAL.md#run-it-locally-without-snowflake).*

## For engineers

- [Technical details](docs/TECHNICAL.md): architecture, data model, design decisions, limitations and setup
- [Pipeline runbook](docs/PIPELINE_EXECUTION.md): running and troubleshooting each step
- [Tableau workbooks](tableau/README.md): the dashboard file and how to refresh it

## License

For academic use; adapt as needed for course requirements. Underlying data is © Caltrans and subject to the [PeMS terms of use](https://pems.dot.ca.gov).
