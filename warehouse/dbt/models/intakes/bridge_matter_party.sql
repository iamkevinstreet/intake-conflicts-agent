-- Grain: one row per matter and party on the other side of it, with the client
-- whose name reads the same, if there is one: the firm would be on both sides.
with clients as (
    select
        plain_name,
        min(client_id) as client_id
    from {{ ref('stg_firm__clients') }}
    group by plain_name
)

select
    p.party_id,
    p.matter_id,
    p.name,
    p.plain_name,
    c.client_id as same_name_client_id
from {{ ref('stg_firm__adverse_parties') }} as p
left join clients as c on c.plain_name = p.plain_name
