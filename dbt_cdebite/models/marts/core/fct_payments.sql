-- Every attempt (retry history); filter is_latest_attempt for the outcome per order.
select
    payment_id,
    order_id,
    payment_method,
    payment_status,
    amount,
    currency,
    attempt_number,
    order_had_retry,
    is_latest_attempt,
    created_at,
    to_date(convert_timezone('UTC', '{{ var("local_timezone") }}', created_at)) as payment_date
from {{ ref('stg_payments') }}
