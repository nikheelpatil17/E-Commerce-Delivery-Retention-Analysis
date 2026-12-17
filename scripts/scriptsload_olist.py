from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text

# Automatically points to the exact folder where python.py is saved
BASE_DIR = Path(__file__).resolve().parent

# Replace YOUR_PASSWORD with your MySQL root password
engine = create_engine("mysql+pymysql://root:1705@localhost:3306/olist_analytics")

tables_to_load = {
    "customers": "olist_customers_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "products": "olist_products_dataset.csv",
    "category_translation": "product_category_name_translation.csv"
}

date_cols = {
    "orders": [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date"
    ],
    "order_reviews": ["review_creation_date", "review_answer_timestamp"],
    "order_items": ["shipping_limit_date"]
}

for table_name, file_name in tables_to_load.items():
    csv_path = BASE_DIR / file_name
    df = pd.read_csv(csv_path)
    
    if table_name in date_cols:
        for col in date_cols[table_name]:
            df[col] = pd.to_datetime(df[col], errors="coerce")
            
    df.to_sql(table_name, con=engine, if_exists="replace", index=False, chunksize=5000)
    print(f"Loaded {table_name:<22} -> {len(df):>7,} rows")

index_queries = [
    "CREATE INDEX idx_orders_order_id ON orders(order_id(50));",
    "CREATE INDEX idx_orders_cust_id ON orders(customer_id(50));",
    "CREATE INDEX idx_orders_status ON orders(order_status(20));",
    "CREATE INDEX idx_cust_cust_id ON customers(customer_id(50));",
    "CREATE INDEX idx_cust_unique_id ON customers(customer_unique_id(50));",
    "CREATE INDEX idx_rev_order_id ON order_reviews(order_id(50));",
    "CREATE INDEX idx_items_order_id ON order_items(order_id(50));",
    "CREATE INDEX idx_items_prod_id ON order_items(product_id(50));",
    "CREATE INDEX idx_prod_prod_id ON products(product_id(50));"
]

with engine.begin() as conn:
    for q in index_queries:
        conn.execute(text(q))

print("\nAll 6 tables and indexes created successfully in olist_analytics!")