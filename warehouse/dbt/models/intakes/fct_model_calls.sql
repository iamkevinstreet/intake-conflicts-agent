-- Grain: one row per call of the model, in the order the intake made them.
select
    {{ surrogate_key(['intake_key', 'step']) }} as call_key,
    intake_key,
    run_id,
    scenario_id,
    step,
    input_tokens,
    output_tokens,
    cost_usd,
    ms,
    stop_reason
from {{ ref('stg_evaluations__model_calls') }}
