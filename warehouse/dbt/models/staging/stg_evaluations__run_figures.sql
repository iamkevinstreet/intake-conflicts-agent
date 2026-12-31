-- Grain: one row per run and figure of its summary, as the run published it.
select
    run_id,
    metric,
    value as published
from {{ source('evaluations', 'run_figures') }}
