-- Incremental: only orders re-loaded in the last 3 days are recomputed and MERGEd on order_id.
{{ config(materialized='incremental', unique_key='order_id',
          incremental_strategy='merge', on_schema_change='sync_all_columns') }}

with changed as (
    select
        order_id,
        user_id,
        _loaded_at
    from {{ ref('stg_orders') }}
    {% if is_incremental() %}
        where _loaded_at > (select dateadd('day', -3, max(_loaded_at)) from {{ this }})
    {% endif %}
)

select
    c.order_id,
    c.user_id,
    k.restaurant_id,
    k.courier_id,
    k.promo_code,
    k.city,
    k.order_date,
    t.order_status,
    t.placed_at,
    t.delivered_at,
    t.cancelled_at,
    k.subtotal_amount,
    k.delivery_fee,
    k.discount_amount,
    k.total_amount,
    k.commission_rate,
    k.platform_revenue,
    k.courier_cost,
    k.promo_cost,
    k.refund_amount,
    k.refund_pending_amount,
    k.net_contribution,
    t.total_mins,
    t.is_delivered,
    t.is_late,
    t.is_peak,
    c._loaded_at
from changed c
join {{ ref('int_order_costs') }}   k on k.order_id = c.order_id
join {{ ref('int_order_timings') }} t on t.order_id = c.order_id
