-- Every result the README states is what the mart comes to, to the places it
-- is stated with. A stated result the mart does not have fails too.
select
    s.run_id,
    s.metric,
    s.stated,
    r.rebuilt
from {{ ref('stated_results') }} as s
left join {{ ref('rpt_run_results') }} as r on r.run_id = s.run_id and r.metric = s.metric
where r.rebuilt is null or abs(r.rebuilt - s.stated) > 0.5 * pow(10, -s.places) + 1e-9
