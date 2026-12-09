"""
Download the Brazilian E-Commerce Public Dataset by Olist (real data, ~100k orders, 2016-2018).

Official source (needs a free Kaggle login):
    https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
This script pulls an exact public mirror of the same 8 CSV files from GitHub so the
project runs with one command. Row counts are checked against the Kaggle originals.

Run:  python scripts/download_data.py
"""
from pathlib import Path
from urllib.request import urlretrieve

MIRROR = "https://raw.githubusercontent.com/spdrio/Brazilian-E-Commerce-Public-Dataset-by-Olist/master/files/"
FILES = {  # file name -> expected data rows (Kaggle original)
    "olist_orders_dataset.csv": 99_441,
    "olist_order_items_dataset.csv": 112_650,
    "olist_order_payments_dataset.csv": 103_886,
    "olist_order_reviews_dataset.csv": 100_000,  # older Kaggle version; the latest has 99,224
    "olist_customers_dataset.csv": 99_441,
    "olist_products_dataset.csv": 32_951,
    "olist_sellers_dataset.csv": 3_095,
    "product_category_name_translation.csv": 71,
}
OUT = Path(__file__).resolve().parents[1] / "data" / "raw"
OUT.mkdir(parents=True, exist_ok=True)

if __name__ == "__main__":
    import pandas as pd
    for name, expected in FILES.items():
        dest = OUT / name
        if not dest.exists():
            print(f"downloading {name} ...")
            urlretrieve(MIRROR + name, dest)
        n = len(pd.read_csv(dest))
        status = "OK" if n == expected else f"MISMATCH (expected {expected:,})"
        print(f"{name:40s} {n:>8,} rows  {status}")
