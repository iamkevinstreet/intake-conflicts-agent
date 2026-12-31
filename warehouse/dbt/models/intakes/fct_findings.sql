-- Grain: one row per finding, with what the firm's own records and rules say
-- of it.
select
    finding_key,
    intake_key,
    run_id,
    scenario_id,
    party,
    side,
    record_kind,
    record_id,
    record_name,
    record_status,
    matter,
    score,
    band,
    band_by_score,
    severity,
    severity_by_rule,
    why,
    in_the_records,
    same_plain_name
from {{ ref('int_findings__judged') }}
