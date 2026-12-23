select
    promo_code,
    campaign_promo_id,
    campaign_name,
    discount_type,
    discount_value,
    min_order_subtotal,
    start_date,
    end_date,
    target_city
from {{ ref('stg_promos') }}
