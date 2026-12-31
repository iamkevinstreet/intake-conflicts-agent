-- Grain: one row per intake: how many parties its email names, and how many of
-- them its draft does, whichever way round a person's name is written.
with drafted as (
    select distinct
        intake_key,
        {{ sorted_words('plain_name') }} as words
    from {{ ref('stg_evaluations__draft_parties') }}
)

select
    i.intake_key,
    cast(count(p.position) as bigint) as parties,
    cast(sum(case when d.words is not null then 1 else 0 end) as bigint) as named
from {{ ref('stg_evaluations__intakes') }} as i
left join {{ ref('stg_evaluations__scenario_parties') }} as p on p.scenario_id = i.scenario_id
left join drafted as d
    on d.intake_key = i.intake_key and d.words = {{ sorted_words('p.plain_name') }}
group by i.intake_key
