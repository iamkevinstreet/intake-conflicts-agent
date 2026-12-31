-- Grain: one row per intake with a draft: the verdict of the firm's rules on
-- its findings, clear when there is none, and the stricter of that and the
-- agent's, which is what the approver should see.
with by_rule as (
    select
        intake_key,
        max({{ strictness('severity_by_rule') }}) as strictest
    from {{ ref('int_findings__judged') }}
    group by intake_key
)

select
    i.intake_key,
    {{ verdict_of('coalesce(r.strictest, 0)') }} as checks_verdict,
    {{ verdict_of('greatest(coalesce(r.strictest, 0), ' ~ strictness('i.agent_verdict') ~ ')') }}
        as verdict
from {{ ref('stg_evaluations__intakes') }} as i
left join by_rule as r on r.intake_key = i.intake_key
where i.draft_id is not null
