-- Grain: one row per run and tool: how often it was called, how often it was
-- refused or failed, and how long it took.
select
    {{ surrogate_key(['t.run_id', 't.tool']) }} as use_key,
    t.run_id,
    r.saved_at,
    r.offline,
    t.tool,
    cast(count(*) as bigint) as calls,
    cast(count(distinct t.intake_key) as bigint) as intakes,
    cast(sum(case when not t.ok then 1 else 0 end) as bigint) as refused_or_failed,
    cast(sum(t.ms) as bigint) as ms
from {{ ref('fct_tool_calls') }} as t
inner join {{ ref('stg_evaluations__runs') }} as r on r.run_id = t.run_id
group by t.run_id, r.saved_at, r.offline, t.tool
