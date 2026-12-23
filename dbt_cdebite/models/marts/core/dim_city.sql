with cities as (
    select city from {{ ref('stg_restaurants') }}
    union distinct
    select city from {{ ref('stg_users') }}
    union distinct
    select city from {{ ref('stg_couriers') }}
)

select
    city,
    'Portugal' as country
from cities
where city is not null
