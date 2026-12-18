{#
  First day an incremental run should reprocess.

  A plain "newer than max(date)" filter silently skips late-arriving hours and
  older years loaded after newer ones. The models merge on their unique key, so
  reprocessing a window is safe and idempotent.

    default run    trailing `lookback_days` (dbt_project.yml)
    backfill       dbt build --vars '{backfill_start_date: "2018-01-01"}'

  max_loaded_date: SQL returning the latest date already in the target.
#}
{% macro incremental_window_start(max_loaded_date) %}
    {%- if var('backfill_start_date', none) -%}
        to_date('{{ var("backfill_start_date") }}')
    {%- else -%}
        dateadd(day, -{{ var('lookback_days') }}, ({{ max_loaded_date }}))
    {%- endif -%}
{% endmacro %}
