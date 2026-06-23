-- Minutes since each monitored source last loaded a row.
-- Driven by a thin load-audit table that every ingestion writes one row to.

with loads as (
    select
        source_table as source,
        max(loaded_at) as last_loaded_at
    from {{ source('meta', 'load_audit') }}
    group by source_table
)

select
    source,
    last_loaded_at,
    timestamp_diff(current_timestamp(), last_loaded_at, minute) as age_minutes
from loads
