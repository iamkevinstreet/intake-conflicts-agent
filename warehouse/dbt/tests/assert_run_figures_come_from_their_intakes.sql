-- Every figure of a run's summary is what its intakes come to, within the
-- rounding it was published with: a cost to six places, the rest to three.
select
    run_id,
    metric,
    published,
    rebuilt
from {{ ref('rpt_run_results') }}
where
    rebuilt is null
    or abs(published - rebuilt) > 1e-9
        + case when metric in ('mean_cost_usd', 'total_cost_usd') then 0.0000005 else 0.0005 end
