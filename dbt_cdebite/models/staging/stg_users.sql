-- One row per user (latest load). Emails lower/trimmed; phones digits-only (original kept).
select
    user_id,
    trim(full_name)                    as full_name,
    lower(trim(email))                 as email,
    {{ clean_phone('phone_number') }}  as phone_number,
    phone_number                       as phone_raw,
    initcap(trim(city))                as city,
    lower(trim(account_status))        as account_status,
    {{ to_utc('signup_at') }}          as signup_at,
    {{ to_utc('updated_at') }}         as updated_at,
    _loaded_at
from {{ source('raw', 'postgres_users') }}
{{ latest_per_key('user_id') }}
