select
    trim(shift_id)                          as shift_id,
    {{ clean_id('courier_id') }}            as courier_id,
    initcap(trim(city))                     as city,
    lower(trim(vehicle_type))               as vehicle_type,
    {{ parse_ts('shift_start_ts') }}        as shift_start_at,
    {{ parse_ts('shift_end_ts') }}          as shift_end_at,
    datediff('minute', {{ parse_ts('shift_start_ts') }}, {{ parse_ts('shift_end_ts') }}) / 60.0
        as shift_hours,
    {{ parse_num('base_hourly_rate') }}     as base_hourly_rate,
    {{ parse_num('peak_bonus_per_order') }} as peak_bonus_per_order,
    _loaded_at
from {{ source('raw', 'gsheets_courier_shifts_incentives') }}
{{ latest_per_key('shift_id') }}
