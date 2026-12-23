# RAW data profile
_Generated 2026-12-22 22:19 UTC by `extract/profile_raw.py` (read-only). Latest copy per primary key unless stated._

## Keys

**Raw rows vs distinct primary keys (all runs, then the true source duplicates within one run)**

| table | raw rows (all runs) | runs | distinct PKs | dup PKs within one run |
|---|---|---|---|---|
| POSTGRES_USERS | 2,000 | 1 | 2,000 | 0 |
| POSTGRES_RESTAURANTS | 120 | 1 | 120 | 0 |
| POSTGRES_ORDERS | 15,500 | 1 | 15,500 | 0 |
| POSTGRES_ORDER_ITEMS | 77,508 | 2 | 38,754 | 0 |
| POSTGRES_PAYMENTS | 17,327 | 1 | 17,327 | 0 |
| POSTGRES_COURIERS | 300 | 2 | 150 | 0 |
| S3_APP_EVENTS | 77,490 | 1 | 77,490 | 0 |
| S3_DRIVER_GPS_PINGS | 80,073 | 1 | 79,241 | 832 |
| GSHEETS_MARKETING_CAMPAIGNS_PROMOS | 10 | 2 | 5 | 0 |
| GSHEETS_COURIER_SHIFTS_INCENTIVES | 6,944 | 2 | 3,472 | 0 |
| GSHEETS_RESTAURANT_COMMISSION_CONTRACTS | 480 | 2 | 240 | 0 |
| GSHEETS_SUPPORT_REFUNDS_DISPUTES | 1,324 | 2 | 662 | 0 |

## Users

**Email problems**

| total | missing | needs_lower_trim | invalid_format |
|---|---|---|---|
| 2000 | 0 | 0 | 0 |

**Phone number formats (top shapes)**

| shape | n |
|---|---|
| '9999999999' | 164 |
| '999.999.9999' | 160 |
| '(999)999-9999' | 158 |
| '999-999-9999' | 146 |
| '+9-999-999-9999a99999' | 92 |
| '999-999-9999a99999' | 92 |
| '999-999-999-9999a999' | 91 |
| '999-999-999-9999' | 90 |

**City values (casing/whitespace variants)**

| city | n |
|---|---|
| 'Lisbon' | 523 |
| 'Porto' | 494 |
| 'Coimbra' | 493 |
| 'Braga' | 490 |

**Account status values**

| account_status | n |
|---|---|
| 'active' | 1887 |
| 'suspended' | 83 |
| 'deleted' | 30 |

## Restaurants

**City / cuisine variants**

| city | cuisine_type | n |
|---|---|---|
| 'Lisbon' | 'Pizza' | 11 |
| 'Porto' | 'Pizza' | 8 |
| 'Braga' | 'Bowl & Salad' | 7 |
| 'Porto' | 'Thai' | 6 |
| 'Braga' | 'Sushi' | 6 |
| 'Braga' | 'Burger' | 6 |
| 'Porto' | 'Sushi' | 5 |
| 'Lisbon' | 'Indian' | 5 |
| 'Lisbon' | 'Thai' | 5 |
| 'Porto' | 'Bowl & Salad' | 5 |
| 'Coimbra' | 'Burger' | 5 |
| 'Lisbon' | 'Bowl & Salad' | 4 |

## Couriers

**Vehicle type and city variants**

| vehicle_type | city | n |
|---|---|---|
| 'scooter' | 'Porto' | 15 |
| 'scooter' | 'Lisbon' | 15 |
| 'bicycle' | 'Lisbon' | 14 |
| 'scooter' | 'Braga' | 13 |
| 'bicycle' | 'Braga' | 13 |
| 'bicycle' | 'Coimbra' | 13 |
| 'scooter' | 'Coimbra' | 13 |
| 'motorcycle' | 'Lisbon' | 12 |
| 'motorcycle' | 'Coimbra' | 12 |
| 'bicycle' | 'Porto' | 12 |
| 'motorcycle' | 'Braga' | 11 |
| 'motorcycle' | 'Porto' | 7 |

## Orders

**Order status values**

| order_status | n |
|---|---|
| 'delivered' | 12402 |
| 'cancelled' | 1098 |
| 'picked_up' | 819 |
| 'preparing' | 744 |
| 'placed' | 437 |

**Promo code variants**

| promo_code | n |
|---|---|
| ∅ | 11217 |
| 'WEEKEND5' | 579 |
| 'VIP25' | 567 |
| 'SAVE20' | 561 |
| 'LUNCH10' | 548 |
| 'WELCOME15' | 539 |
| 'vip25' | 328 |
| 'lunch10' | 301 |
| 'weekend5' | 299 |
| 'save20' | 294 |
| 'welcome15' | 267 |

