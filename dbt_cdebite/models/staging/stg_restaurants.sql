select
    restaurant_id,
    trim(restaurant_name)       as restaurant_name,
    trim(cuisine_type)          as cuisine_type,
    initcap(trim(city))         as city,
    trim(street_address)        as street_address,
    latitude,
    longitude,
    avg_prep_time_mins,
    is_active,
    {{ to_utc('created_at') }}  as created_at,
    {{ to_utc('updated_at') }}  as updated_at,
    _loaded_at
from {{ source('raw', 'postgres_restaurants') }}
{{ latest_per_key('restaurant_id') }}
