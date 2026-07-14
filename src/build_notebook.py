"""Create and execute the reader-facing analysis notebook."""

from pathlib import Path
import json

import nbformat as nbf
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "notebooks" / "credit_card_churn_analysis.ipynb"


def md(text):
    return nbf.v4.new_markdown_cell(text)


def code(text):
    return nbf.v4.new_code_cell(text)


metrics = json.loads((ROOT / "reports" / "key_metrics.json").read_text())

nb = nbf.v4.new_notebook()
nb["metadata"]["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
nb["metadata"]["language_info"] = {"name": "python", "version": "3.12"}
nb["cells"] = [
    md(f"""# Credit Card Customer Attrition & Retention Strategy

## tl;dr

- The source contains **{metrics['total_customers']:,} unique customers** and **{metrics['attrited_customers']:,} observed attritions**, a **{metrics['attrition_rate']:.1%} attrition rate**.
- Attrited customers averaged **{metrics['transaction_count_gap_pct']:.1%} fewer transactions** and **{metrics['transaction_amount_gap_pct']:.1%} lower transaction value** than existing customers.
- A cross-validated risk-ranking prototype places **{metrics['top_20pct_churn_capture']:.1%} of observed attrition in the highest-risk 20%** of customers (**{metrics['top_20pct_lift']:.1f}x lift**).
- Recommended action: prioritize behavior-triggered retention, beginning with the high-risk/high-value and inactive/low-activity segments, and validate offers through randomized holdout tests.

**Important limitation:** this is a cross-sectional Kaggle dataset. The model classifies observed status; it does not establish future causal churn prediction."""),
    md("""## Context & Methods

### Key Assumptions

- One row represents one customer, keyed by `CLIENTNUM`.
- `Attrition_Flag` is the observed binary outcome.
- The two supplied `Naive_Bayes_Classifier...` fields are excluded as model-output leakage.
- Demographic fields are retained for descriptive/fairness review, not for automated adverse action.
- Risk scores are out-of-fold probabilities from five-fold stratified cross-validation.

The pipeline combines Python for validation, feature engineering, segmentation, modeling, and visualization with SQLite for independent KPI reconciliation."""),
    code("""from pathlib import Path
import json, sqlite3
import pandas as pd

ROOT = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()
DATA = ROOT / 'data' / 'processed' / 'customer_churn_analysis.csv'
df = pd.read_csv(DATA)
metrics = json.loads((ROOT / 'reports' / 'key_metrics.json').read_text())
df.shape, metrics"""),
    md("## Data"),
    code("""quality = pd.read_csv(ROOT / 'reports' / 'data_quality_checks.csv')
quality"""),
    code("""df[['clientnum','attrition_flag','customer_age','total_trans_ct','total_trans_amt','churn_risk_score','risk_tier','retention_segment']].head()"""),
    md("## Results"),
    code("""status = (df.groupby('attrition_flag')
          .agg(customers=('clientnum','count'),
               avg_transactions=('total_trans_ct','mean'),
               avg_transaction_amount=('total_trans_amt','mean'),
               avg_inactive_months=('months_inactive_12_mon','mean')))
status.round(2)"""),
    code("""risk = (df.groupby('risk_tier')
        .agg(customers=('clientnum','count'), observed_attritions=('attrited','sum'),
             observed_attrition_rate=('attrited','mean'), avg_risk=('churn_risk_score','mean'))
        .sort_values('avg_risk'))
risk.round(4)"""),
    code("""segments = pd.read_csv(ROOT / 'reports' / 'retention_segment_summary.csv')
segments[['retention_segment','customers','observed_attrition_rate','avg_transaction_amount','recommended_action']]"""),
    md("### SQL reconciliation"),
    code("""with sqlite3.connect(ROOT / 'data' / 'processed' / 'credit_card_churn.sqlite') as con:
    sql_check = pd.read_sql_query('''
        SELECT COUNT(*) total_customers, SUM(attrited) attrited_customers,
               AVG(attrited) attrition_rate,
               AVG(CASE WHEN attrited=1 THEN total_trans_ct END) attrited_avg_transaction_count,
               AVG(CASE WHEN attrited=0 THEN total_trans_ct END) existing_avg_transaction_count
        FROM customer_churn
    ''', con)
sql_check"""),
    code("""assert int(sql_check.loc[0,'total_customers']) == metrics['total_customers']
assert int(sql_check.loc[0,'attrited_customers']) == metrics['attrited_customers']
assert abs(sql_check.loc[0,'attrition_rate'] - metrics['attrition_rate']) < 1e-12
print('Python and SQLite headline KPIs reconcile exactly.')"""),
    md("## Takeaways\n\n1. **Engagement is the primary actionable signal.** Lower transaction frequency and value distinguish attrited customers more clearly than static profile characteristics.\n2. **A narrow audience captures most observed attrition.** The highest-risk 20% is the right starting point for campaign design, subject to time-based validation.\n3. **Retention treatment should vary by value and behavior.** High-value/high-risk customers warrant priority outreach; inactive customers can begin with lower-cost digital reactivation.\n4. **Measure incrementality.** Use treatment/control holdouts and track retention, reactivation, incremental transactions, cost per retained customer, complaints, and opt-outs."),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
nbf.write(nb, OUT)
client = NotebookClient(nb, timeout=180, kernel_name="python3", resources={"metadata": {"path": str(ROOT)}})
client.execute()
nbf.write(nb, OUT)
print(OUT)
