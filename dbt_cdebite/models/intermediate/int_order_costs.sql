-- One row per order: revenue and cost lines for net contribution margin (blind spot 1).
--
-- Assumptions (documented in the README):
--   * Platform revenue = restaurant commission on the subtotal + the delivery fee.
--   * Commission rate = the contract in force on the order's local date (contracts change over time).
--   * Promo discounts are funded by the platform (a marketing cost).
--   * Courier cost = courier's hourly rate x time from restaurant acceptance to delivery,
--     + peak bonus per order when the order is in a peak hour. Rate comes from the shift the
--     order falls in, otherwise the courier's average shift rate.
--   * Only APPROVED refunds are a cost; pending refunds are reported separately as exposure.
--   * Revenue and courier cost only apply to delivered orders.
with timings as (
    select * from {{ ref('int_order_timings') }}
),

orders as (
    select
        order_id,
        promo_code,
        subtotal_amount,
        delivery_fee,
        discount_amount,
        total_amount
    from {{ ref('stg_orders') }}
),

contracts as (
    select * from {{ ref('stg_commission_contracts') }}
),

shifts as (
    select * from {{ ref('stg_courier_shifts') }}
),

-- Contract valid on the order date; if ranges ever touched, the newest one wins.
order_commission as (
    select
        t.order_id,
        c.contract_id,
        c.commission_rate
    from timings t
    join contracts c
        on
            c.restaurant_id = t.restaurant_id
            and t.order_date between c.effective_from and c.effective_to
    qualify row_number() over (partition by t.order_id order by c.effective_from desc) = 1
),

order_shift as (
    select
        t.order_id,
        s.base_hourly_rate,
        s.peak_bonus_per_order
    from timings t
    join shifts s
        on
            s.courier_id = t.courier_id
            and t.placed_at between s.shift_start_at and s.shift_end_at
    qualify row_number() over (partition by t.order_id order by s.shift_start_at desc) = 1
),

courier_avg_rate as (
    select
        courier_id,
        avg(base_hourly_rate)     as base_hourly_rate,
        avg(peak_bonus_per_order) as peak_bonus_per_order
    from shifts
    group by 1
),

refunds as (
    select
        order_id,
        sum(iff(status = 'approved', refund_amount, 0)) as refund_approved,
        sum(iff(status = 'pending',  refund_amount, 0)) as refund_pending,
        count(*)                                        as refund_tickets
    from {{ ref('stg_refunds') }}
    group by 1
),

joined as (
    select
        t.order_id,
        t.order_date,
        t.city,
        t.restaurant_id,
        t.courier_id,
        t.is_delivered,
        t.is_peak,
        o.promo_code,
        o.subtotal_amount,
        o.delivery_fee,
        o.discount_amount,
        o.total_amount,
        oc.contract_id,
        oc.commission_rate,
        coalesce(os.base_hourly_rate, ca.base_hourly_rate)         as courier_hourly_rate,
        coalesce(os.peak_bonus_per_order, ca.peak_bonus_per_order) as courier_peak_bonus,
        os.order_id is not null                                    as rate_from_matched_shift,
        datediff('second', t.preparing_at, t.delivered_at) / 3600.0 as courier_hours,
        coalesce(r.refund_approved, 0)                             as refund_amount,
        coalesce(r.refund_pending, 0)                              as refund_pending_amount,
        coalesce(r.refund_tickets, 0)                              as refund_tickets
    from timings t
    join orders o              on o.order_id = t.order_id
    left join order_commission oc on oc.order_id = t.order_id
    left join order_shift os      on os.order_id = t.order_id
    left join courier_avg_rate ca on ca.courier_id = t.courier_id
    left join refunds r           on r.order_id = t.order_id
)

select
    *,
    iff(is_delivered, round(subtotal_amount * commission_rate, 2), 0)   as commission_revenue,
    iff(is_delivered, delivery_fee, 0)                                  as delivery_fee_revenue,
    iff(
        is_delivered,
        round(
            courier_hours * courier_hourly_rate
            + iff(is_peak, courier_peak_bonus, 0), 2
        ), 0
    )             as courier_cost,
    iff(is_delivered, discount_amount, 0)                               as promo_cost,
    commission_revenue + delivery_fee_revenue                           as platform_revenue,
    platform_revenue - courier_cost - promo_cost - refund_amount        as net_contribution
from joined
