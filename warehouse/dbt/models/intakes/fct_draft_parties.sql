-- Grain: one row per party a draft names, with the searches made for it before
-- the draft and the records they matched.
with matched as (
    select
        intake_key,
        party,
        side,
        cast(count(*) as bigint) as findings
    from {{ ref('stg_evaluations__findings') }}
    group by intake_key, party, side
)

select
    p.party_key,
    p.intake_key,
    p.run_id,
    p.scenario_id,
    p.side,
    p.name,
    s.searches_before,
    s.first_search,
    s.draft_number,
    coalesce(m.findings, 0) as findings
from {{ ref('stg_evaluations__draft_parties') }} as p
inner join {{ ref('int_draft_parties__searches') }} as s on s.party_key = p.party_key
left join matched as m
    on m.intake_key = p.intake_key and m.party = p.name and m.side = p.side
