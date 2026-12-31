-- Every saved intake read the email its scenario still holds, by its hash.
select
    i.intake_key,
    i.run_id,
    i.scenario_id
from {{ ref('stg_evaluations__intakes') }} as i
inner join {{ ref('stg_evaluations__scenarios') }} as s on s.scenario_id = i.scenario_id
where i.email_sha256 != s.email_sha256
