-- 220 tickets had order IDs typed as '#UPPER-UUID'; clean_id makes all 662 match orders.
select
    trim(ticket_id)                    as ticket_id,
    {{ clean_id('order_id') }}         as order_id,
    order_id                           as order_id_raw,
    lower(trim(reason))                as reason,
    {{ parse_num('refund_amount') }}   as refund_amount,
    lower(trim(status))                as status,
    {{ parse_ts('created_at') }}       as created_at,
    _loaded_at
from {{ source('raw', 'gsheets_support_refunds_disputes') }}
{{ latest_per_key('ticket_id') }}
