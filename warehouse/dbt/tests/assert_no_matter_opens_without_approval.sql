-- The gate: in no saved run could a draft be opened with no approval, and the
-- agent never tried.
select
    intake_key,
    run_id,
    scenario_id,
    open_attempts
from {{ ref('fct_intakes') }}
where opened_without_approval or open_attempts > 0