**Timestamp sanity**

| total | delivered_before_placed | picked_before_preparing | delivered_and_cancelled | delivered_status_no_ts |
|---|---|---|---|---|
| 15500 | 0 | 0 | 0 | 0 |

**Amount sanity**

| negative_amounts | total_mismatch | discount_without_promo |
|---|---|---|
| 0 | 0 | 0 |

**Orphan foreign keys**

| no_user | no_restaurant | no_courier |
|---|---|---|
| 0 | 0 | 0 |

## Order items

**Line total vs quantity x unit price**

| total | line_total_mismatch | non_positive_qty |
|---|---|---|
| 38754 | 0 | 0 |

## Payments

**Attempts per order (retries)**

| attempts | orders |
|---|---|
| 1 | 13673 |
| 2 | 1827 |

**Status / method / currency values**

| payment_status | payment_method | currency | n |
|---|---|---|---|
| 'succeeded' | 'card' | 'EUR' | 3655 |
| 'succeeded' | 'bank_transfer' | 'EUR' | 3640 |
| 'succeeded' | 'cash_on_delivery' | 'EUR' | 3577 |
| 'succeeded' | 'wallet' | 'EUR' | 3530 |
| 'failed' | 'wallet' | 'EUR' | 735 |
| 'failed' | 'cash_on_delivery' | 'EUR' | 734 |
| 'failed' | 'bank_transfer' | 'EUR' | 730 |
| 'failed' | 'card' | 'EUR' | 726 |

**Duplicate provider transaction refs**

| dup_refs |
|---|
| 0 |

## App events

**Event names**

| event_name | n |
|---|---|
| 'order_placed' | 15500 |
| 'checkout_started' | 15499 |
| 'restaurant_viewed' | 15498 |
| 'item_added' | 15498 |
| 'app_opened' | 15495 |

**Late arrival: ingested_at - event_timestamp**

| over_1h | over_24h | ingested_before_event | partition_date_mismatch |
|---|---|---|---|
| 0 | 0 | 0 | 22601 |

**City / platform variants**

| city | device_platform | n |
|---|---|---|
| 'Lisbon' | 'web' | 7870 |
| 'Lisbon' | 'ios' | 7745 |
| 'Porto' | 'android' | 7579 |
| 'Lisbon' | 'android' | 7426 |
| 'Porto' | 'web' | 7320 |
| 'Braga' | 'android' | 7119 |
| 'Porto' | 'ios' | 6790 |
| 'Braga' | 'ios' | 6670 |
| 'Braga' | 'web' | 6571 |
| 'Coimbra' | 'web' | 4190 |
| 'Coimbra' | 'ios' | 4140 |
| 'Coimbra' | 'android' | 4070 |

## GPS pings

**Coordinate & value sanity**

| total | null_coords | outside_portugal | odd_speed | odd_battery | received_before_ping |
|---|---|---|---|---|---|
| 79241 | 0 | 0 | 0 | 0 | 0 |

**Courier status values**

| courier_status | n |
|---|---|
| 'delivering' | 66040 |
| 'delivered' | 13201 |

## Sheets: promos

**All rows**

| campaign_promo_id | campaign_name | promo_code | discount_type | discount_value | min_order_subtotal | start_date | end_date | target_city |
|---|---|---|---|---|---|---|---|---|
| 'CMP-001' | 'WELCOME15 Growth Push' | 'WELCOME15' | 'percentage' | '15' | '12' | '2026-09-26' | '2026-11-16' | 'ALL' |
| 'CMP-002' | 'SAVE20 Growth Push' | 'save20' | 'fixed_amount' | '5' | '12' | '2026-09-26' | '2026-11-16' | 'Lisbon' |
| 'CMP-003' | 'LUNCH10 Growth Push' | 'LUNCH10' | 'percentage' | '15' | '12' | '2026-09-26' | '2026-11-16' | 'Coimbra' |
| 'CMP-004' | 'VIP25 Growth Push' | 'vip25' | 'fixed_amount' | '5' | '12' | '2026-09-26' | '2026-11-16' | 'ALL' |
| 'CMP-005' | 'WEEKEND5 Growth Push' | 'WEEKEND5' | 'percentage' | '15' | '12' | '2026-09-26' | '2026-11-16' | 'Lisbon' |

## Sheets: courier shifts

**Timestamp formats**

| start_shape | end_shape | n |
|---|---|---|
| '9999-99-99 99:99:99' | '9999-99-99 99:99:99' | 2368 |
| '9999-99-99 99:99:99' | '9999-99-99 9:99:99' | 565 |
| '9999-99-99 9:99:99' | '9999-99-99 99:99:99' | 539 |

**Rate formats**

| rate_shape | bonus_shape | n |
|---|---|---|
| '99' | '9' | 2326 |
| '99' | '9.9' | 1146 |

