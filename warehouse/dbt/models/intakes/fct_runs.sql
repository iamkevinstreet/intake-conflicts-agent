-- Grain: one row per saved run, with how many intakes ended as expected and
-- what they took.
with intakes as (
    select
        run_id,
        cast(count(*) as bigint) as intakes,
        cast(sum(case when ended_as_expected then 1 else 0 end) as bigint) as ended_as_expected,
        cast(sum(findings) as bigint) as findings,
        cast(sum(model_calls) as bigint) as model_calls,
        cast(sum(tool_calls) as bigint) as tool_calls,
        cast(sum(input_tokens + output_tokens) as bigint) as tokens,
        sum(cost_usd) as cost_usd
    from {{ ref('fct_intakes') }}
    group by run_id
)

select
    r.run_id,
    r.name,
    r.model,
    r.provider,
    r.offline,
    r.saved_at,
    r.prices_as_of,
    i.intakes,
    i.ended_as_expected,
    i.findings,
    i.model_calls,
    i.tool_calls,
    i.tokens,
    i.cost_usd
from {{ ref('stg_evaluations__runs') }} as r
inner join intakes as i on i.run_id = r.run_id
