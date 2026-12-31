-- Grain: one row per firm record a scenario's findings must include.
select
    scenario_id,
    position,
    record_kind,
    name as record_name
from {{ source('evaluations', 'planted_records') }}
