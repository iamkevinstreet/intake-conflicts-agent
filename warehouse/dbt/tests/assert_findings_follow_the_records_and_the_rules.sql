-- Every finding is a record the firm holds, under the id, the name and the
-- status the finding gives; its band is its score's, its severity the rules';
-- and names are called exact when, and only when, they read the same.
select
    finding_key,
    run_id,
    scenario_id,
    party,
    record_name,
    band,
    severity
from {{ ref('fct_findings') }}
where
    not in_the_records
    or band != band_by_score
    or severity_by_rule is null
    or severity != severity_by_rule
    or same_plain_name != (band = 'exact')
