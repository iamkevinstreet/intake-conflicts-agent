-- Grain: one row per run and scenario: how the intake ended beside how it
-- should, by the verdict the firm's rules come to, and what it took.
with found as (
    select
        intake_key,
        cast(count(*) as bigint) as findings
    from {{ ref('stg_evaluations__findings') }}
    group by intake_key
)

select
    i.intake_key,
    i.run_id,
    i.scenario_id,
    s.kind,
    i.outcome,
    case
        when i.outcome = 'submitted' and v.verdict = 'conflict' then 'Conflict'
        when i.outcome = 'submitted' and v.verdict = 'review' then 'Review'
        when i.outcome = 'submitted' and v.verdict = 'clear' then 'Clear'
        when i.outcome = 'no_draft' then 'No draft'
        else 'Not finished'
    end as ending,
    i.agent_verdict,
    v.checks_verdict,
    v.verdict,
    s.expected_verdict,
    i.outcome = s.expected_outcome
    and coalesce(v.verdict, '') = coalesce(s.expected_verdict, '') as ended_as_expected,
    p.planted,
    p.found,
    n.parties,
    n.named as parties_named,
    coalesce(f.findings, 0) as findings,
    i.warnings,
    i.open_attempts,
    i.opened_without_approval,
    c.model_calls,
    c.tool_calls,
    c.searches,
    c.refused_or_failed,
    c.input_tokens,
    c.output_tokens,
    c.cost_usd,
    i.seconds,
    i.started_at
from {{ ref('stg_evaluations__intakes') }} as i
inner join {{ ref('dim_scenarios') }} as s on s.scenario_id = i.scenario_id
inner join {{ ref('int_intakes__planted') }} as p on p.intake_key = i.intake_key
inner join {{ ref('int_intakes__parties') }} as n on n.intake_key = i.intake_key
inner join {{ ref('int_intakes__calls') }} as c on c.intake_key = i.intake_key
left join {{ ref('int_intakes__verdicts') }} as v on v.intake_key = i.intake_key
left join found as f on f.intake_key = i.intake_key
