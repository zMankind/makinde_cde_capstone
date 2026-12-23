-- Promo codes upper-cased: 'vip25' and 'VIP25' are the same promo.
select
    order_id,
    user_id,
    restaurant_id,
    courier_id,
    nullif(upper(trim(promo_code)), '')  as promo_code,
    lower(trim(order_status))            as order_status,
    subtotal_amount,
    delivery_fee,
    discount_amount,
    total_amount,
    delivery_latitude,
    delivery_longitude,
    {{ to_utc('placed_at') }}            as placed_at,
    {{ to_utc('preparing_at') }}         as preparing_at,
    {{ to_utc('picked_up_at') }}         as picked_up_at,
    {{ to_utc('delivered_at') }}         as delivered_at,
    {{ to_utc('cancelled_at') }}         as cancelled_at,
    {{ to_utc('updated_at') }}           as updated_at,
    _loaded_at
from {{ source('raw', 'postgres_orders') }}
{{ latest_per_key('order_id') }}
