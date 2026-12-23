-- Blind spot 2: where delivery time goes (prep vs transit vs shift gaps vs peak congestion).
select
    order_date,
    city,
    order_hour,
    is_peak,
    count(*)                                   as delivered_orders,
    count_if(is_late)                          as late_orders,
    round(count_if(is_late) / count(*) * 100, 1) as pct_late,
    round(avg(prep_mins), 1)                   as avg_prep_mins,
    round(avg(transit_mins), 1)                as avg_transit_mins,
    round(avg(total_mins), 1)                  as avg_total_mins,
    count_if(is_late and is_slow_prep)         as late_with_slow_prep,
    count_if(is_late and is_slow_transit)      as late_with_slow_transit,
    count_if(is_late and not courier_on_shift) as late_with_courier_off_shift,
    count_if(not courier_on_shift)             as orders_courier_off_shift,
    round(avg(distance_km), 2)                 as avg_distance_km
from {{ ref('fct_delivery_performance') }}
group by all
