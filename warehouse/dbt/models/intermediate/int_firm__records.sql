-- Grain: one row per record a search can return: a client, or a party the firm
-- is or was against, with the status the rules read.
select
    'client' as record_kind,
    client_id as record_id,
    name,
    plain_name,
    status as record_status,
    cast(null as {{ dbt.type_string() }}) as matter,
    cast(null as {{ dbt.type_string() }}) as matter_client
from {{ ref('stg_firm__clients') }}
union all
select
    'adverse_party' as record_kind,
    p.party_id as record_id,
    p.name,
    p.plain_name,
    m.status as record_status,
    m.number as matter,
    c.name as matter_client
from {{ ref('stg_firm__adverse_parties') }} as p
inner join {{ ref('stg_firm__matters') }} as m on m.matter_id = p.matter_id
inner join {{ ref('stg_firm__clients') }} as c on c.client_id = m.client_id
