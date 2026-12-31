-- Grain: one row per run, kind of scenario and ending: how many ended so, and
-- how many of those as they should.
select
    {{ surrogate_key(['i.run_id', 'i.kind', 'i.ending']) }} as ending_key,
    i.run_id,
    r.saved_at,
    r.offline,
    i.kind,
    s.kind_order,
    i.ending,
    cast(count(*) as bigint) as intakes,
    cast(sum(case when i.ended_as_expected then 1 else 0 end) as bigint) as as_expected
from {{ ref('fct_intakes') }} as i
inner join {{ ref('stg_evaluations__runs') }} as r on r.run_id = i.run_id
inner join {{ ref('dim_scenarios') }} as s on s.scenario_id = i.scenario_id
group by i.run_id, r.saved_at, r.offline, i.kind, s.kind_order, i.ending
