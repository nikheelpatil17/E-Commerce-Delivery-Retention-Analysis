from pathlib import Path
from urllib.parse import quote_plus
import pandas as pd
from sqlalchemy import create_engine

# Points to the project root (one level up from scripts/)
# If you save this directly in the root folder, change .parent.parent to .parent
BASE_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = BASE_DIR / "results"
RESULTS_DIR.mkdir(exist_ok=True)

# Put your actual MySQL root password here
raw_password = "1705"
encoded_password = quote_plus(raw_password)

engine = create_engine(f"mysql+pymysql://root:{encoded_password}@localhost:3306/olist_analytics")

queries = {
    "01_sla_vs_reviews.csv": """
        SELECT 
            delivery_sla_bucket,
            COUNT(*) AS total_orders,
            ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS pct_of_orders,
            ROUND(AVG(review_score), 2) AS avg_review_score,
            ROUND(SUM(CASE WHEN review_score = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(review_score), 2) AS one_star_rate_pct,
            ROUND(SUM(CASE WHEN review_score = 5 THEN 1 ELSE 0 END) * 100.0 / COUNT(review_score), 2) AS five_star_rate_pct
        FROM olist_fact_delivery
        GROUP BY delivery_sla_bucket
        ORDER BY delivery_sla_bucket;
    """,

    "02_first_order_retention.csv": """
        WITH ranked_customer_orders AS (
            SELECT 
                customer_unique_id,
                order_id,
                order_purchase_timestamp,
                is_late,
                review_score,
                ROW_NUMBER() OVER (PARTITION BY customer_unique_id ORDER BY order_purchase_timestamp ASC) AS order_seq,
                COUNT(*) OVER (PARTITION BY customer_unique_id) AS lifetime_orders,
                SUM(order_subtotal) OVER (PARTITION BY customer_unique_id) AS lifetime_revenue
            FROM olist_fact_delivery
        )
        SELECT 
            CASE WHEN is_late = 1 THEN 'First Order Late' ELSE 'First Order On-Time / Early' END AS first_order_experience,
            COUNT(*) AS unique_customers,
            SUM(CASE WHEN lifetime_orders > 1 THEN 1 ELSE 0 END) AS repeat_customers,
            ROUND(SUM(CASE WHEN lifetime_orders > 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS repeat_purchase_rate_pct,
            ROUND(AVG(review_score), 2) AS avg_first_review_score,
            ROUND(AVG(lifetime_revenue), 2) AS avg_customer_ltv
        FROM ranked_customer_orders
        WHERE order_seq = 1
        GROUP BY first_order_experience;
    """,

    "03_monthly_cohorts.csv": """
        WITH customer_cohorts AS (
            SELECT 
                customer_unique_id,
                DATE_FORMAT(MIN(order_purchase_timestamp), '%%Y-%%m-01') AS cohort_month
            FROM olist_fact_delivery
            GROUP BY customer_unique_id
        ),
        cohort_activity AS (
            SELECT 
                cc.cohort_month,
                TIMESTAMPDIFF(MONTH, cc.cohort_month, DATE_FORMAT(v.order_purchase_timestamp, '%%Y-%%m-01')) AS month_number,
                COUNT(DISTINCT v.customer_unique_id) AS active_customers
            FROM customer_cohorts cc
            JOIN olist_fact_delivery v ON cc.customer_unique_id = v.customer_unique_id
            WHERE cc.cohort_month BETWEEN '2017-01-01' AND '2018-05-01'
            GROUP BY cc.cohort_month, month_number
        )
        SELECT 
            cohort_month,
            MAX(CASE WHEN month_number = 0 THEN active_customers END) AS M0_users,
            ROUND(MAX(CASE WHEN month_number = 1 THEN active_customers END) * 100.0 / MAX(CASE WHEN month_number = 0 THEN active_customers END), 2) AS M1_ret_pct,
            ROUND(MAX(CASE WHEN month_number = 2 THEN active_customers END) * 100.0 / MAX(CASE WHEN month_number = 0 THEN active_customers END), 2) AS M2_ret_pct,
            ROUND(MAX(CASE WHEN month_number = 3 THEN active_customers END) * 100.0 / MAX(CASE WHEN month_number = 0 THEN active_customers END), 2) AS M3_ret_pct
        FROM cohort_activity
        GROUP BY cohort_month
        ORDER BY cohort_month;
    """,

    "04_category_bottlenecks.csv": """
        SELECT 
            primary_category,
            COUNT(*) AS delivered_orders,
            ROUND(AVG(actual_transit_days), 1) AS avg_transit_days,
            ROUND(AVG(is_late) * 100, 2) AS late_rate_pct,
            ROUND(AVG(review_score), 2) AS avg_review_score,
            ROUND(AVG(freight_to_price_pct), 1) AS avg_freight_burden_pct
        FROM olist_fact_delivery
        GROUP BY primary_category
        HAVING COUNT(*) >= 500
        ORDER BY late_rate_pct DESC
        LIMIT 12;
    """,

    "05_state_bottlenecks.csv": """
        SELECT 
            customer_state,
            COUNT(*) AS delivered_orders,
            ROUND(AVG(actual_transit_days), 1) AS avg_transit_days,
            ROUND(AVG(is_late) * 100, 2) AS late_delivery_rate_pct,
            ROUND(AVG(review_score), 2) AS avg_review_score,
            ROUND(AVG(freight_to_price_pct), 1) AS avg_freight_burden_pct
        FROM olist_fact_delivery
        GROUP BY customer_state
        HAVING COUNT(*) >= 500
        ORDER BY late_delivery_rate_pct DESC;
    """
}

for filename, sql in queries.items():
    df = pd.read_sql(sql, con=engine)
    out_path = RESULTS_DIR / filename
    df.to_csv(out_path, index=False)
    print(f"Exported {filename:<30} -> {len(df):>2} rows")

print("\nAll 5 result CSVs saved in:", RESULTS_DIR)