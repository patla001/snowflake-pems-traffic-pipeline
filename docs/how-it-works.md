| [Overview](../README.md) | [Findings](findings.md) | **📍 How it works** | [Skills](skills.md) | [Technical details](TECHNICAL.md) | [▶ Live dashboard](https://public.tableau.com/views/SanDiegoFreewayDelayWheretoActFirst/WhereshouldSanDiegoactfirsttocutfreewaydelay?Year=2025) |
|:---:|:---:|:---:|:---:|:---:|:---:|

# How it works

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

## Watch it run

![Demo: raw files, full local run, dbt lineage graph, and delay by year and by hour](demo.gif)

*A real run on the full dataset. You can [run it yourself without Snowflake](TECHNICAL.md#run-it-locally-without-snowflake).*
