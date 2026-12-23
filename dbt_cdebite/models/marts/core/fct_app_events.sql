-- Largest table: incremental MERGE on event_id with a 3-day lookback on _loaded_at,
-- matching the extractor's late-partition lookback.
{{ config(materialized='incremental', unique_key='event_id',
          incremental_strategy='merge', on_schema_change='sync_all_columns') }}

select
    event_id,
    session_id,
    user_id,
    order_id,
    restaurant_id,
    event_name,
    event_at,
    to_date(convert_timezone('UTC', '{{ var("local_timezone") }}', event_at)) as event_date,
    promo_code,
    device_platform,
    app_version,
    city,
    event_properties,
    is_late_partition,
    _loaded_at
from {{ ref('stg_app_events') }}
{% if is_incremental() %}
    where _loaded_at > (select dateadd('day', -3, max(_loaded_at)) from {{ this }})
{% endif %}
