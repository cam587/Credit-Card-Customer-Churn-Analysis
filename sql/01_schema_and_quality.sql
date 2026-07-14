-- SQLite schema and quality checks for the cleaned customer-level table.
-- Database created by src/run_analysis.py: data/processed/credit_card_churn.sqlite

SELECT COUNT(*) AS row_count,
       COUNT(DISTINCT clientnum) AS unique_customers,
       COUNT(*) - COUNT(DISTINCT clientnum) AS duplicate_customer_rows
FROM customer_churn;

SELECT attrition_flag, COUNT(*) AS customers
FROM customer_churn
GROUP BY attrition_flag
ORDER BY customers DESC;

SELECT
    SUM(CASE WHEN clientnum IS NULL THEN 1 ELSE 0 END) AS missing_client_ids,
    SUM(CASE WHEN attrition_flag IS NULL THEN 1 ELSE 0 END) AS missing_attrition_labels,
    SUM(CASE WHEN avg_utilization_ratio NOT BETWEEN 0 AND 1 THEN 1 ELSE 0 END) AS invalid_utilization,
    SUM(CASE WHEN credit_limit <= 0 THEN 1 ELSE 0 END) AS invalid_credit_limits,
    SUM(CASE WHEN total_trans_ct < 0 THEN 1 ELSE 0 END) AS invalid_transaction_counts
FROM customer_churn;
