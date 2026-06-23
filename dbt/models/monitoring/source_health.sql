-- One row per monitored source: everything the FlowSentinel runner evaluates.
-- Joins freshness + volume baseline + per-source SLA config + the latest dbt
-- test summary (uploaded from run_results.json by the dbt CI step).

with sla as (
    select source, warn_after_min, error_after_min
    from {{ source('meta', 'source_sla') }}
),

fresh as (select * from {{ ref('source_freshness') }}),
vol   as (select * from {{ ref('load_volume') }}),

tests as (
    select
        source,
        countif(status = 'pass') as dbt_passed,
        countif(status = 'fail') as dbt_failed
    from {{ source('meta', 'dbt_test_summary') }}
    group by source
)

select
    f.source,
    f.age_minutes,
    v.rows_last_load,
    v.baseline_mean,
    v.baseline_std,
    coalesce(s.warn_after_min, 60)  as warn_after_min,
    coalesce(s.error_after_min, 120) as error_after_min,
    coalesce(t.dbt_passed, 0) as dbt_passed,
    coalesce(t.dbt_failed, 0) as dbt_failed
from fresh f
left join vol   v using (source)
left join sla   s using (source)
left join tests t using (source)
