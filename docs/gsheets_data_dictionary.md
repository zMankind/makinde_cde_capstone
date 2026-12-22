# Google Sheets: data dictionary (verified 2026-12-22)

Source: a data dictionary shared in the course (the brief's README has a basic version).
**Verified:** all columns match exactly. Each spreadsheet has one tab, `Sheet1`. Spreadsheet titles carry a
"Copy of " prefix and one typo (`restuarant_commission_contracts`); the extractor maps titles to clean entity names.

| Sheet | Primary key | Columns | Feeds |
|---|---|---|---|
| `marketing_campaigns_promos` | `campaign_promo_id` | campaign_name, promo_code, discount_type, discount_value, min_order_subtotal, start_date, end_date, target_city | `dim_promo`, promo performance (blind spot 3) |
| `courier_shifts_incentives` | `shift_id` | courier_id, city, vehicle_type, shift_start_ts, shift_end_ts, base_hourly_rate, peak_bonus_per_order | courier cost (blind spot 1), shift gaps (blind spot 2) |
| `restaurant_commission_contracts` | `contract_id` | restaurant_name, restaurant_id, commission_pct, onboarding_fee, effective_from, effective_to | commission at `placed_at` (blind spot 1) |
| `support_refunds_disputes` | `ticket_id` | order_id, reason, refund_amount, status, created_at | refunds in profitability (blind spot 1) |

## Modelling notes
- **Commission contracts already carry `effective_from` / `effective_to`**: the source is
  already SCD2-shaped. Join on
  `placed_at between effective_from and coalesce(effective_to, '9999-12-31')`; a dbt snapshot
  is optional, not required.
- `restaurant_name` sits alongside `restaurant_id`: expect mismatches or blank ids; join on id and
  use the name only as a fallback.
- Courier cost per order ≈ (shift hours × base_hourly_rate) ÷ orders in the shift
  + peak_bonus_per_order for peak orders. Document this as an assumption.
- Promo joins: `lower(trim(promo_code))` on both sides, and the order date must fall within
  `start_date` and `end_date`.
- Expect mixed date formats in every `*_date`, `*_ts` and `created_at` column (Sheets are typed by hand).
