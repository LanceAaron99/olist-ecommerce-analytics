-- =====================================================================
-- 00_schema_postgres.sql
-- Optional: load the CLEAN files into PostgreSQL.
-- (python src/run_sql.py does the same thing automatically with DuckDB,
--  so you only need this if you want the data in Postgres / pgAdmin.)
--
-- Usage (psql):
--   createdb olist
--   psql -d olist -f sql/00_schema_postgres.sql
--   then run the \copy lines at the bottom from the project root folder.
-- =====================================================================

DROP TABLE IF EXISTS payments, reviews, order_items, orders, customers, products, sellers CASCADE;

CREATE TABLE customers (
    customer_id              TEXT PRIMARY KEY,
    customer_unique_id       TEXT NOT NULL,   -- one person can have many customer_ids
    customer_zip_code_prefix CHAR(5),
    customer_city            TEXT,
    customer_state           CHAR(2)
);

CREATE TABLE sellers (
    seller_id              TEXT PRIMARY KEY,
    seller_zip_code_prefix CHAR(5),
    seller_city            TEXT,
    seller_state           CHAR(2)
);

CREATE TABLE products (
    product_id                 TEXT PRIMARY KEY,
    product_name_length        NUMERIC,
    product_description_length NUMERIC,
    product_photos_qty         NUMERIC,
    product_weight_g           NUMERIC,
    product_length_cm          NUMERIC,
    product_height_cm          NUMERIC,
    product_width_cm           NUMERIC,
    category                   TEXT
);

CREATE TABLE orders (
    order_id                      TEXT PRIMARY KEY,
    customer_id                   TEXT REFERENCES customers(customer_id),
    order_status                  TEXT,
    order_purchase_timestamp      TIMESTAMP,
    order_approved_at             TIMESTAMP,
    order_delivered_carrier_date  TIMESTAMP,
    order_delivered_customer_date TIMESTAMP,
    order_estimated_delivery_date TIMESTAMP,
    has_valid_delivery            BOOLEAN,
    in_analysis_window            BOOLEAN
);

CREATE TABLE order_items (
    order_id            TEXT REFERENCES orders(order_id),
    order_item_id       INT,
    product_id          TEXT REFERENCES products(product_id),
    seller_id           TEXT REFERENCES sellers(seller_id),
    shipping_limit_date TIMESTAMP,
    price               NUMERIC(10,2),
    freight_value       NUMERIC(10,2),
    PRIMARY KEY (order_id, order_item_id)
);

CREATE TABLE payments (
    order_id             TEXT REFERENCES orders(order_id),
    payment_sequential   INT,
    payment_type         TEXT,
    payment_installments INT,
    payment_value        NUMERIC(10,2)
);

CREATE TABLE reviews (
    review_id               TEXT,
    order_id                TEXT PRIMARY KEY REFERENCES orders(order_id),
    review_score            INT CHECK (review_score BETWEEN 1 AND 5),
    review_creation_date    TIMESTAMP,
    review_answer_timestamp TIMESTAMP
);

CREATE INDEX ix_items_seller  ON order_items(seller_id);
CREATE INDEX ix_items_product ON order_items(product_id);
CREATE INDEX ix_orders_cust   ON orders(customer_id);

-- Run from the project root in psql:
-- \copy customers   FROM 'data/clean/customers.csv'   CSV HEADER
-- \copy sellers     FROM 'data/clean/sellers.csv'     CSV HEADER
-- \copy products    FROM 'data/clean/products.csv'    CSV HEADER
-- \copy orders      FROM 'data/clean/orders.csv'      CSV HEADER
-- \copy order_items FROM 'data/clean/order_items.csv' CSV HEADER
-- \copy payments    FROM 'data/clean/payments.csv'    CSV HEADER
-- \copy reviews     FROM 'data/clean/reviews.csv'     CSV HEADER
