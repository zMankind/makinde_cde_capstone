-- One row per delivered order: stage timings + GPS trip metrics.
select
    t.order_id,
    t.courier_id,
    t.restaurant_id,
    t.city,
    t.order_date,
    t.order_hour,
    t.order_day_of_week,
    t.is_peak,
    t.accept_mins,
    t.kitchen_mins,
    t.prep_mins,
    t.expected_prep_mins,
    t.prep_overrun_mins,
    t.transit_mins,
    t.total_mins,
    t.is_late,
    t.is_slow_prep,
    t.is_slow_transit,
    t.courier_on_shift,
    g.distance_km,
    g.avg_speed_kmh,
    g.ping_count,
    g.avg_accuracy_m
from {{ ref('int_order_timings') }} t
left join {{ ref('int_courier_trips') }} g
    on g.order_id = t.order_id and g.courier_id = t.courier_id
where t.is_delivered
