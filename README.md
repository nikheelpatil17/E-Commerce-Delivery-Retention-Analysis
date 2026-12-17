# E-Commerce Delivery & Retention Analysis (SQL)

An end-to-end SQL analytics project investigating **96,470 delivered e-commerce orders** from the [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) to quantify how delivery delays affect customer review ratings, repeat purchase retention, and regional logistics performance.

## Business Problem
* Do late deliveries directly reduce customer review scores and repeat purchases?
* Which product categories and geographic states suffer the highest late-delivery rates and freight burdens?

## Technical Approach
* **ETL & Database Load (`scripts/load_olist.py`):** Loads 6 normalized CSV tables (`customers`, `orders`, `order_reviews`, `order_items`, `products`, `category_translation`) into MySQL (`olist_analytics`) via SQLAlchemy + PyMySQL, parsing datetime columns safely and adding 9 join/filter indexes.
* **Data Modeling (`sql/02_delivery_retention_analysis.sql`):**
  * Deduplicates multi-review orders using `ROW_NUMBER()` to keep only the latest review per order.
  * Materializes `olist_fact_delivery` (96,470 rows) with `DATEDIFF` transit/delay metrics, 5 delivery SLA buckets, English product categories, and freight-to-price ratios for sub-second querying.
  * Resolves Olist's `customer_id` trap by tracking repeat buyers across orders via **`customer_unique_id`**.
* **Analytical Queries (`sql/02_delivery_retention_analysis.sql`):**
  1. **SLA Bucket vs. Review Ratings** — Quantifies rating drop-off and 1-star spikes across early, on-time, slight, moderate, and severe delays.
  2. **First-Order Experience → Retention** — Compares repeat purchase rates and customer LTV for late vs. on-time first orders.
  3. **Monthly Acquisition Cohort Matrix (`M0–M3`)** — Tracks active customer retention from 2017-01 through 2018-05.
  4. **Category Bottlenecks** — Identifies English product categories (`>=500` orders) with the highest late rates and transit times.
  5. **Geographic Bottlenecks** — Pinpoints states with severe delivery latency (e.g., **MA**: 17.43% late rate, 3.83 avg review score; **RJ**: 12,350 orders, 12.11% late rate).

## Repository Structure
* `sql/` — Database setup and full analytical SQL script (`01_schema_and_load.sql`, `02_delivery_retention_analysis.sql`).
* `scripts/` — Python MySQL bulk loader (`load_olist.py`).
* `results/` — Exported CSV result grids from the 5 core analytical queries.

## How to Reproduce
1. Download the dataset from Kaggle and extract the CSVs into the project root.
2. Create the `olist_analytics` database in MySQL (`sql/01_schema_and_load.sql`).
3. Update your MySQL password in `scripts/load_olist.py` and run it to load all 6 tables and indexes.
4. Execute `sql/02_delivery_retention_analysis.sql` in MySQL Workbench.