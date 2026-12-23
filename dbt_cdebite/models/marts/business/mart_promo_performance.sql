-- Blind spot 3a: which promos drive repeat orders, and at what cost.
-- Repeat = the same user places another delivered order within 30 days after the promo order.
with delivered as (
    select
        order_id,
        user_id,
        promo_code,
        placed_at,
        promo_cost,
        net_contribution
    from {{ ref('fct_orders') }}
    where is_delivered
),

promo_orders as (
    select
        d.*,
        exists(
            select 1 from delivered n
            where
                n.user_id = d.user_id
                and n.placed_at > d.placed_at
                and n.placed_at <= dateadd('day', 30, d.placed_at)
        ) as user_reordered_30d
    from delivered d
)

select
    coalesce(p.promo_code, 'NO_PROMO')         as promo_code,
    dp.campaign_name,
    dp.discount_type,
    dp.discount_value,
    dp.target_city,
    count(*)                                   as orders,
    count(distinct p.user_id)                  as customers,
    sum(p.promo_cost)                          as promo_cost,
    sum(p.net_contribution)                    as net_contribution,
    round(avg(p.net_contribution), 2)          as net_contribution_per_order,
    round(count_if(p.user_reordered_30d) / count(*) * 100, 1) as pct_repeat_within_30d
from promo_orders p
left join {{ ref('dim_promo') }} dp on dp.promo_code = p.promo_code
group by all
