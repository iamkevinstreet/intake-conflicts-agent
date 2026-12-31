-- Grain: one row per party the firm is, or was, against, in one matter.
select
    party_id,
    matter_id,
    name,
    {{ plain_name('name') }} as plain_name,
    cast(loaded_at as timestamp) as loaded_at
from {{ source('firm', 'adverse_parties') }}
