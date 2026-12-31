-- Grain: one row per party the agent's draft names, by side.
select
    {{ surrogate_key(['run_id', 'scenario_id', 'side', 'position']) }} as party_key,
    {{ surrogate_key(['run_id', 'scenario_id']) }} as intake_key,
    run_id,
    scenario_id,
    side,
    position,
    name,
    {{ plain_name('name') }} as plain_name
from {{ source('evaluations', 'draft_parties') }}
