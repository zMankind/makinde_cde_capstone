with spine as (
    {{ dbt_utils.date_spine(datepart="day",
                            start_date="cast('2026-01-01' as date)",
                            end_date="cast('2028-01-01' as date)") }}
)

select
    cast(date_day as date)               as date_day,
    year(date_day)                       as year,
    month(date_day)                      as month,
    monthname(date_day)                  as month_name,
    day(date_day)                        as day_of_month,
    dayofweekiso(date_day)               as day_of_week,
    dayname(date_day)                    as day_name,
    dayofweekiso(date_day) in (6, 7)     as is_weekend,
    weekiso(date_day)                    as iso_week
from spine
