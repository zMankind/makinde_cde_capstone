-- Blind spot 3b: where users drop off in the app funnel, by day x city x platform.
select
    session_date,
    city,
    device_platform,
    count(*)                                  as sessions,
    count_if(reached_app_opened)              as app_opened,
    count_if(reached_restaurant_viewed)       as restaurant_viewed,
    count_if(reached_item_added)              as item_added,
    count_if(reached_checkout_started)        as checkout_started,
    count_if(reached_order_placed)            as order_placed,
    round(count_if(reached_order_placed) / nullif(count(*), 0) * 100, 2) as session_conversion_pct
from {{ ref('int_sessions_funnel') }}
group by all
