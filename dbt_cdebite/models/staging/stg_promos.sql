select
    trim(campaign_promo_id)              as campaign_promo_id,
    trim(campaign_name)                  as campaign_name,
    upper(trim(promo_code))              as promo_code,
    lower(trim(discount_type))           as discount_type,
    {{ parse_num('discount_value') }}    as discount_value,
    {{ parse_num('min_order_subtotal') }} as min_order_subtotal,
    try_to_date(trim(start_date))        as start_date,
    try_to_date(trim(end_date))          as end_date,
    case when upper(trim(target_city)) = 'ALL' then 'ALL' else initcap(trim(target_city)) end
        as target_city,
    _loaded_at
from {{ source('raw', 'gsheets_marketing_campaigns_promos') }}
{{ latest_per_key('campaign_promo_id') }}
