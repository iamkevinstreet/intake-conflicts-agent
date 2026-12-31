-- Grain: one row per intake: how many records its scenario plants, and how
-- many of them its findings include.
select
    i.intake_key,
    cast(count(p.position) as bigint) as planted,
    cast(count(distinct case when f.finding_key is not null then p.position end) as bigint) as found
from {{ ref('stg_evaluations__intakes') }} as i
left join {{ ref('stg_evaluations__planted_records') }} as p on p.scenario_id = i.scenario_id
left join {{ ref('stg_evaluations__findings') }} as f
    on
        f.intake_key = i.intake_key
        and f.record_kind = p.record_kind
        and f.record_name = p.record_name
group by i.intake_key
