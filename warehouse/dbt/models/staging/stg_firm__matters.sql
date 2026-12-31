-- Grain: one row per matter of the made-up firm.
select
    matter_id,
    number,
    client_id,
    kind,
    status,
    cast(loaded_at as timestamp) as loaded_at
from {{ source('firm', 'matters') }}
