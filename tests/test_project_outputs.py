"""High-value reconciliation and completeness checks for project deliverables."""

import json
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def test_headline_metrics_reconcile():
    metrics = json.loads((ROOT / "reports" / "key_metrics.json").read_text())
    with sqlite3.connect(ROOT / "data" / "processed" / "credit_card_churn.sqlite") as con:
        row = con.execute("SELECT COUNT(*), SUM(attrited), AVG(attrited) FROM customer_churn").fetchone()
    assert row[0] == metrics["total_customers"] == 10127
    assert row[1] == metrics["attrited_customers"] == 1627
    assert abs(row[2] - metrics["attrition_rate"]) < 1e-12


def test_customer_grain_and_leakage_controls():
    df = pd.read_csv(ROOT / "data" / "processed" / "customer_churn_analysis.csv")
    assert len(df) == df["clientnum"].nunique()
    assert not any(c.startswith("naive_bayes_classifier") for c in df.columns)
    assert df["churn_risk_score"].between(0, 1).all()


def test_required_artifacts_exist():
    required = [
        "notebooks/credit_card_churn_analysis.ipynb",
        "sql/01_schema_and_quality.sql",
        "sql/02_business_analysis.sql",
        "power_bi/customer_churn_powerbi.csv",
        "power_bi/measures.dax",
        "power_bi/POWER_BI_BUILD_GUIDE.md",
        "docs/VALIDATION_REPORT.md",
        "docs/RESUME_BULLETS.md",
        "presentation/Credit_Card_Customer_Attrition_Retention_Strategy.pptx",
    ]
    assert all((ROOT / path).exists() and (ROOT / path).stat().st_size > 0 for path in required)


if __name__ == "__main__":
    test_headline_metrics_reconcile()
    test_customer_grain_and_leakage_controls()
    test_required_artifacts_exist()
    print("All project checks passed.")
