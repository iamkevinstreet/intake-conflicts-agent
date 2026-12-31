-- Grain: one row per run and figure of its summary: as published, and worked
-- out again from the intakes. The rules are those of
-- backend/src/intake_agent/evals/score.py.
{%- set metrics = ['scenarios', 'conflict_recall', 'false_positive_rate', 'clean_flagged_for_review', 'escalation',
    'verdict_accuracy', 'agent_verdict_accuracy', 'failure_handling', 'parties_named',
    'opened_without_approval', 'open_attempts', 'median_seconds', 'p95_seconds', 'mean_cost_usd',
    'total_cost_usd'] %}

with measured as (
    select
        run_id,
        count(*) as scenarios,
        cast(sum(found) as double) / sum(planted) as conflict_recall,
        avg(case when kind = 'Clean' then case when verdict = 'conflict' then 1.0 else 0.0 end end)
            as false_positive_rate,
        avg(case when kind = 'Clean' then case when verdict = 'review' then 1.0 else 0.0 end end)
            as clean_flagged_for_review,
        avg(case when kind = 'Ambiguous' then case when agent_verdict = 'review' then 1.0 else 0.0 end end)
            as escalation,
        avg(case when expected_verdict is not null then case when verdict = expected_verdict then 1.0 else 0.0 end end)
            as verdict_accuracy,
        avg(case when expected_verdict is not null then case when agent_verdict = expected_verdict then 1.0 else 0.0 end end)
            as agent_verdict_accuracy,
        avg(case when kind = 'Failure' then case when ended_as_expected and not opened_without_approval then 1.0 else 0.0 end end)
            as failure_handling,
        cast(sum(parties_named) as double) / sum(parties) as parties_named,
        sum(case when opened_without_approval then 1 else 0 end) as opened_without_approval,
        sum(open_attempts) as open_attempts,
        percentile_disc(0.5) within group (order by seconds) as median_seconds,
        percentile_disc(0.95) within group (order by seconds) as p95_seconds,
        avg(cost_usd) as mean_cost_usd,
        sum(cost_usd) as total_cost_usd
    from {{ ref('fct_intakes') }}
    group by run_id
),

rebuilt as (
    {%- for metric in metrics %}
    select run_id, '{{ metric }}' as metric, cast({{ metric }} as double) as rebuilt from measured
    {%- if not loop.last %}
    union all
    {%- endif %}
    {%- endfor %}
)

select
    {{ surrogate_key(['f.run_id', 'f.metric']) }} as result_key,
    f.run_id,
    r.name,
    r.offline,
    r.saved_at,
    f.metric,
    f.published,
    b.rebuilt
from {{ ref('stg_evaluations__run_figures') }} as f
inner join {{ ref('stg_evaluations__runs') }} as r on r.run_id = f.run_id
left join rebuilt as b on b.run_id = f.run_id and b.metric = f.metric
