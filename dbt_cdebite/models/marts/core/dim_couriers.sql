with shift_stats as (
    select
        courier_id,
        count(*)                  as shifts_worked,
        sum(shift_hours)          as shift_hours,
        avg(base_hourly_rate)     as avg_hourly_rate,
        avg(peak_bonus_per_order) as avg_peak_bonus
    from {{ ref('stg_courier_shifts') }}
    group by 1
)

select
    c.courier_id,
    c.full_name,
    c.phone_number,
    c.city,
    c.vehicle_type,
    c.created_at,
    coalesce(s.shifts_worked, 0) as shifts_worked,
    s.shift_hours,
    s.avg_hourly_rate,
    s.avg_peak_bonus
from {{ ref('stg_couriers') }} c
left join shift_stats s on s.courier_id = c.courier_id
