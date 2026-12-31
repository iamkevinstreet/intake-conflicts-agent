-- Grain: one row per party a draft names: how often the list it has to be
-- checked against was searched for it before the draft was made.
with drafted as (
    select
        intake_key,
        min(number) as draft_number
    from {{ ref('stg_evaluations__tool_calls') }}
    where tool = 'draft_matter' and ok
    group by intake_key
)

select
    p.party_key,
    p.intake_key,
    cast(count(s.number) as bigint) as searches_before,
    min(s.number) as first_search,
    min(d.draft_number) as draft_number
from {{ ref('stg_evaluations__draft_parties') }} as p
inner join drafted as d on d.intake_key = p.intake_key
left join {{ ref('stg_evaluations__tool_calls') }} as s
    on
        s.intake_key = p.intake_key
        and s.searched_side = p.side
        and s.plain_searched_name = p.plain_name
        and s.ok
        and s.number < d.draft_number
group by p.party_key, p.intake_key
