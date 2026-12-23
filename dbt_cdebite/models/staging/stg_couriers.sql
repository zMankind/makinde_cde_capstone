select
    courier_id,
    trim(full_name)                    as full_name,
    {{ clean_phone('phone_number') }}  as phone_number,
    phone_number                       as phone_raw,
    initcap(trim(city))                as city,
    lower(trim(vehicle_type))          as vehicle_type,
    {{ to_utc('created_at') }}         as created_at,
    _loaded_at
from {{ source('raw', 'postgres_couriers') }}
{{ latest_per_key('courier_id') }}
