"""Build the CDEBite management presentation (python-pptx, native charts)."""

from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

OUT = str(Path(__file__).resolve().parent.parent / "docs" / "CDEBite_presentation.pptx")

# Palette: deep "Atlantic ink" dominates, tomato (food) is the sharp accent, teal = good/healthy.
INK = RGBColor(0x14, 0x23, 0x3A)
INK_2 = RGBColor(0x24, 0x37, 0x55)
TOMATO = RGBColor(0xE4, 0x57, 0x2E)
TEAL = RGBColor(0x1F, 0x8A, 0x7D)
MIST = RGBColor(0xEE, 0xF1, 0xF5)
GREY = RGBColor(0x5B, 0x67, 0x78)
LINE = RGBColor(0xC9, 0xD1, 0xDC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
HEAD = "Cambria"
BODY = "Calibri"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
TOTAL = 12


def bg(slide, color):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def text(slide, x, y, w, h, runs, size=16, color=INK, bold=False, font=BODY, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, italic=False, name=None):
    """runs: str, or list of paragraphs; each paragraph a str or list of (text, overrides) tuples."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    paras = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        parts = para if isinstance(para, list) else [(para, {})]
        for t, o in parts:
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = o.get("font", font)
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.italic = o.get("italic", italic)
            f.color.rgb = o.get("color", color)
        if "space_after" in (parts[0][1] if parts else {}):
            p.space_after = Pt(parts[0][1]["space_after"])
    return tb


def bullets(slide, x, y, w, h, items, size=16, color=INK, gap=10):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        head, rest = item if isinstance(item, tuple) else (None, item)
        r0 = p.add_run()
        r0.text = "\u25A0  "
        r0.font.size = Pt(size - 6)
        r0.font.color.rgb = TOMATO
        r0.font.name = BODY
        if head:
            r = p.add_run()
            r.text = head + " "
            r.font.bold = True
            r.font.size = Pt(size)
            r.font.color.rgb = color
            r.font.name = BODY
        r = p.add_run()
        r.text = rest
        r.font.size = Pt(size)
        r.font.color.rgb = color
        r.font.name = BODY
    return tb


def box(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08, name=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        s.name = name
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1)
    s.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    s.text_frame.text = ""
    return s


def label_in(shape, lines, size=14, color=WHITE, bold=False, align=PP_ALIGN.CENTER):
    tf = shape.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.08)
    tf.margin_top = tf.margin_bottom = Inches(0.04)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, ln in enumerate(lines if isinstance(lines, list) else [lines]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        t, o = ln if isinstance(ln, tuple) else (ln, {})
        r = p.add_run()
        r.text = t
        r.font.name = BODY
        r.font.size = Pt(o.get("size", size))
        r.font.bold = o.get("bold", bold if i == 0 else False)
        r.font.color.rgb = o.get("color", color)


def arrow(slide, x1, y1, x2, y2, color=GREY):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(1.75)
    ln = c.line._get_or_add_ln()
    tail = ln.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}tailEnd", {"type": "triangle"})
    ln.append(tail)
    return c


def header(slide, title, kicker, n):
    """Content slide frame: kicker + title at a fixed position, footer with page number."""
    bg(slide, WHITE)
    text(slide, 0.6, 0.45, 12, 0.3, kicker.upper(), size=12, color=TOMATO, bold=True, name="Kicker")
    text(slide, 0.6, 0.75, 12.1, 0.8, title, size=32, color=INK, bold=True, font=HEAD, name="Title")
    text(slide, 0.6, 7.0, 8, 0.25, "CDEBite Unified Data Platform  ·  CDE Capstone, Cohort 3", size=10, color=GREY)
    text(slide, 11.73, 7.0, 1.0, 0.25, f"{n} / {TOTAL}", size=10, color=GREY, align=PP_ALIGN.RIGHT)


def notes(slide, s):
    slide.notes_slide.notes_text_frame.text = s


def bar_chart(slide, x, y, w, h, cats, vals, title, colors, fmt='0', horizontal=True, maxv=None):
    cd = CategoryChartData()
    cd.categories = cats
    cd.add_series(title, vals)
    kind = XL_CHART_TYPE.BAR_CLUSTERED if horizontal else XL_CHART_TYPE.COLUMN_CLUSTERED
    gf = slide.shapes.add_chart(kind, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    ch = gf.chart
    ch.has_legend = False
    ch.has_title = True
    ch.chart_title.text_frame.text = title
    tp = ch.chart_title.text_frame.paragraphs[0]
    tp.runs[0].font.size = Pt(14)
    tp.runs[0].font.bold = True
    tp.runs[0].font.color.rgb = INK
    tp.runs[0].font.name = BODY
    plot = ch.plots[0]
    plot.gap_width = 60
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.number_format = fmt
    dl.number_format_is_linked = False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.size = Pt(12)
    dl.font.color.rgb = INK
    dl.font.name = BODY
    ser = plot.series[0]
    for i, c in enumerate(colors):
        pt = ser.points[i]
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = c
    va, ca = ch.value_axis, ch.category_axis
    va.visible = False
    va.has_major_gridlines = False
    if maxv is not None:
        va.maximum_scale = maxv
    va.minimum_scale = 0
    ca.tick_labels.font.size = Pt(12)
    ca.tick_labels.font.color.rgb = GREY
    ca.tick_labels.font.name = BODY
    ca.format.line.color.rgb = LINE
    if horizontal:
        ca.reverse_order = True
    return ch


def stat(slide, x, y, w, big, small, color=TOMATO, big_size=48):
    text(slide, x, y, w, 0.9, big, size=big_size, color=color, bold=True, font=HEAD)
    text(slide, x, y + 0.95, w, 0.9, small, size=14, color=GREY)


# ---------------------------------------------------------------- 1. Title
s = prs.slides.add_slide(BLANK)
bg(s, INK)
text(s, 0.8, 1.2, 9, 0.4, "CDE CAPSTONE  ·  COHORT 3  ·  DECEMBER 2026", size=14, color=TOMATO, bold=True)
text(s, 0.8, 1.8, 11.5, 2.0, "CDEBite Unified Data Platform", size=54, color=WHITE, bold=True, font=HEAD)
text(s, 0.8, 3.15, 10.5, 1.2,
     "From four blind spots to one trusted pipeline: profitability, delivery delays, "
     "promotions and data reliability", size=22, color=RGBColor(0xC9, 0xD6, 0xE8))
text(s, 0.8, 5.6, 8, 0.4, "Akinola Makinde  ·  Consulting Data Engineer", size=18, color=WHITE, bold=True)
text(s, 0.8, 6.05, 10, 0.4, "Lisbon · Porto · Braga · Coimbra   |   Data: October 2026", size=14,
     color=RGBColor(0xC9, 0xD6, 0xE8))
for i, c in enumerate([TOMATO, TEAL, WHITE, RGBColor(0x5E, 0x7A, 0xA0)]):
    d = box(s, 10.3 + (i % 2) * 1.15, 4.9 + (i // 2) * 1.15, 1.0, 1.0, c, shape=MSO_SHAPE.OVAL)
notes(s, "Introduce the engagement: CDEBite, food delivery in four Portuguese cities. Data was fragmented "
         "across a production Postgres database, S3 event files and hand-maintained Google Sheets.")

# ---------------------------------------------------------------- 2. Problem
s = prs.slides.add_slide(BLANK)
header(s, "Leadership could not answer four basic questions", "The problem", 2)
cards = [
    ("1", "Order profitability", "What does each order really earn after courier pay, promos and refunds?"),
    ("2", "Delivery delays", "Are late orders caused by kitchens, transit, shift gaps or peak congestion?"),
    ("3", "Marketing and funnel", "Which promos bring customers back? Where do app users drop off?"),
    ("4", "Data reliability", "Messy sheets, duplicate retries, late files and changing contract terms."),
]
for i, (num, head, body) in enumerate(cards):
    cx = 0.6 + (i % 2) * 6.15
    cy = 1.9 + (i // 2) * 2.45
    box(s, cx, cy, 5.95, 2.2, MIST)
    c = box(s, cx + 0.35, cy + 0.4, 0.75, 0.75, TOMATO if i < 3 else TEAL, shape=MSO_SHAPE.OVAL)
    label_in(c, (num, {"size": 22, "bold": True}))
    text(s, cx + 1.4, cy + 0.38, 4.3, 0.5, head, size=22, bold=True, font=HEAD)
    text(s, cx + 1.4, cy + 0.98, 4.3, 1.1, body, size=16, color=GREY)
notes(s, "Each blind spot maps to one business mart. Blind spot 4 is answered by the pipeline itself.")

# ---------------------------------------------------------------- 3. Exec summary
s = prs.slides.add_slide(BLANK)
header(s, "What the unified data now tells us", "Executive summary", 3)
stats = [
    ("32%", "of delivered orders lose money once courier pay, promos and refunds are counted", TOMATO),
    ("€6.90 vs €0.08–1.28", "net per order without a promo vs with one; repeat rates are no higher", TOMATO),
    ("82%", "of late orders had slow transit; only 31% had a slow kitchen", INK_2),
    ("19%", "of orders fall inside a recorded courier shift: the shift roster is incomplete", TEAL),
]
for i, (big, small, col) in enumerate(stats):
    cx = 0.6 + (i % 2) * 6.15
    cy = 1.85 + (i // 2) * 2.5
    box(s, cx, cy, 5.95, 2.25, MIST)
    text(s, cx + 0.4, cy + 0.3, 5.3, 0.9, big, size=40 if len(big) < 8 else 30, color=col, bold=True, font=HEAD,
         anchor=MSO_ANCHOR.BOTTOM)
    text(s, cx + 0.4, cy + 1.3, 5.2, 0.8, small, size=16, color=INK)
notes(s, "Lead with the answer. Profitability and promo economics are the biggest levers; delays are a transit "
         "problem, not a kitchen problem; and the shift sheet is not a reliable roster.")

# ---------------------------------------------------------------- 4. Architecture
s = prs.slides.add_slide(BLANK)
header(s, "One automated path from source to answer", "Architecture", 4)
cols = [
    ("Sources", ["Supabase Postgres\n6 tables", "Course S3\nevents + GPS", "Google Sheets\n4 trackers"], MIST, INK),
    ("Extract (Airflow)", ["Python extractors\nincremental + lookback"], INK_2, WHITE),
    ("Data lake (S3)", ["Raw Parquet\n+ load metadata"], INK_2, WHITE),
    ("Snowflake", ["RAW"], INK_2, WHITE),
    ("dbt", ["STAGING\nclean", "INTERMEDIATE\nenrich", "MARTS\nstar + business"], TEAL, WHITE),
]
xs = [0.6, 3.25, 5.75, 8.05, 10.25]
ws = [2.25, 2.1, 1.9, 1.7, 2.45]
for (title_, items, fill, fg), x, w in zip(cols, xs, ws):
    text(s, x, 1.8, w, 0.35, title_, size=13, color=GREY, bold=True, align=PP_ALIGN.CENTER)
    n = len(items)
    hh = 0.95
    total = n * hh + (n - 1) * 0.25
    y0 = 2.3 + (3.4 - total) / 2
    for j, it in enumerate(items):
        b = box(s, x, y0 + j * (hh + 0.25), w, hh, fill)
        lines = it.split("\n")
        label_in(b, [(lines[0], {"bold": True, "size": 14, "color": fg})]
                 + [(ln, {"size": 12, "color": fg}) for ln in lines[1:]])
for i in range(4):
    arrow(s, xs[i] + ws[i] + 0.07, 4.0, xs[i + 1] - 0.07, 4.0)
# platform strip
plat = [("Terraform", "S3 state bucket, lake, Snowflake objects, IAM code"),
        ("Docker", "one Airflow image: extractors, DAG, dbt"),
        ("GitHub Actions", "CI lint  ·  CD build and push to Docker Hub"),
        ("Security", "secrets from SSM / .env / GitHub Secrets, never in git")]
for i, (h_, b_) in enumerate(plat):
    x = 0.6 + i * 3.07
    box(s, x, 5.95, 2.9, 0.85, WHITE, line=LINE)
    text(s, x + 0.2, 6.03, 2.6, 0.3, h_, size=13, bold=True, color=TOMATO)
    text(s, x + 0.2, 6.33, 2.6, 0.45, b_, size=11, color=GREY)
notes(s, "Airflow runs every step. Raw stays raw in the lake (Parquet, with _loaded_at, _source_system, _run_id). "
         "Snowflake is the warehouse; dbt does all cleaning and modelling. Terraform provisions the cloud pieces; "
         "IAM code exists but is gated because the course account denies IAM writes.")

# ---------------------------------------------------------------- 5. Pipeline
s = prs.slides.add_slide(BLANK)
header(s, "A daily Airflow run that is safe to repeat", "Pipeline", 5)
steps = [("Extract", "Postgres (6 parallel tasks), S3 events, Sheets"), ("Land", "Parquet in the S3 lake"),
         ("Load", "Snowflake RAW"), ("Freshness", "dbt source freshness"), ("Transform", "dbt run: 31 models"),
         ("Test", "dbt test: 106 tests")]
for i, (h_, b_) in enumerate(steps):
    x = 0.6 + i * 2.05
    c = box(s, x, 1.95, 1.85, 1.4, INK if i < 3 else TEAL)
    label_in(c, [(h_, {"bold": True, "size": 16}), (b_, {"size": 11})])
    if i < 5:
        arrow(s, x + 1.88, 2.65, x + 2.02, 2.65)
feats = [
    ("Idempotent:", "a rerun of the same run overwrites its own lake files and replaces its own RAW rows."),
    ("Incremental:", "Postgres reads only rows changed since the last watermark; big facts MERGE on their key."),
    ("Late data:", "S3 events are re-read with a 3-day lookback; duplicates are removed in staging."),
    ("Resilient:", "each task retries twice with exponential backoff, then a failure alert is sent to Slack."),
    ("Deterministic:", "every task is keyed on Airflow's run_id and logical date."),
]
bullets(s, 0.6, 3.85, 12.1, 3.0, feats, size=16, gap=8)
notes(s, "Show the Airflow graph screenshot here. Proof points: a rerun of the same date gives identical row counts; "
         "the overnight run that lost internet shows three attempts before failing.")

# ---------------------------------------------------------------- 6. Data model
s = prs.slides.add_slide(BLANK)
header(s, "A star schema with one business mart per blind spot", "Data model", 6)
cx, cy = 4.1, 4.15
dims = [("dim_users", -2.5, -1.6), ("dim_restaurants", 0, -2.05), ("dim_couriers", 2.5, -1.6),
        ("dim_promo", -2.5, 1.6), ("dim_date", 0, 2.05), ("dim_city", 2.5, 1.6)]
for name, dx, dy in dims:
    bx, by = cx + dx - 0.95, cy + dy - 0.33
    arrow_end_x = cx + dx
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(cx), Inches(cy), Inches(cx + dx), Inches(cy + dy))
    c.line.color.rgb = LINE
    c.line.width = Pt(1.5)
    d = box(s, bx, by, 1.9, 0.66, INK_2)
    label_in(d, (name, {"size": 13, "bold": True}))
f = box(s, cx - 1.2, cy - 0.55, 2.4, 1.1, TOMATO)
label_in(f, [("fct_orders", {"bold": True, "size": 16}), ("revenue · costs · timing", {"size": 11})])
text(s, 8.1, 1.85, 4.6, 0.35, "Other facts", size=14, bold=True, color=GREY)
text(s, 8.1, 2.2, 4.6, 0.9, "fct_order_items · fct_payments (every attempt) · fct_app_events · "
     "fct_delivery_performance", size=14, color=INK)
text(s, 8.1, 3.25, 4.6, 0.35, "Business marts", size=14, bold=True, color=GREY)
marts = [("1", "mart_order_profitability"), ("2", "mart_delivery_delays"),
         ("3", "mart_promo_performance"), ("3", "mart_funnel_dropoff")]
for i, (n_, m_) in enumerate(marts):
    y = 3.7 + i * 0.62
    c = box(s, 8.1, y, 0.45, 0.45, TOMATO, shape=MSO_SHAPE.OVAL)
    label_in(c, (n_, {"size": 13, "bold": True}))
    text(s, 8.75, y + 0.06, 4.0, 0.4, m_, size=15, color=INK, bold=True)
text(s, 8.1, 6.25, 4.6, 0.6, "RAW → STAGING (12) → INTERMEDIATE (4) → MARTS (15)",
     size=13, color=GREY, italic=True)
notes(s, "Facts join to dimensions on source IDs. fct_orders and fct_app_events are incremental MERGE models with a "
         "3-day lookback. Commission is taken from the contract valid on the order date.")

# ---------------------------------------------------------------- 7. Data quality
s = prs.slides.add_slide(BLANK)
header(s, "Every messy-data issue found has a rule and a test", "Data quality", 7)
rows = [
    ("Issue found in raw data", "Scale", "Rule in dbt staging"),
    ("Duplicate payment attempts (retries)", "1,827 orders", "Keep all attempts, flag the latest"),
    ("Duplicate GPS pings (device retries)", "832 pings", "Keep the earliest received copy"),
    ("Events landing in the next day's partition", "29% of events", "Date by event time + 3-day lookback"),
    ("Refund order IDs typed as '#UPPER-UUID'", "220 tickets", "Normalise; all 662 now match an order"),
    ("Hand-typed, unpadded sheet timestamps", "all 4 sheets", "Multi-format parsing + not-null tests"),
    ("Mixed phone formats; promo code casing", "8+ formats", "Digits-only phones; upper-case codes"),
    ("Contract terms change over time", "2 per restaurant", "Rate valid on the order date"),
]
tbl = s.shapes.add_table(len(rows), 3, Inches(0.6), Inches(1.8), Inches(8.6), Inches(4.9)).table
tbl.columns[0].width = Inches(3.9)
tbl.columns[1].width = Inches(1.6)
tbl.columns[2].width = Inches(3.1)
for r, row in enumerate(rows):
    for c_, val in enumerate(row):
        cell = tbl.cell(r, c_)
        cell.fill.solid()
        cell.fill.fore_color.rgb = INK if r == 0 else (MIST if r % 2 else WHITE)
        cell.margin_left = cell.margin_right = Inches(0.1)
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = ""
        run = p.add_run()
        run.text = val
        run.font.name = BODY
        run.font.size = Pt(13 if r else 13)
        run.font.bold = r == 0
        run.font.color.rgb = WHITE if r == 0 else INK
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
stat(s, 9.75, 2.0, 3.0, "137", "dbt models and tests pass on every run", color=TEAL)
stat(s, 9.75, 4.1, 3.0, "106", "tests: keys, relationships, accepted values, business rules", color=TOMATO)
notes(s, "Blind spot 4. Raw stays raw; staging fixes each issue in one place; tests fail loudly if a new format or "
         "orphan record appears. Source freshness warns after 1 day and errors after 3.")

# ---------------------------------------------------------------- 8. Profitability
s = prs.slides.add_slide(BLANK)
header(s, "A third of orders lose money, and cuisine drives the gap", "Blind spot 1  ·  Profitability", 8)
bar_chart(s, 0.6, 1.8, 7.4, 4.9,
          ["Burger", "Tacos", "Sushi", "Bowl & Salad", "Pizza", "Thai", "Indian"],
          [7.51, 6.02, 6.00, 5.87, 4.46, 3.19, 3.09],
          "Net contribution per delivered order (€), Oct 2026",
          [TEAL, INK_2, INK_2, INK_2, INK_2, TOMATO, TOMATO], fmt='"€"0.00', maxv=9)
stat(s, 8.6, 1.9, 4.2, "€64k", "net contribution on €228k platform revenue (≈ €5.20 per order)", color=INK)
stat(s, 8.6, 3.75, 4.2, "3,970", "of 12,402 delivered orders were loss-making (32%)", color=TOMATO)
text(s, 8.6, 5.6, 4.2, 1.1, "Courier pay is the largest cost: €129k, 57% of platform revenue.", size=15,
     color=INK, italic=True)
notes(s, "Net contribution = commission at the contract rate valid on the order date + delivery fee − courier cost "
         "− platform-funded promo − approved refunds. Indian and Thai earn less than half of Burger per order.")

# ---------------------------------------------------------------- 9. Delays
s = prs.slides.add_slide(BLANK)
header(s, "Late orders are a transit problem, not a kitchen one", "Blind spot 2  ·  Delivery delays", 9)
bar_chart(s, 0.6, 1.8, 6.2, 4.9, ["Slow transit (> 30 min)", "Slow kitchen (> 10 min over avg)"],
          [82, 31], "Share of late orders with each driver (%)", [TOMATO, INK_2], fmt='0"%"', maxv=100)
bar_chart(s, 7.0, 1.8, 5.75, 3.1, ["Porto", "Coimbra", "Braga", "Lisbon"], [17.8, 16.0, 15.9, 12.9],
          "Late orders by city (%)", [TOMATO, INK_2, INK_2, TEAL], fmt='0.0"%"', maxv=22)
text(s, 7.0, 5.15, 5.75, 1.6, [
    [("15.5% ", {"bold": True, "color": TOMATO, "size": 16}),
     ("of delivered orders take over 60 minutes.", {"size": 16})],
    [("Peak hours are not worse: ", {"bold": True, "size": 16})],
    [("14.7% late at peak vs 15.8% outside peak.", {"size": 16})],
], size=16)
notes(s, "Median delivery is 48 minutes: 23 to pickup, 25 in transit. A late order can have both drivers, so the "
         "shares add to more than 100%. 81% of orders have no matching shift record, yet they are not later: the "
         "shift sheet is a roster-tracking gap, not a cause of delay.")

# ---------------------------------------------------------------- 10. Promos
s = prs.slides.add_slide(BLANK)
header(s, "Promos give away margin without bringing customers back",
       "Blind spot 3  ·  Promotions and funnel", 10)
bar_chart(s, 0.6, 1.8, 7.4, 4.9, ["No promo", "SAVE20", "WELCOME15", "LUNCH10", "WEEKEND5", "VIP25"],
          [6.90, 1.28, 0.84, 0.71, 0.16, 0.08], "Net contribution per delivered order (€)",
          [TEAL, INK_2, INK_2, INK_2, TOMATO, TOMATO], fmt='"€"0.00', maxv=8.5)
stat(s, 8.6, 1.9, 4.2, "82–86%", "30-day repeat rate for promo users, vs 84% without a promo", color=TOMATO,
     big_size=44)
stat(s, 8.6, 3.75, 4.2, "€20.9k", "spent on promo discounts in October across 3,403 orders", color=INK, big_size=44)
text(s, 8.6, 5.6, 4.2, 1.1, "Funnel: every session reached checkout, so the app data shows no drop-off "
     "to fix yet.", size=14, color=GREY, italic=True)
notes(s, "Repeat = same customer places another delivered order within 30 days. Promo customers come back at the same "
         "rate as everyone else, so the discounts mostly subsidise orders that would have happened anyway. "
         "The funnel mart is built and will show drop-off once the app logs abandoned sessions.")

# ---------------------------------------------------------------- 11. Recommendations
s = prs.slides.add_slide(BLANK)
header(s, "Recommendations", "What to do next", 11)
recs = [
    ("Reprice low-margin cuisines", "Review commission and delivery fees for Indian and Thai partners; "
     "target the 32% of loss-making orders first.", TOMATO),
    ("Pause VIP25 and WEEKEND5", "They break even and don't lift repeat orders. Test smaller, targeted offers "
     "and measure with the promo mart.", TOMATO),
    ("Attack transit time", "Batch and route by distance, start with Porto. Kitchens and peak hours are not "
     "the bottleneck.", INK_2),
    ("Fix the shift roster", "Record every courier shift so courier cost and coverage can be measured, "
     "not estimated.", TEAL),
]
for i, (h_, b_, col) in enumerate(recs):
    y = 1.85 + i * 1.25
    c = box(s, 0.6, y, 0.8, 0.8, col, shape=MSO_SHAPE.OVAL)
    label_in(c, (str(i + 1), {"size": 22, "bold": True}))
    text(s, 1.7, y + 0.02, 11, 0.45, h_, size=20, bold=True, font=HEAD)
    text(s, 1.7, y + 0.5, 11, 0.6, b_, size=15, color=GREY)
notes(s, "Each recommendation is measurable in the marts that already refresh daily.")

# ---------------------------------------------------------------- 12. Limitations + next steps
s = prs.slides.add_slide(BLANK)
bg(s, INK)
text(s, 0.6, 0.45, 12, 0.3, "LIMITATIONS AND NEXT STEPS", size=12, color=TOMATO, bold=True)
text(s, 0.6, 0.75, 12, 0.8, "Honest about what is not done yet", size=32, color=WHITE, bold=True, font=HEAD)
left = [("IAM not applied:", "the course account denies IAM writes; the Terraform code is ready behind a flag."),
        ("Python loader:", "used instead of a Snowflake storage integration, which needs an IAM role."),
        ("Snowflake region:", "Zurich; the lake is in Frankfurt (allowed by the brief)."),
        ("Source data:", "October 2026 only; the funnel has no abandoned sessions.")]
right = [("Apply IAM", "and switch the load to COPY INTO via a storage integration."),
         ("Dashboards", "on the four business marts for leadership."),
         ("Complete shift data", "to replace estimated courier cost with actual pay."),
         ("More tests", "and alert routing to an on-call channel.")]
text(s, 0.6, 1.9, 5.8, 0.4, "Limitations", size=18, bold=True, color=TOMATO)
bullets(s, 0.6, 2.45, 5.8, 4.2, left, size=15, color=WHITE, gap=12)
text(s, 7.0, 1.9, 5.8, 0.4, "Next steps", size=18, bold=True, color=TEAL)
bullets(s, 7.0, 2.45, 5.8, 4.2, right, size=15, color=WHITE, gap=12)
text(s, 0.6, 6.85, 12, 0.35, "Thank you  ·  Questions?", size=16, color=RGBColor(0xC9, 0xD6, 0xE8), bold=True)
text(s, 11.73, 7.0, 1.0, 0.25, f"{TOTAL} / {TOTAL}", size=10, color=RGBColor(0xC9, 0xD6, 0xE8), align=PP_ALIGN.RIGHT)
notes(s, "Close with limitations stated plainly, then next steps.")

prs.save(OUT)
print("saved", OUT)
