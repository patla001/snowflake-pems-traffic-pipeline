# Where should San Diego act first to cut freeway delay?

| **📍 Overview** | [Findings](docs/findings.md) | [How it works](docs/how-it-works.md) | [Skills](docs/skills.md) | [Technical details](docs/TECHNICAL.md) | [▶ Live dashboard](https://public.tableau.com/views/SanDiegoFreewayDelayWheretoActFirst/WhereshouldSanDiegoactfirsttocutfreewaydelay?Year=2025) |
|:---:|:---:|:---:|:---:|:---:|:---:|

I turned **133 million freeway sensor readings** into a recommendation: which ten locations to fix first, when, and what it would be worth.

**Ezer Patlan** · San Diego State University capstone · [LinkedIn](https://www.linkedin.com/in/ezer-patlan/)

[![Tableau dashboard: map, corridor ranking, value of each fix, and delay by day and hour](tableau/screenshots/decision-dashboard.png)](https://public.tableau.com/views/SanDiegoFreewayDelayWheretoActFirst/WhereshouldSanDiegoactfirsttocutfreewaydelay?Year=2025)

### [▶ Try the live dashboard](https://public.tableau.com/views/SanDiegoFreewayDelayWheretoActFirst/WhereshouldSanDiegoactfirsttocutfreewaydelay?Year=2025)

Click a freeway to filter it. Move the sliders to test your own plan.

| Where | When | Worth |
|:---:|:---:|:---:|
| **10 locations**<br/>2% of stations, 13% of delay | **Weekdays, 2 to 7 PM**<br/>60% of delay | **$5.8 million a year**<br/>if delay there falls 10% |

*2025 data. See [how these were calculated](docs/findings.md#how-the-numbers-were-calculated).*

**Built with:** Snowflake · SQL · Airflow · dbt · Python · Tableau

<sub>For academic use. Data © Caltrans, subject to the [PeMS terms of use](https://pems.dot.ca.gov).</sub>
