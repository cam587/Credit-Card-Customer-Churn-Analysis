-- Decision-ready KPI and segmentation queries.

-- Executive KPIs
SELECT
    COUNT(*) AS total_customers,
    SUM(attrited) AS attrited_customers,
    ROUND(100.0 * AVG(attrited), 2) AS attrition_rate_pct,
    ROUND(AVG(total_trans_ct), 2) AS avg_transaction_count,
    ROUND(AVG(total_trans_amt), 2) AS avg_transaction_amount,
    ROUND(AVG(credit_limit), 2) AS avg_credit_limit
FROM customer_churn;

-- Behavioral comparison between observed attrited and existing customers
SELECT
    attrition_flag,
    COUNT(*) AS customers,
    ROUND(AVG(months_inactive_12_mon), 2) AS avg_inactive_months,
    ROUND(AVG(total_trans_ct), 2) AS avg_transaction_count,
    ROUND(AVG(total_trans_amt), 2) AS avg_transaction_amount,
    ROUND(AVG(total_ct_chng_q4_q1), 3) AS avg_count_change_q4_q1,
    ROUND(AVG(total_amt_chng_q4_q1), 3) AS avg_amount_change_q4_q1
FROM customer_churn
GROUP BY attrition_flag;

-- Attrition by engagement bands
SELECT
    inactive_band,
    COUNT(*) AS customers,
    SUM(attrited) AS attrited_customers,
    ROUND(100.0 * AVG(attrited), 2) AS attrition_rate_pct
FROM customer_churn
GROUP BY inactive_band
ORDER BY attrition_rate_pct DESC;

SELECT
    transaction_count_band,
    COUNT(*) AS customers,
    SUM(attrited) AS attrited_customers,
    ROUND(100.0 * AVG(attrited), 2) AS attrition_rate_pct
FROM customer_churn
GROUP BY transaction_count_band
ORDER BY attrition_rate_pct DESC;

-- Risk concentration and actionable retention segments
SELECT
    risk_tier,
    COUNT(*) AS customers,
    SUM(attrited) AS observed_attrited,
    ROUND(100.0 * AVG(attrited), 2) AS observed_attrition_rate_pct,
    ROUND(AVG(churn_risk_score), 4) AS avg_risk_score
FROM customer_churn
GROUP BY risk_tier
ORDER BY avg_risk_score DESC;

SELECT
    retention_segment,
    recommended_action,
    COUNT(*) AS customers,
    SUM(attrited) AS observed_attrited,
    ROUND(100.0 * AVG(attrited), 2) AS observed_attrition_rate_pct,
    ROUND(AVG(total_trans_amt), 2) AS avg_transaction_amount,
    ROUND(AVG(credit_limit), 2) AS avg_credit_limit
FROM customer_churn
GROUP BY retention_segment, recommended_action
ORDER BY observed_attrition_rate_pct DESC, customers DESC;

-- Campaign list: highest-risk customers first, with value as a tie-breaker.
SELECT
    clientnum,
    risk_tier,
    ROUND(churn_risk_score, 4) AS churn_risk_score,
    retention_segment,
    recommended_action,
    total_trans_amt,
    credit_limit
FROM customer_churn
WHERE risk_percentile > 0.80
ORDER BY churn_risk_score DESC, customer_value_index DESC;
