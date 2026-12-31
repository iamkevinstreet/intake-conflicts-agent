-- The verdict each run published for its checks, and the one it showed the
-- approver, are those the rules come to.
select
    i.intake_key,
    i.run_id,
    i.scenario_id,
    i.checks_verdict,
    v.checks_verdict as checks_by_rule,
    i.verdict,
    v.verdict as verdict_by_rule
from {{ ref('stg_evaluations__intakes') }} as i
full outer join {{ ref('int_intakes__verdicts') }} as v on v.intake_key = i.intake_key
where
    coalesce(i.checks_verdict, '') != coalesce(v.checks_verdict, '')
    or coalesce(i.verdict, '') != coalesce(v.verdict, '')
