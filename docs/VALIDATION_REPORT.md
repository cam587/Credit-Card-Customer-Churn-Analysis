# Validation Report

## Overall assessment: Share with caveats

The descriptive findings, SQL/Python KPI reconciliation, customer segments, and dashboard outputs are ready for portfolio use. The classification model is suitable as a risk-ranking demonstration, but not as a production churn forecast.

## Methodology review

- Controlling source: preserved `BankChurners.csv` snapshot.
- Grain: one row per unique CLIENTNUM; 10,127 rows and 10,127 distinct IDs.
- Target: binary observed Attrition_Flag.
- Leakage control: both supplied Naive Bayes classifier-output fields were removed; CLIENTNUM was excluded from model predictors.
- Validation: stratified holdout comparison plus five-fold out-of-fold scoring.
- Reconciliation: Python and SQLite agree exactly on customer count, attrited count, attrition rate, and status-level transaction averages.

## Data-quality findings

- No missing cells, exact duplicates, or duplicate CLIENTNUM values.
- Credit limits are positive; utilization is bounded from zero to one; transaction counts are non-negative.
- `Unknown` is a valid source category in several demographic fields and was retained rather than imputed.
- The file has no observation or outcome dates. Freshness, trend, drift, and out-of-time performance cannot be assessed.

## Required caveats

- The data is a public Kaggle portfolio and is not Capital One customer data.
- Cross-sectional behavior may be contemporaneous with attrition; association is not causation.
- High model performance may not persist in future periods or a different bank portfolio.
- Offer effectiveness and campaign ROI cannot be estimated without treatment, response, cost, and customer-value outcomes.
- Production use requires temporal feature snapshots, an outcome window, out-of-time validation, model-risk/compliance review, and ongoing monitoring.

