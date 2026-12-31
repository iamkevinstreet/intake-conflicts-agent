-- Grain: one row per call of a tool in an intake. A search of the clients is
-- for a party on the other side, one of the adverse parties for the client.
select
    {{ surrogate_key(['run_id', 'scenario_id']) }} as intake_key,
    run_id,
    scenario_id,
    number,
    step,
    tool,
    case tool
        when 'search_clients' then 'adverse'
        when 'search_adverse_parties' then 'client'
    end as searched_side,
    searched_name,
    {{ plain_name('searched_name') }} as plain_searched_name,
    ok,
    nullif(error, '') as error,
    ms,
    cast(called_at as timestamp) as called_at
from {{ source('evaluations', 'tool_calls') }}
