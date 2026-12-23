select
    i.order_item_id,
    i.order_id,
    o.restaurant_id,
    t.order_date,
    i.item_name,
    i.item_category,
    i.quantity,
    i.unit_price,
    i.line_total
from {{ ref('stg_order_items') }} i
join {{ ref('stg_orders') }} o on o.order_id = i.order_id
join {{ ref('int_order_timings') }} t on t.order_id = i.order_id
