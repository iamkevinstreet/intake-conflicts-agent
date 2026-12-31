-- Grain: one row per scenario, with its kind and what it should come to.
with parties as (
    select
        scenario_id,
        cast(count(*) as bigint) as parties
    from {{ ref('stg_evaluations__scenario_parties') }}
    group by scenario_id
),

planted as (
    select
        scenario_id,
        cast(count(*) as bigint) as planted
    from {{ ref('stg_evaluations__planted_records') }}
    group by scenario_id
)

select
    s.scenario_id,
    s.scenario_order,
    s.title,
    k.kind,
    k.kind_order,
    s.fault,
    s.email_chars,
    coalesce(n.parties, 0) as parties,
    coalesce(p.planted, 0) as planted,
    s.expected_outcome,
    s.expected_verdict
from {{ ref('stg_evaluations__scenarios') }} as s
inner join {{ ref('scenario_kinds') }} as k on k.category = s.category
left join parties as n on n.scenario_id = s.scenario_id
left join planted as p on p.scenario_id = s.scenario_id
