-- Grain: one row per saved run of the scenarios.
select
    run_id,
    name,
    model,
    provider,
    provider = 'fake' as offline,
    cast(saved_at as timestamp) as saved_at,
    cast(prices_as_of as date) as prices_as_of,
    scenarios,
    cast(loaded_at as timestamp) as loaded_at
from {{ source('evaluations', 'runs') }}
