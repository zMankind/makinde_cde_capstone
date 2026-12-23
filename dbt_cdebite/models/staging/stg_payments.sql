-- Every attempt is kept (retries are real history); is_latest_attempt marks the
-- attempt that decides the order's payment outcome.
with deduped as (
    select *
    from {{ source('raw', 'postgres_payments') }}
    {{ latest_per_key('payment_id') }}
)

select
    payment_id,
    order_id,
    lower(trim(payment_method))   as payment_method,
    lower(trim(payment_status))   as payment_status,
    amount,
    upper(trim(currency))         as currency,
    provider_txn_ref,
    attempt_number,
    count(*) over (partition by order_id) > 1  as order_had_retry,
    row_number() over (partition by order_id order by attempt_number desc, created_at desc) = 1
        as is_latest_attempt,
    {{ to_utc('created_at') }}    as created_at,
    {{ to_utc('updated_at') }}    as updated_at,
    _loaded_at
from deduped
