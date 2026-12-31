-- Grain: one row per firm record a draft's parties matched.
select
    {{ surrogate_key(['run_id', 'scenario_id', 'position']) }} as finding_key,
    {{ surrogate_key(['run_id', 'scenario_id']) }} as intake_key,
    run_id,
    scenario_id,
    position,
    party,
    {{ plain_name('party') }} as plain_party,
    side,
    record_kind,
    record_id,
    record_name,
    record_status,
    matter,
    matter_client,
    score,
    band,
    severity,
    why
from {{ source('evaluations', 'findings') }}
