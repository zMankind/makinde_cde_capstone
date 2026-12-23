select
    order_item_id,
    order_id,
    trim(item_name)              as item_name,
    trim(item_category)          as item_category,
    quantity,
    unit_price,
    line_total,
    {{ to_utc('created_at') }}   as created_at,
    _loaded_at
from {{ source('raw', 'postgres_order_items') }}
{{ latest_per_key('order_item_id') }}
