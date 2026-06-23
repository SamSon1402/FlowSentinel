-- Latest load size vs a trailing-28-day baseline per source. The baseline mean
-- and std feed the runner's one-sided z-score volume check.

with daily as (
    select
        source_table as source,
        date(loaded_at) as load_date,
        sum(row_count) as rows
    from {{ source('meta', 'load_audit') }}
    group by 1, 2
),

baseline as (
    select
        source,
        avg(rows)        as baseline_mean,
        stddev_samp(rows) as baseline_std
    from daily
    where load_date between date_sub(current_date(), interval 28 day)
                        and date_sub(current_date(), interval 1 day)
    group by source
),

latest as (
    select source, rows as rows_last_load
    from daily
    qualify row_number() over (partition by source order by load_date desc) = 1
)

select
    l.source,
    l.rows_last_load,
    coalesce(b.baseline_mean, l.rows_last_load) as baseline_mean,
    coalesce(b.baseline_std, 0)                 as baseline_std
from latest l
left join baseline b using (source)
