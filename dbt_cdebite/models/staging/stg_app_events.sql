-- Same event can be read on several runs (3-day lookback): keep the earliest
-- ingested copy. Event date comes from event_timestamp, not the partition
-- (29% of events land in the next day's partition).
select
    event_id,
    session_id,
    user_id,
    order_id,
    restaurant_id,
    lower(trim(event_name))               as event_name,
    {{ to_utc('event_timestamp') }}       as event_at,
    to_date({{ to_utc('event_timestamp') }}) as event_date,
    {{ to_utc('ingested_at') }}           as ingested_at,
    datediff(
        'day', date_from_parts(year::int, month::int, day::int),
        to_date({{ to_utc('event_timestamp') }})) <> 0
        as is_late_partition,
    nullif(upper(trim(promo_code)), '')   as promo_code,
    lower(trim(device_platform))          as device_platform,
    trim(app_version)                     as app_version,
    initcap(trim(city))                   as city,
    try_parse_json(event_properties)      as event_properties,
    _source_file,
    _loaded_at
from {{ source('raw', 's3_app_events') }}
qualify row_number() over (partition by event_id order by ingested_at asc, _loaded_at desc) = 1
