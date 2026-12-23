-- Contracts change over time (2 per restaurant): effective_from/effective_to make
-- this an SCD2-shaped source; 2099-12-31 = still in force.
select
    trim(contract_id)                       as contract_id,
    {{ clean_id('restaurant_id') }}         as restaurant_id,
    trim(restaurant_name)                   as restaurant_name,
    {{ parse_num('commission_pct') }}       as commission_pct,
    {{ parse_num('commission_pct') }} / 100 as commission_rate,
    {{ parse_num('onboarding_fee') }}       as onboarding_fee,
    try_to_date(trim(effective_from))       as effective_from,
    try_to_date(trim(effective_to))         as effective_to,
    _loaded_at
from {{ source('raw', 'gsheets_restaurant_commission_contracts') }}
{{ latest_per_key('contract_id') }}
