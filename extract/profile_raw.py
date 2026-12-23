"""Read-only data profiling of the Snowflake RAW layer -> docs/data_profile.md.

Each check is a plain SELECT; nothing is written to Snowflake. RAW keeps every
run's rows, so profiling first keeps the latest copy per primary key (the same
rule dbt staging will apply).

Run: python -m extract.profile_raw
"""

import os
from datetime import datetime, timezone

from extract.utils.snowflake_conn import get_connection

# table -> primary key
TABLES = {
    "POSTGRES_USERS": "USER_ID",
    "POSTGRES_RESTAURANTS": "RESTAURANT_ID",
    "POSTGRES_ORDERS": "ORDER_ID",
    "POSTGRES_ORDER_ITEMS": "ORDER_ITEM_ID",
    "POSTGRES_PAYMENTS": "PAYMENT_ID",
    "POSTGRES_COURIERS": "COURIER_ID",
    "S3_APP_EVENTS": "EVENT_ID",
    "S3_DRIVER_GPS_PINGS": "PING_ID",
    "GSHEETS_MARKETING_CAMPAIGNS_PROMOS": "CAMPAIGN_PROMO_ID",
    "GSHEETS_COURIER_SHIFTS_INCENTIVES": "SHIFT_ID",
    "GSHEETS_RESTAURANT_COMMISSION_CONTRACTS": "CONTRACT_ID",
    "GSHEETS_SUPPORT_REFUNDS_DISPUTES": "TICKET_ID",
}


def latest(table: str) -> str:
    """Latest copy per PK across runs (what staging will keep)."""
    return (
        f"(select * from RAW.{table} qualify row_number() over "
        f"(partition by {TABLES[table]} order by _LOADED_AT desc) = 1)"
    )


def shape(col: str) -> str:
    """'2026-10-01 12:00' -> '9999-99-99 99:99': groups values by format."""
    return f"regexp_replace(regexp_replace(trim({col}::string), '[0-9]', '9'), '[A-Za-z]', 'a')"


