-- Grain: one row per client of the made-up firm, with its matters counted.
with counted as (
    select
        client_id,
        cast(count(*) as bigint) as matters,
        cast(sum(case when status = 'open' then 1 else 0 end) as bigint) as open_matters
    from {{ ref('stg_firm__matters') }}
    group by client_id
)

select
    c.client_id,
    c.name,
    c.plain_name,
    c.status,
    coalesce(m.matters, 0) as matters,
    coalesce(m.open_matters, 0) as open_matters
from {{ ref('stg_firm__clients') }} as c
left join counted as m on m.client_id = c.client_id
