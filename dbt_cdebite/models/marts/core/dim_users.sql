select
    u.user_id,
    u.full_name,
    u.email,
    u.phone_number,
    u.city,
    u.account_status,
    u.signup_at,
    min(o.placed_at)  as first_order_at,
    count(o.order_id) as lifetime_orders
from {{ ref('stg_users') }} u
left join {{ ref('stg_orders') }} o on o.user_id = u.user_id
group by all
