-- Grain: one row per call of the model in an intake.
select
    {{ surrogate_key(['run_id', 'scenario_id']) }} as intake_key,
    run_id,
    scenario_id,
    step,
    input_tokens,
    output_tokens,
    cost_usd,
    ms,
    stop_reason
from {{ source('evaluations', 'model_calls') }}
