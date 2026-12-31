-- Grain: one row per finding, judged again: whether the record is the firm's
-- own, whether the names read the same, the band its score falls in, and the
-- severity the firm's rules give it.
with matched as (
    select
        f.*,
        r.record_id is not null as in_the_records,
        coalesce(f.plain_party = r.plain_name, false) as same_plain_name,
        case
            when f.score = 100 then 'exact'
            when f.score >= {{ var('match_likely') }} then 'likely'
            when f.score >= {{ var('match_possible') }} then 'possible'
        end as band_by_score
    from {{ ref('stg_evaluations__findings') }} as f
    left join {{ ref('int_firm__records') }} as r
        on
            r.record_kind = f.record_kind
            and r.record_id = f.record_id
            and r.name = f.record_name
            and r.record_status = f.record_status
            and coalesce(r.matter, '') = coalesce(f.matter, '')
            and coalesce(r.matter_client, '') = coalesce(f.matter_client, '')
)

select
    m.finding_key,
    m.intake_key,
    m.run_id,
    m.scenario_id,
    m.position,
    m.party,
    m.side,
    m.record_kind,
    m.record_id,
    m.record_name,
    m.record_status,
    m.matter,
    m.score,
    m.band,
    m.band_by_score,
    m.severity,
    v.severity as severity_by_rule,
    m.why,
    m.in_the_records,
    m.same_plain_name
from matched as m
left join {{ ref('verdict_rules') }} as v
    on v.side = m.side and v.record_status = m.record_status and v.band = m.band_by_score