# (section, title, sql). {T:...} is replaced with the latest-per-PK subquery.
CHECKS = [
    # ---------- volumes & keys ----------
    ("Keys", "Raw rows vs distinct primary keys (all runs, then the true source duplicates within one run)", None),
    # ---------- users ----------
    ("Users", "Email problems",
     "select count(*) total, count_if(email is null or trim(email)='') missing, "
     "count_if(email <> lower(trim(email))) needs_lower_trim, "
     "count_if(not regexp_like(lower(trim(email)), '^[a-z0-9._%+-]+@[a-z0-9.-]+\\\\.[a-z]{2,}$')) invalid_format "
     "from {T:POSTGRES_USERS}"),
    ("Users", "Phone number formats (top shapes)",
     f"select {shape('phone_number')} shape, count(*) n from {{T:POSTGRES_USERS}} group by 1 order by 2 desc limit 8"),
    ("Users", "City values (casing/whitespace variants)",
     "select city, count(*) n from {T:POSTGRES_USERS} group by 1 order by 2 desc limit 12"),
    ("Users", "Account status values",
     "select account_status, count(*) n from {T:POSTGRES_USERS} group by 1 order by 2 desc"),
    # ---------- restaurants & couriers ----------
    ("Restaurants", "City / cuisine variants",
     "select city, cuisine_type, count(*) n from {T:POSTGRES_RESTAURANTS} group by 1,2 order by 3 desc limit 12"),
    ("Couriers", "Vehicle type and city variants",
     "select vehicle_type, city, count(*) n from {T:POSTGRES_COURIERS} group by 1,2 order by 3 desc limit 12"),
    # ---------- orders ----------
    ("Orders", "Order status values",
     "select order_status, count(*) n from {T:POSTGRES_ORDERS} group by 1 order by 2 desc"),
    ("Orders", "Promo code variants",
     "select promo_code, count(*) n from {T:POSTGRES_ORDERS} group by 1 order by 2 desc limit 12"),
    ("Orders", "Timestamp sanity",
     "select count(*) total, count_if(delivered_at < placed_at) delivered_before_placed, "
     "count_if(picked_up_at < preparing_at) picked_before_preparing, "
     "count_if(delivered_at is not null and cancelled_at is not null) delivered_and_cancelled, "
     "count_if(order_status ilike '%deliver%' and delivered_at is null) delivered_status_no_ts "
     "from {T:POSTGRES_ORDERS}"),
    ("Orders", "Amount sanity",
     "select count_if(subtotal_amount < 0 or total_amount < 0) negative_amounts, "
     "count_if(abs(total_amount - (subtotal_amount + delivery_fee - discount_amount)) > 0.01) total_mismatch, "
     "count_if(discount_amount > 0 and promo_code is null) discount_without_promo "
     "from {T:POSTGRES_ORDERS}"),
    ("Orders", "Orphan foreign keys",
     "select count_if(u.user_id is null) no_user, count_if(r.restaurant_id is null) no_restaurant, "
     "count_if(o.courier_id is not null and c.courier_id is null) no_courier "
     "from {T:POSTGRES_ORDERS} o left join {T:POSTGRES_USERS} u on o.user_id=u.user_id "
     "left join {T:POSTGRES_RESTAURANTS} r on o.restaurant_id=r.restaurant_id "
     "left join {T:POSTGRES_COURIERS} c on o.courier_id=c.courier_id"),
    # ---------- items & payments ----------
    ("Order items", "Line total vs quantity x unit price",
     "select count(*) total, count_if(abs(line_total - quantity*unit_price) > 0.01) line_total_mismatch, "
     "count_if(quantity <= 0) non_positive_qty from {T:POSTGRES_ORDER_ITEMS}"),
    ("Payments", "Attempts per order (retries)",
     "select attempts, count(*) orders from (select order_id, count(*) attempts from {T:POSTGRES_PAYMENTS} group by 1) "
     "group by 1 order by 1"),
    ("Payments", "Status / method / currency values",
     "select payment_status, payment_method, currency, count(*) n from {T:POSTGRES_PAYMENTS} group by 1,2,3 order by 4 desc limit 15"),
    ("Payments", "Duplicate provider transaction refs",
     "select count(*) dup_refs from (select provider_txn_ref from {T:POSTGRES_PAYMENTS} where provider_txn_ref is not null "
     "group by 1 having count(*) > 1)"),
    # ---------- S3 ----------
    ("App events", "Event names",
     "select event_name, count(*) n from {T:S3_APP_EVENTS} group by 1 order by 2 desc"),
    ("App events", "Late arrival: ingested_at - event_timestamp",
     "select count_if(datediff('minute', event_timestamp, ingested_at) > 60) over_1h, "
     "count_if(datediff('hour', event_timestamp, ingested_at) > 24) over_24h, "
     "count_if(ingested_at < event_timestamp) ingested_before_event, "
     "count_if(to_date(event_timestamp) <> date_from_parts(year::int, month::int, day::int)) partition_date_mismatch "
     "from {T:S3_APP_EVENTS}"),
    ("App events", "City / platform variants",
     "select city, device_platform, count(*) n from {T:S3_APP_EVENTS} group by 1,2 order by 3 desc limit 12"),
    ("GPS pings", "Coordinate & value sanity",
     "select count(*) total, count_if(latitude is null or longitude is null) null_coords, "
     "count_if(latitude not between 36 and 43 or longitude not between -10 and -6) outside_portugal, "
     "count_if(speed_kmh < 0 or speed_kmh > 150) odd_speed, count_if(battery_pct not between 0 and 100) odd_battery, "
     "count_if(received_at < ping_timestamp) received_before_ping from {T:S3_DRIVER_GPS_PINGS}"),
    ("GPS pings", "Courier status values",
     "select courier_status, count(*) n from {T:S3_DRIVER_GPS_PINGS} group by 1 order by 2 desc"),
    # ---------- Sheets (all strings) ----------
    ("Sheets: promos", "All rows",
     "select * exclude (_loaded_at, _source_system, _run_id) from {T:GSHEETS_MARKETING_CAMPAIGNS_PROMOS}"),
    ("Sheets: courier shifts", "Timestamp formats",
     f"select {shape('shift_start_ts')} start_shape, {shape('shift_end_ts')} end_shape, count(*) n "
     "from {T:GSHEETS_COURIER_SHIFTS_INCENTIVES} group by 1,2 order by 3 desc limit 10"),
    ("Sheets: courier shifts", "Rate formats",
     f"select {shape('base_hourly_rate')} rate_shape, {shape('peak_bonus_per_order')} bonus_shape, count(*) n "
     "from {T:GSHEETS_COURIER_SHIFTS_INCENTIVES} group by 1,2 order by 3 desc limit 10"),
    ("Sheets: commission", "Date and pct formats",
     f"select {shape('effective_from')} from_shape, {shape('effective_to')} to_shape, {shape('commission_pct')} pct_shape, "
     "count(*) n from {T:GSHEETS_RESTAURANT_COMMISSION_CONTRACTS} group by 1,2,3 order by 4 desc limit 10"),
    ("Sheets: commission", "Contracts per restaurant / blank ids",
     "select count(distinct restaurant_id) restaurants, count_if(trim(restaurant_id)='') blank_restaurant_id, "
     "max(c) max_contracts_per_restaurant from (select *, count(*) over (partition by restaurant_id) c "
     "from {T:GSHEETS_RESTAURANT_COMMISSION_CONTRACTS})"),
    ("Sheets: refunds", "Status / reason values",
     "select status, reason, count(*) n from {T:GSHEETS_SUPPORT_REFUNDS_DISPUTES} group by 1,2 order by 3 desc limit 12"),
    ("Sheets: refunds", "Formats and orphan orders",
     f"select {shape('created_at')} created_shape, {shape('refund_amount')} amount_shape, count(*) n "
     "from {T:GSHEETS_SUPPORT_REFUNDS_DISPUTES} group by 1,2 order by 3 desc limit 10"),
    ("Sheets: refunds", "Refunds whose order_id doesn't exist",
     "select count(*) refunds, count_if(o.order_id is null) orphan_order_id from {T:GSHEETS_SUPPORT_REFUNDS_DISPUTES} f "
     "left join {T:POSTGRES_ORDERS} o on trim(f.order_id) = o.order_id"),
]


