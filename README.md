# Credit Card Customer Attrition & Retention Strategy

An end-to-end portfolio case study that uses Python, SQL, machine learning, Power BI design, and executive communication to answer: **Which credit card customers exhibit the strongest attrition signals, and what retention actions should the bank prioritize?**

## Headline findings

- The 10,127-customer snapshot contains 1,627 observed attritions: a **16.1% attrition rate**.
- Attrited customers averaged **44.9 transactions versus 68.7** for existing customers, a **34.6% gap**.
- Attrited customers averaged **$3,095 in transaction value versus $4,655**, a **33.5% gap**.
- The highest-risk 20% of cross-validated scores contains **94.7% of observed attrition**, or **4.7x lift** over the portfolio baseline.
- The action framework identifies **279 high-risk/high-value customers** for priority save outreach and **1,011 inactive/low-activity customers** for lower-cost reactivation.

## Recommendations

1. Trigger retention from behavior: declining transaction frequency/value and inactivity are more actionable than static demographics.
2. Reserve higher-cost personalized offers for high-risk/high-value customers; use digital reactivation for inactive or lower-value audiences.
3. Test treatments with randomized holdouts and measure incremental retention, transaction lift, offer cost, complaints, and opt-outs.
4. Before production use, rebuild the model with historical feature snapshots, a future outcome window, out-of-time validation, and compliance/model-risk review.

## Reproduce the project

```powershell
python -m pip install -r requirements.txt
python src/run_analysis.py
python src/build_notebook.py
```

The original ZIP and CSV are preserved in `data/raw/`. Generated analytical data is written to `data/processed/` and `power_bi/`.

## Project structure

- `src/`: reproducible Python pipeline and notebook builder
- `notebooks/`: executed reader-facing analysis
- `sql/`: data-quality and business-analysis SQL
- `reports/`: reconciled metrics, model evaluation, segment summaries, and feature importance
- `images/`: analysis figures used in the presentation
- `power_bi/`: validated import file, DAX measures, theme, and build specification
- `docs/`: metric definitions, validation, lineage, and resume bullets
- `presentation/`: final executive deck

## Responsible-use statement

This is a public Kaggle portfolio case study, not a production bank model. The source is cross-sectional, has no observation/outcome dates, and cannot establish that any retention offer will cause an improvement. Demographic fields should be used for descriptive/fairness review, not unreviewed automated decisioning.
