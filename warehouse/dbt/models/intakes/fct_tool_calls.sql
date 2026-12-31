-- Grain: one row per call of a tool, in the order the intake made them.
select
    {{ surrogate_key(['intake_key', 'number']) }} as call_key,
    intake_key,
    run_id,
    scenario_id,
    number,
    step,
    tool,
    searched_name,
    ok,
    error,
    ms,
    called_at
from {{ ref('stg_evaluations__tool_calls') }}
