-- One row per order: where the delivery time went (blind spot 2).
-- placed -> preparing (restaurant accepts) -> picked_up (kitchen done) -> delivered.
with orders as (
    select * from {{ ref('stg_orders') }}
),

restaurants as (
    select
        restaurant_id,
        city,
        avg_prep_time_mins
    from {{ ref('stg_restaurants') }}
),

shifts as (
    select
        courier_id,
        shift_start_at,
        shift_end_at
    from {{ ref('stg_courier_shifts') }}
),

-- Was the assigned courier on a recorded shift when the order was placed?
-- (exists-style join: an order counts once even if shifts overlap)
on_shift as (
    select distinct o.order_id
    from orders o
    join shifts s
        on
            s.courier_id = o.courier_id
            and o.placed_at between s.shift_start_at and s.shift_end_at
),

timed as (
    select
        o.order_id,
        o.user_id,
        o.restaurant_id,
        o.courier_id,
        r.city,
        o.order_status,
        o.placed_at,
        o.preparing_at,
        o.picked_up_at,
        o.delivered_at,
        o.cancelled_at,
        convert_timezone('UTC', '{{ var("local_timezone") }}', o.placed_at) as placed_at_local,
        datediff('second', o.placed_at,    o.preparing_at) / 60.0 as accept_mins,
        datediff('second', o.preparing_at, o.picked_up_at) / 60.0 as kitchen_mins,
        datediff('second', o.placed_at,    o.picked_up_at) / 60.0 as prep_mins,
        datediff('second', o.picked_up_at, o.delivered_at) / 60.0 as transit_mins,
        datediff('second', o.placed_at,    o.delivered_at) / 60.0 as total_mins,
        r.avg_prep_time_mins                                       as expected_prep_mins,
        os.order_id is not null                                    as courier_on_shift
    from orders o
    left join restaurants r on r.restaurant_id = o.restaurant_id
    left join on_shift   os on os.order_id    = o.order_id
)

select
    *,
    to_date(placed_at_local)                                     as order_date,
    hour(placed_at_local)                                        as order_hour,
    dayname(placed_at_local)                                     as order_day_of_week,
    hour(placed_at_local) in ({{ var('peak_hours') | join(', ') }}) as is_peak,
    prep_mins - expected_prep_mins                               as prep_overrun_mins,
    order_status = 'delivered'                                   as is_delivered,
    case
        when order_status = 'delivered'
            then total_mins > {{ var('late_threshold_mins') }}
    end   as is_late,
    prep_mins - expected_prep_mins > {{ var('slow_prep_buffer_mins') }} as is_slow_prep,
    transit_mins > {{ var('slow_transit_mins') }}                as is_slow_transit
from timed
