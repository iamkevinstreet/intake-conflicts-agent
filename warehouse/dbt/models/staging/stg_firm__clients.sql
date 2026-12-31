-- Grain: one row per client of the made-up firm.
select
    client_id,
    name,
    {{ plain_name('name') }} as plain_name,
    status,
    cast(loaded_at as timestamp) as loaded_at
from {{ source('firm', 'clients') }}
