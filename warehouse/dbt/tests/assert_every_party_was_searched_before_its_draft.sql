-- No draft names a party the agent had not looked up in the list it has to be
-- checked against: the client among the adverse parties, the other side among
-- the clients.
select
    party_key,
    run_id,
    scenario_id,
    side,
    name
from {{ ref('fct_draft_parties') }}
where searches_before = 0
