-- Grain: one row per scenario, with what it should come to.
select
    scenario_id,
    position as scenario_order,
    title,
    category,
    fault,
    email_sha256,
    email_chars,
    expected_outcome,
    expected_verdict,
    cast(loaded_at as timestamp) as loaded_at
from {{ source('evaluations', 'scenarios') }}
