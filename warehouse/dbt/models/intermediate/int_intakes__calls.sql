-- Grain: one row per intake: its calls of the model and of tools, counted and
-- summed from the calls themselves.
with models as (
    select
        intake_key,
        cast(count(*) as bigint) as model_calls,
        cast(sum(input_tokens) as bigint) as input_tokens,
        cast(sum(output_tokens) as bigint) as output_tokens,
        sum(cost_usd) as cost_usd,
        cast(sum(ms) as bigint) as model_ms
    from {{ ref('stg_evaluations__model_calls') }}
    group by intake_key
),

tools as (
    select
        intake_key,
        cast(count(*) as bigint) as tool_calls,
        cast(sum(case when searched_name is not null then 1 else 0 end) as bigint) as searches,
        cast(sum(case when not ok then 1 else 0 end) as bigint) as refused_or_failed,
        cast(sum(ms) as bigint) as tool_ms
    from {{ ref('stg_evaluations__tool_calls') }}
    group by intake_key
)

select
    i.intake_key,
    coalesce(m.model_calls, 0) as model_calls,
    coalesce(m.input_tokens, 0) as input_tokens,
    coalesce(m.output_tokens, 0) as output_tokens,
    coalesce(m.cost_usd, 0) as cost_usd,
    coalesce(m.model_ms, 0) as model_ms,
    coalesce(t.tool_calls, 0) as tool_calls,
    coalesce(t.searches, 0) as searches,
    coalesce(t.refused_or_failed, 0) as refused_or_failed,
    coalesce(t.tool_ms, 0) as tool_ms
from {{ ref('stg_evaluations__intakes') }} as i
left join models as m on m.intake_key = i.intake_key
left join tools as t on t.intake_key = i.intake_key
