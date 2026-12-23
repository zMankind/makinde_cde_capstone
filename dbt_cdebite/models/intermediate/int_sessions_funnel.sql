-- One row per app session: how far the user got in the funnel (blind spot 3).
-- Steps: app_opened -> restaurant_viewed -> item_added -> checkout_started -> order_placed
with events as (
    select * from {{ ref('stg_app_events') }}
)

select
    session_id,
    max(user_id)                                         as user_id,
    max(city)                                            as city,
    max(device_platform)                                 as device_platform,
    max(app_version)                                     as app_version,
    max(promo_code)                                      as promo_code,
    max(iff(event_name = 'order_placed', order_id, null)) as order_id,
    min(event_at)                                        as session_start_at,
    max(event_at)                                        as session_end_at,
    to_date(convert_timezone('UTC', '{{ var("local_timezone") }}', min(event_at))) as session_date,
    datediff('second', min(event_at), max(event_at)) / 60.0 as session_mins,
    count(*)                                             as event_count,
    count_if(is_late_partition)                          as late_partition_events,
    boolor_agg(event_name = 'app_opened')                as reached_app_opened,
    boolor_agg(event_name = 'restaurant_viewed')         as reached_restaurant_viewed,
    boolor_agg(event_name = 'item_added')                as reached_item_added,
    boolor_agg(event_name = 'checkout_started')          as reached_checkout_started,
    boolor_agg(event_name = 'order_placed')              as reached_order_placed
from events
group by session_id
