-- Blind spot 1: net contribution margin, by day x city x restaurant (delivered orders).
select
    f.order_date,
    f.city,
    r.restaurant_id,
    r.restaurant_name,
    r.cuisine_type,
    count(*)                                   as delivered_orders,
    sum(f.total_amount)                        as gross_order_value,
    sum(f.platform_revenue)                    as platform_revenue,
    sum(f.courier_cost)                        as courier_cost,
    sum(f.promo_cost)                          as promo_cost,
    sum(f.refund_amount)                       as refund_cost,
    sum(f.net_contribution)                    as net_contribution,
    round(sum(f.net_contribution) / nullif(count(*), 0), 2)                    as net_contribution_per_order,
    round(sum(f.net_contribution) / nullif(sum(f.platform_revenue), 0) * 100, 1) as net_margin_pct,
    count_if(f.net_contribution < 0)           as loss_making_orders,
    sum(f.refund_pending_amount)               as refund_pending_exposure
from {{ ref('fct_orders') }} f
join {{ ref('dim_restaurants') }} r on r.restaurant_id = f.restaurant_id
where f.is_delivered
group by all