def render(sql: str) -> str:
    for t in TABLES:
        sql = sql.replace(f"{{T:{t}}}", latest(t))
    return sql


def md_table(cur) -> str:
    cols = [c[0].lower() for c in cur.description]
    rows = cur.fetchall()
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        out.append("| " + " | ".join("∅" if v is None else repr(v) if isinstance(v, str) else f"{v}" for v in r) + " |")
    return "\n".join(out)


def keys_section(cur) -> str:
    out = ["| table | raw rows (all runs) | runs | distinct PKs | dup PKs within one run |", "|---|---|---|---|---|"]
    for t, pk in TABLES.items():
        cur.execute(
            f"select count(*), count(distinct _RUN_ID), count(distinct {pk}), "
            f"(select count(*) from (select _RUN_ID, {pk} from RAW.{t} group by 1,2 having count(*) > 1)) "
            f"from RAW.{t}"
        )
        n, runs, pks, dups = cur.fetchone()
        out.append(f"| {t} | {n:,} | {runs} | {pks:,} | {dups:,} |")
    return "\n".join(out)


def main():
    from dotenv import load_dotenv

    load_dotenv(".env")
    lines = [
        "# RAW data profile",
        f"_Generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC by `extract/profile_raw.py` (read-only). "
        "Latest copy per primary key unless stated._",
    ]
    conn = get_connection()
    section = None
    with conn.cursor() as cur:
        for sec, title, sql in CHECKS:
            if sec != section:
                lines.append(f"\n## {sec}")
                section = sec
            lines.append(f"\n**{title}**\n")
            try:
                if sql is None:
                    lines.append(keys_section(cur))
                else:
                    cur.execute(render(sql))
                    lines.append(md_table(cur))
            except Exception as exc:  # keep profiling even if one check fails
                lines.append(f"_check failed: {str(exc).splitlines()[0][:200]}_")
    conn.close()
    path = os.path.join("docs", "data_profile.md")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
