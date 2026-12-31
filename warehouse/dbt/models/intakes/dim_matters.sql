-- Grain: one row per matter of the made-up firm.
select
    matter_id,
    number,
    client_id,
    kind,
    status
from {{ ref('stg_firm__matters') }}