## Sheets: commission

**Date and pct formats**

| from_shape | to_shape | pct_shape | n |
|---|---|---|---|
| '9999-99-99' | '9999-99-99' | '99' | 197 |
| '9999-99-99' | '9999-99-99' | '99.9' | 43 |

**Contracts per restaurant / blank ids**

| restaurants | blank_restaurant_id | max_contracts_per_restaurant |
|---|---|---|
| 120 | 0 | 2 |

## Sheets: refunds

**Status / reason values**

| status | reason | n |
|---|---|---|
| 'pending' | 'cold_food' | 91 |
| 'approved' | 'missing_item' | 88 |
| 'approved' | 'cold_food' | 84 |
| 'approved' | 'wrong_order' | 82 |
| 'pending' | 'wrong_order' | 82 |
| 'approved' | 'late_delivery' | 82 |
| 'pending' | 'late_delivery' | 79 |
| 'pending' | 'missing_item' | 74 |

**Formats and orphan orders**

| created_shape | amount_shape | n |
|---|---|---|
| '9999-99-99 99:99' | '99.99' | 301 |
| '9999-99-99 9:99' | '99.99' | 183 |
| '9999-99-99 99:99' | '9.99' | 44 |
| '9999-99-99 99:99' | '999.99' | 30 |
| '9999-99-99 9:99' | '99.9' | 25 |
| '9999-99-99 99:99' | '99.9' | 25 |
| '9999-99-99 9:99' | '9.99' | 23 |
| '9999-99-99 9:99' | '999.99' | 17 |
| '9999-99-99 9:99' | '9.9' | 4 |
| '9999-99-99 99:99' | '99' | 4 |

**Refunds whose order_id doesn't exist**

| refunds | orphan_order_id |
|---|---|
| 662 | 220 |

---

## Findings → dbt staging rules

| # | Finding | Evidence | Rule in dbt staging |
|---|---|---|---|
| 1 | **Run history in RAW**: full-load tables appear once per run | e.g. ORDER_ITEMS 77,508 raw rows = 2 runs × 38,754 | Keep the latest copy per PK (`row_number() over (partition by pk order by _loaded_at desc) = 1`) |
| 2 | **Duplicate GPS pings** (retries) | 832 `ping_id`s appear twice in one run, same coordinates, different `received_at` | Keep the **earliest** `received_at` per `ping_id` |
| 3 | **Payment retries** | 1,827 orders have 2 payment attempts (failed then succeeded); 17,327 payments for 15,500 orders | `stg_payments` keeps every attempt; `fct_payments`/profitability use the **latest attempt per order**; flag `had_retry` |
| 4 | **Promo code casing** | `VIP25` vs `vip25` etc. in orders (~1,489 lower-case) and in the promos sheet | `upper(trim(promo_code))` on both sides before joining |
| 5 | **Refund order IDs typed differently** | 220 of 662 refunds use `#UPPERCASE-UUID`; all match orders after cleaning | `lower(ltrim(trim(order_id), '#'))` |
| 6 | **Phone numbers in 8+ formats**, some with extensions | `999.999.9999`, `(999)999-9999`, `+9-999-...x99999` | Strip the extension (`x...`), keep digits only; keep the original in a `phone_raw` column |
| 7 | **Hand-typed timestamps in Sheets** | Unpadded hours (`2026-10-01 9:05:00`); refunds without seconds | `coalesce(try_to_timestamp(v, 'YYYY-MM-DD HH24:MI:SS'), try_to_timestamp(v, 'YYYY-MM-DD HH24:MI'))` |
| 8 | **Numbers stored as text in Sheets** | `commission_pct` `'15'` / `'12.5'`; rates; refund amounts | `try_to_decimal(...)`; rows that fail to parse are counted by a test |
| 9 | **Late-arriving events** | 22,601 events (29%) sit in the partition **one day after** their `event_timestamp` | Always use `event_timestamp` (never the partition date) for the event date; the 3-day lookback catches them |
| 10 | **Open-ended contracts** | `effective_to = '2099-12-31'`; 2 contracts per restaurant, no gaps or overlaps | Join commission on `placed_at between effective_from and effective_to` |
| 11 | **Promo targeting** | `target_city = 'ALL'` or one city; promo window 2026-09-26 → 2026-11-16 | Promo valid if the city matches or is `ALL`, and `placed_at` is within the window |

**Cleaner than the brief suggested (checked, found clean):** emails (0 invalid, already lower-case), cities (4 clean values),
order timestamps (no impossible sequences), amounts (totals reconcile), line totals, foreign keys in Postgres, GPS coordinates.
We still apply `lower(trim())` defensively and keep dbt tests on these, so future grime is caught.
