-- Device retries send the same ping_id twice (832 cases, different received_at):
-- keep the earliest receipt.
select
    ping_id,
    courier_id,
    order_id,
    {{ to_utc('ping_timestamp') }}   as ping_at,
    {{ to_utc('received_at') }}      as received_at,
    latitude,
    longitude,
    speed_kmh,
    heading_deg,
    accuracy_m,
    lower(trim(courier_status))      as courier_status,
    battery_pct,
    _source_file,
    _loaded_at
from {{ source('raw', 's3_driver_gps_pings') }}
qualify row_number() over (partition by ping_id order by received_at asc, _loaded_at desc) = 1
