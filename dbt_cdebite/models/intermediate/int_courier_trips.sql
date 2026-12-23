-- One row per (order, courier) trip built from GPS pings: distance, speed, GPS quality.
-- Distance = sum of straight-line (haversine) hops between consecutive pings.
with pings as (
    select
        *,
        lag(latitude)  over (partition by order_id, courier_id order by ping_at) as prev_lat,
        lag(longitude) over (partition by order_id, courier_id order by ping_at) as prev_lon
    from {{ ref('stg_gps_pings') }}
    where order_id is not null
)

select
    order_id,
    courier_id,
    count(*)                                              as ping_count,
    min(ping_at)                                          as first_ping_at,
    max(ping_at)                                          as last_ping_at,
    datediff('second', min(ping_at), max(ping_at)) / 60.0 as tracked_mins,
    round(sum(iff(
        prev_lat is null, 0,
        haversine(prev_lat, prev_lon, latitude, longitude)
    )), 3) as distance_km,
    round(avg(speed_kmh), 1)                              as avg_speed_kmh,
    round(max(speed_kmh), 1)                              as max_speed_kmh,
    round(avg(accuracy_m), 1)                             as avg_accuracy_m,
    min(battery_pct)                                      as min_battery_pct,
    max(datediff('second', ping_at, received_at))         as max_ping_lag_secs
from pings
group by order_id, courier_id
