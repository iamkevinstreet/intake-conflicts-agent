-- Grain: one row per party a scenario's email names, by side.
select
    scenario_id,
    side,
    position,
    name,
    {{ plain_name('name') }} as plain_name
from {{ source('evaluations', 'scenario_parties') }}
