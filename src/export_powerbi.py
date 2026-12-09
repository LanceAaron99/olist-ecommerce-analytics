"""
Step 6 - Export a star schema for Power BI (powerbi/data/*.csv).

  fact_orders       one row per order (from the SQL view order_facts)
  fact_order_items  one row per item sold (seller + category analysis)
  dim_date          calendar table (mark as date table in Power BI)
  dim_product       product -> category
  dim_seller        seller -> state / city
  dim_state         Brazilian state code -> name, region (for maps)

Run:  python src/export_powerbi.py   (after run_sql.py)
"""
from pathlib import Path
import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "powerbi" / "data"
OUT.mkdir(parents=True, exist_ok=True)
con = duckdb.connect(str(ROOT / "data" / "olist.duckdb"), read_only=True)

fact_orders = con.execute("""
    SELECT order_id, customer_unique_id AS customer_key, customer_state AS state_code,
           purchase_date, order_status, counts_as_sale, n_items, n_sellers,
           ROUND(item_value, 2) AS item_value, ROUND(freight_value, 2) AS freight_value,
           main_payment_type, installments, review_score,
           delivery_days, days_vs_estimate, is_late, seller_missed_handover,
           CASE WHEN days_vs_estimate IS NULL THEN 'Not delivered'
                WHEN days_vs_estimate <= -10 THEN '1. 10+ days early'
                WHEN days_vs_estimate <= -1  THEN '2. 1-9 days early'
                WHEN days_vs_estimate = 0    THEN '3. On the day'
                WHEN days_vs_estimate <= 3   THEN '4. 1-3 days late'
                WHEN days_vs_estimate <= 7   THEN '5. 4-7 days late'
                ELSE '6. 8+ days late' END AS delivery_timing
    FROM order_facts
""").df()

fact_items = con.execute("""
    SELECT i.order_id, i.order_item_id, i.product_id, i.seller_id, f.purchase_date,
           f.customer_state AS state_code, i.price, i.freight_value, f.counts_as_sale,
           f.is_late, f.review_score,
           CASE WHEN o.order_delivered_carrier_date > i.shipping_limit_date THEN 1
                WHEN o.order_delivered_carrier_date IS NULL THEN NULL ELSE 0 END AS seller_missed_handover
    FROM order_items i
    JOIN order_facts f ON f.order_id = i.order_id
    JOIN orders o      ON o.order_id = i.order_id
""").df()

dates = pd.date_range("2017-01-01", "2018-12-31", freq="D")
dim_date = pd.DataFrame({"date": dates.date, "year": dates.year, "quarter": "Q" + dates.quarter.astype(str),
                         "month_num": dates.month, "month_name": dates.strftime("%b"),
                         "year_month": dates.strftime("%Y-%m"), "month_start": dates.to_period("M").start_time.date,
                         "weekday": dates.strftime("%a"), "is_weekend": (dates.day_of_week >= 5).astype(int)})

dim_product = con.execute("SELECT product_id, category, product_weight_g, product_photos_qty FROM products").df()
dim_product["category"] = dim_product.category.str.replace("_", " ").str.capitalize()
dim_seller = con.execute("SELECT seller_id, seller_city, seller_state FROM sellers").df()

STATES = {  # code: (name, region)
    "AC": ("Acre", "North"), "AL": ("Alagoas", "Northeast"), "AP": ("Amapa", "North"),
    "AM": ("Amazonas", "North"), "BA": ("Bahia", "Northeast"), "CE": ("Ceara", "Northeast"),
    "DF": ("Distrito Federal", "Central-West"), "ES": ("Espirito Santo", "Southeast"),
    "GO": ("Goias", "Central-West"), "MA": ("Maranhao", "Northeast"), "MT": ("Mato Grosso", "Central-West"),
    "MS": ("Mato Grosso do Sul", "Central-West"), "MG": ("Minas Gerais", "Southeast"), "PA": ("Para", "North"),
    "PB": ("Paraiba", "Northeast"), "PR": ("Parana", "South"), "PE": ("Pernambuco", "Northeast"),
    "PI": ("Piaui", "Northeast"), "RJ": ("Rio de Janeiro", "Southeast"), "RN": ("Rio Grande do Norte", "Northeast"),
    "RS": ("Rio Grande do Sul", "South"), "RO": ("Rondonia", "North"), "RR": ("Roraima", "North"),
    "SC": ("Santa Catarina", "South"), "SP": ("Sao Paulo", "Southeast"), "SE": ("Sergipe", "Northeast"),
    "TO": ("Tocantins", "North"),
}
dim_state = pd.DataFrame([(k, v[0], v[1], f"{v[0]}, Brazil") for k, v in STATES.items()],
                         columns=["state_code", "state_name", "region", "map_location"])

for name, df in dict(fact_orders=fact_orders, fact_order_items=fact_items, dim_date=dim_date,
                     dim_product=dim_product, dim_seller=dim_seller, dim_state=dim_state).items():
    df.to_csv(OUT / f"{name}.csv", index=False)
    print(f"{name:18s} {len(df):>8,} rows")