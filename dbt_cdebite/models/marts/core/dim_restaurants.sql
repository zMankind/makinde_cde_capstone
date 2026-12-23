-- Current attributes + the commission rate in force today (full history: stg_commission_contracts effective dates).
with current_contract as (
    select
        restaurant_id,
        commission_rate
    from {{ ref('stg_commission_contracts') }}
    where current_date between effective_from and effective_to
    qualify row_number() over (partition by restaurant_id order by effective_from desc) = 1
)

select
    r.restaurant_id,
    r.restaurant_name,
    r.cuisine_type,
    r.city,
    r.street_address,
    r.latitude,
    r.longitude,
    r.avg_prep_time_mins,
    r.is_active,
    c.commission_rate as current_commission_rate,
    r.created_at
from {{ ref('stg_restaurants') }} r
left join current_contract c on c.restaurant_id = r.restaurant_id
