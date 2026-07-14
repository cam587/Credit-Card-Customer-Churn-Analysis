"""End-to-end analysis pipeline for the Credit Card Customer Churn project.

Reads the preserved Kaggle CSV, validates and cleans it, creates a DuckDB database,
runs descriptive analysis, trains interpretable churn classifiers, produces
Power BI-ready outputs, and writes validated metrics/charts for downstream docs.
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

import sqlite3
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.compose import ColumnTransformer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.ensemble import RandomForestClassifier


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "source" / "BankChurners.csv"
PROCESSED = ROOT / "data" / "processed"
DICTIONARY = ROOT / "data" / "data_dictionary"
REPORTS = ROOT / "reports"
IMAGES = ROOT / "images"
SQL_DIR = ROOT / "sql"
RANDOM_STATE = 42


def snake_case(value: str) -> str:
    value = re.sub(r"[^A-Za-z0-9]+", "_", value).strip("_")
    return re.sub(r"(?<!^)(?=[A-Z])", "_", value).lower().replace("__", "_")


def ensure_directories() -> None:
    for path in (PROCESSED, DICTIONARY, REPORTS, IMAGES, SQL_DIR):
        path.mkdir(parents=True, exist_ok=True)


def load_and_clean() -> tuple[pd.DataFrame, pd.DataFrame]:
    raw = pd.read_csv(RAW)
    clean = raw.copy()
    clean.columns = [snake_case(c) for c in clean.columns]
    clean = clean.rename(columns={"c_l_i_e_n_t_n_u_m": "clientnum"})

    leakage_cols = [c for c in clean.columns if c.startswith("naive_bayes_classifier")]
    clean = clean.drop(columns=leakage_cols)
    clean["attrited"] = (clean["attrition_flag"] == "Attrited Customer").astype("int8")
    clean["age_band"] = pd.cut(
        clean["customer_age"],
        bins=[0, 39, 49, 59, np.inf],
        labels=["Under 40", "40-49", "50-59", "60+"],
    ).astype(str)
    clean["inactive_band"] = pd.cut(
        clean["months_inactive_12_mon"],
        bins=[-1, 1, 2, 3, np.inf],
        labels=["0-1 months", "2 months", "3 months", "4+ months"],
    ).astype(str)
    clean["transaction_count_band"] = pd.qcut(
        clean["total_trans_ct"], 4, labels=["Low", "Lower-mid", "Upper-mid", "High"]
    ).astype(str)
    clean["utilization_band"] = pd.cut(
        clean["avg_utilization_ratio"],
        bins=[-0.001, 0.10, 0.30, 0.50, 1.0],
        labels=["0-10%", "10-30%", "30-50%", "50%+"],
    ).astype(str)
    clean["customer_value_index"] = (
        clean["total_trans_amt"].rank(pct=True) * 0.6
        + clean["credit_limit"].rank(pct=True) * 0.4
    )
    return raw, clean


def data_quality_profile(raw: pd.DataFrame, clean: pd.DataFrame) -> dict:
    numeric = raw.select_dtypes(include=np.number)
    categorical = raw.select_dtypes(exclude=np.number)
    profile = {
        "source_file": str(RAW.relative_to(ROOT)),
        "rows": int(raw.shape[0]),
        "source_columns": int(raw.shape[1]),
        "analysis_columns": int(clean.shape[1]),
        "exact_duplicate_rows": int(raw.duplicated().sum()),
        "duplicate_clientnum": int(raw["CLIENTNUM"].duplicated().sum()),
        "missing_cells": int(raw.isna().sum().sum()),
        "missing_rate": float(raw.isna().mean().mean()),
        "unknown_category_cells": int(
            sum((raw[c].astype(str).str.strip().str.lower() == "unknown").sum() for c in categorical)
        ),
        "attrition_classes": raw["Attrition_Flag"].value_counts().to_dict(),
        "numeric_minimums": {k: float(v) for k, v in numeric.min().to_dict().items()},
        "numeric_maximums": {k: float(v) for k, v in numeric.max().to_dict().items()},
        "leakage_columns_removed": [c for c in raw.columns if c.startswith("Naive_Bayes_Classifier")],
        "grain": "One row per CLIENTNUM (customer)",
        "temporal_limitation": "Cross-sectional snapshot with no observation/outcome dates",
    }
    checks = [
        ("Row count is non-zero", raw.shape[0] > 0, raw.shape[0]),
        ("CLIENTNUM is unique", raw["CLIENTNUM"].is_unique, raw["CLIENTNUM"].duplicated().sum()),
        ("No exact duplicate rows", not raw.duplicated().any(), raw.duplicated().sum()),
        ("Target has exactly two classes", raw["Attrition_Flag"].nunique() == 2, raw["Attrition_Flag"].nunique()),
        ("Credit limit is positive", bool((raw["Credit_Limit"] > 0).all()), int((raw["Credit_Limit"] <= 0).sum())),
        ("Utilization ratio is within [0,1]", bool(raw["Avg_Utilization_Ratio"].between(0, 1).all()), int((~raw["Avg_Utilization_Ratio"].between(0, 1)).sum())),
        ("Transaction counts are non-negative", bool((raw["Total_Trans_Ct"] >= 0).all()), int((raw["Total_Trans_Ct"] < 0).sum())),
        ("No model-output leakage fields retained", not any(c.startswith("naive_bayes_classifier") for c in clean.columns), len(profile["leakage_columns_removed"])),
    ]
    pd.DataFrame(checks, columns=["check", "passed", "evidence_count_or_value"]).to_csv(
        REPORTS / "data_quality_checks.csv", index=False
    )
    (REPORTS / "data_quality_profile.json").write_text(json.dumps(profile, indent=2), encoding="utf-8")
    return profile


def build_models(clean: pd.DataFrame) -> tuple[pd.DataFrame, dict, pd.DataFrame]:
    excluded = {
        "clientnum", "attrition_flag", "attrited", "age_band", "inactive_band",
        "transaction_count_band", "utilization_band", "customer_value_index",
    }
    features = [c for c in clean.columns if c not in excluded]
    X = clean[features]
    y = clean["attrited"]
    categorical = X.select_dtypes(include="object").columns.tolist()
    numeric = [c for c in X.columns if c not in categorical]
    preprocess = ColumnTransformer(
        [("numeric", StandardScaler(), numeric),
         ("categorical", OneHotEncoder(handle_unknown="ignore"), categorical)]
    )
    models = {
        "Logistic Regression": LogisticRegression(max_iter=2000, class_weight="balanced", random_state=RANDOM_STATE),
        "Random Forest": RandomForestClassifier(
            n_estimators=450, min_samples_leaf=4, class_weight="balanced_subsample",
            n_jobs=-1, random_state=RANDOM_STATE,
        ),
    }
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, stratify=y, random_state=RANDOM_STATE
    )
    rows, fitted = [], {}
    for name, estimator in models.items():
        pipe = Pipeline([("preprocess", preprocess), ("model", estimator)])
        pipe.fit(X_train, y_train)
        pred = pipe.predict(X_test)
        prob = pipe.predict_proba(X_test)[:, 1]
        rows.append({
            "model": name,
            "accuracy": accuracy_score(y_test, pred),
            "precision": precision_score(y_test, pred),
            "recall": recall_score(y_test, pred),
            "f1": f1_score(y_test, pred),
            "roc_auc": roc_auc_score(y_test, prob),
            "pr_auc": average_precision_score(y_test, prob),
            "tn": int(confusion_matrix(y_test, pred)[0, 0]),
            "fp": int(confusion_matrix(y_test, pred)[0, 1]),
            "fn": int(confusion_matrix(y_test, pred)[1, 0]),
            "tp": int(confusion_matrix(y_test, pred)[1, 1]),
        })
        fitted[name] = pipe

    results = pd.DataFrame(rows).sort_values("roc_auc", ascending=False)
    champion_name = results.iloc[0]["model"]
    champion = fitted[champion_name]
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    oof_prob = cross_val_predict(champion, X, y, cv=cv, method="predict_proba", n_jobs=-1)[:, 1]
    clean = clean.copy()
    clean["churn_risk_score"] = oof_prob
    clean["risk_percentile"] = pd.Series(oof_prob).rank(pct=True).to_numpy()
    clean["risk_tier"] = pd.cut(
        clean["risk_percentile"], bins=[0, 0.5, 0.8, 0.9, 1.0],
        labels=["Low", "Medium", "High", "Critical"], include_lowest=True,
    ).astype(str)

    top20 = clean["risk_percentile"] > 0.8
    capture = clean.loc[top20, "attrited"].sum() / clean["attrited"].sum()
    lift = clean.loc[top20, "attrited"].mean() / clean["attrited"].mean()

    perm = permutation_importance(
        champion, X_test, y_test, n_repeats=8, random_state=RANDOM_STATE,
        scoring="roc_auc", n_jobs=-1,
    )
    importance = pd.DataFrame({
        "feature": X.columns,
        "importance_mean": perm.importances_mean,
        "importance_std": perm.importances_std,
    }).sort_values("importance_mean", ascending=False)

    model_summary = {
        "champion_model": champion_name,
        "oof_roc_auc": float(roc_auc_score(y, oof_prob)),
        "oof_pr_auc": float(average_precision_score(y, oof_prob)),
        "top_20pct_churn_capture": float(capture),
        "top_20pct_lift": float(lift),
        "model_use": "Portfolio risk-ranking prototype; not production-ready",
    }
    results.to_csv(REPORTS / "model_comparison.csv", index=False)
    importance.to_csv(REPORTS / "feature_importance.csv", index=False)
    (REPORTS / "model_summary.json").write_text(json.dumps(model_summary, indent=2), encoding="utf-8")
    return clean, model_summary, importance


def add_segments(clean: pd.DataFrame) -> pd.DataFrame:
    high_value = clean["customer_value_index"] >= 0.70
    top_risk = clean["risk_percentile"] > 0.80
    disengaged = (clean["months_inactive_12_mon"] >= 3) & (clean["total_trans_ct"] <= clean["total_trans_ct"].median())
    declining = (clean["total_ct_chng_q4_q1"] < clean["total_ct_chng_q4_q1"].median()) | (clean["total_amt_chng_q4_q1"] < clean["total_amt_chng_q4_q1"].median())
    few_relationships = clean["total_relationship_count"] <= 2
    conditions = [
        top_risk & high_value,
        top_risk & disengaged,
        top_risk & declining,
        top_risk & few_relationships,
        top_risk,
        high_value,
    ]
    labels = [
        "Priority save: high risk / high value",
        "Reactivation: inactive / low activity",
        "Engagement recovery: declining activity",
        "Relationship deepening: few products",
        "Digital retention: other high risk",
        "Protect: high value / lower risk",
    ]
    clean = clean.copy()
    clean["retention_segment"] = np.select(conditions, labels, default="Maintain: standard engagement")
    action_map = {
        labels[0]: "Personalized save offer and priority outreach",
        labels[1]: "Low-cost reactivation message plus limited-time reward",
        labels[2]: "Spend-category incentive tied to prior activity",
        labels[3]: "Needs-based relationship review; avoid indiscriminate cross-sell",
        labels[4]: "Digital retention journey and preference check",
        labels[5]: "Recognition benefits and proactive service",
        "Maintain: standard engagement": "Business-as-usual engagement; hold out from costly offers",
    }
    clean["recommended_action"] = clean["retention_segment"].map(action_map)
    return clean


def summary_table(clean: pd.DataFrame, dimension: str) -> pd.DataFrame:
    return (
        clean.groupby(dimension, observed=True)
        .agg(customers=("clientnum", "count"), attrited_customers=("attrited", "sum"), attrition_rate=("attrited", "mean"))
        .assign(customer_share=lambda x: x["customers"] / len(clean))
        .reset_index()
        .sort_values("attrition_rate", ascending=False)
    )


def descriptive_outputs(clean: pd.DataFrame, model_summary: dict) -> dict:
    attrited = clean[clean["attrited"] == 1]
    existing = clean[clean["attrited"] == 0]
    top20 = clean["risk_percentile"] > 0.8
    high_value_top20 = top20 & (clean["customer_value_index"] >= 0.70)
    metrics = {
        "total_customers": int(len(clean)),
        "attrited_customers": int(clean["attrited"].sum()),
        "existing_customers": int((1 - clean["attrited"]).sum()),
        "attrition_rate": float(clean["attrited"].mean()),
        "attrited_avg_transaction_count": float(attrited["total_trans_ct"].mean()),
        "existing_avg_transaction_count": float(existing["total_trans_ct"].mean()),
        "transaction_count_gap_pct": float(1 - attrited["total_trans_ct"].mean() / existing["total_trans_ct"].mean()),
        "attrited_avg_transaction_amount": float(attrited["total_trans_amt"].mean()),
        "existing_avg_transaction_amount": float(existing["total_trans_amt"].mean()),
        "transaction_amount_gap_pct": float(1 - attrited["total_trans_amt"].mean() / existing["total_trans_amt"].mean()),
        "attrited_avg_inactive_months": float(attrited["months_inactive_12_mon"].mean()),
        "existing_avg_inactive_months": float(existing["months_inactive_12_mon"].mean()),
        "top_20pct_risk_customers": int(top20.sum()),
        "top_20pct_observed_attrition_rate": float(clean.loc[top20, "attrited"].mean()),
        "top_20pct_churn_capture": model_summary["top_20pct_churn_capture"],
        "top_20pct_lift": model_summary["top_20pct_lift"],
        "high_value_top_20pct_risk_customers": int(high_value_top20.sum()),
        "oof_roc_auc": model_summary["oof_roc_auc"],
        "oof_pr_auc": model_summary["oof_pr_auc"],
    }
    for dim in [
        "card_category", "income_category", "age_band", "education_level",
        "inactive_band", "transaction_count_band", "total_relationship_count",
        "risk_tier", "retention_segment",
    ]:
        summary_table(clean, dim).to_csv(REPORTS / f"attrition_by_{dim}.csv", index=False)

    segment_summary = (
        clean.groupby(["retention_segment", "recommended_action"], observed=True)
        .agg(
            customers=("clientnum", "count"),
            observed_attrited=("attrited", "sum"),
            observed_attrition_rate=("attrited", "mean"),
            avg_risk_score=("churn_risk_score", "mean"),
            avg_transaction_amount=("total_trans_amt", "mean"),
            avg_credit_limit=("credit_limit", "mean"),
        )
        .reset_index()
        .sort_values(["avg_risk_score", "customers"], ascending=[False, False])
    )
    segment_summary.to_csv(REPORTS / "retention_segment_summary.csv", index=False)
    (REPORTS / "key_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


def create_charts(clean: pd.DataFrame, importance: pd.DataFrame) -> None:
    sns.set_theme(style="whitegrid", context="talk")
    navy, blue, orange = "#16324F", "#2F80ED", "#F2994A"

    def save(name: str) -> None:
        plt.tight_layout()
        plt.savefig(IMAGES / name, dpi=180, bbox_inches="tight", facecolor="white")
        plt.close()

    inactive = summary_table(clean, "inactive_band")
    order = ["0-1 months", "2 months", "3 months", "4+ months"]
    inactive["inactive_band"] = pd.Categorical(inactive["inactive_band"], order, ordered=True)
    inactive = inactive.sort_values("inactive_band")
    plt.figure(figsize=(9, 5))
    sns.barplot(data=inactive, x="inactive_band", y="attrition_rate", color=orange)
    plt.gca().yaxis.set_major_formatter(lambda x, _: f"{x:.0%}")
    plt.title("Attrition rises with customer inactivity")
    plt.xlabel("Inactive months in prior 12 months"); plt.ylabel("Observed attrition rate")
    save("attrition_by_inactivity.png")

    tx = summary_table(clean, "transaction_count_band")
    order = ["Low", "Lower-mid", "Upper-mid", "High"]
    tx["transaction_count_band"] = pd.Categorical(tx["transaction_count_band"], order, ordered=True)
    tx = tx.sort_values("transaction_count_band")
    plt.figure(figsize=(9, 5))
    sns.barplot(data=tx, x="transaction_count_band", y="attrition_rate", color=blue)
    plt.gca().yaxis.set_major_formatter(lambda x, _: f"{x:.0%}")
    plt.title("Low transaction activity identifies the largest risk gap")
    plt.xlabel("Transaction count quartile"); plt.ylabel("Observed attrition rate")
    save("attrition_by_transaction_count.png")

    risk = summary_table(clean, "risk_tier")
    order = ["Low", "Medium", "High", "Critical"]
    risk["risk_tier"] = pd.Categorical(risk["risk_tier"], order, ordered=True)
    risk = risk.sort_values("risk_tier")
    plt.figure(figsize=(9, 5))
    sns.barplot(data=risk, x="risk_tier", y="attrition_rate", palette=["#A7D8F0", "#5DADE2", orange, "#C0392B"], hue="risk_tier", legend=False)
    plt.gca().yaxis.set_major_formatter(lambda x, _: f"{x:.0%}")
    plt.title("Risk tiers concentrate observed attrition")
    plt.xlabel("Cross-validated risk tier"); plt.ylabel("Observed attrition rate")
    save("attrition_by_risk_tier.png")

    imp = importance.head(10).sort_values("importance_mean")
    plt.figure(figsize=(9, 6))
    plt.barh(imp["feature"].str.replace("_", " ").str.title(), imp["importance_mean"], color=navy)
    plt.title("Transaction behavior dominates model importance")
    plt.xlabel("Decrease in ROC-AUC after feature permutation"); plt.ylabel("")
    save("model_feature_importance.png")


def create_sqlite(clean: pd.DataFrame) -> None:
    db_path = PROCESSED / "credit_card_churn.sqlite"
    with sqlite3.connect(db_path) as con:
        clean.to_sql("customer_churn", con, if_exists="replace", index=False)
        con.execute("DROP VIEW IF EXISTS vw_executive_kpis")
        con.execute("CREATE VIEW vw_executive_kpis AS SELECT COUNT(*) total_customers, SUM(attrited) attrited_customers, AVG(attrited) attrition_rate, AVG(total_trans_ct) avg_transaction_count, AVG(total_trans_amt) avg_transaction_amount FROM customer_churn")


def create_dictionary(raw: pd.DataFrame, clean: pd.DataFrame) -> None:
    descriptions = {
        "clientnum": "Anonymized customer identifier",
        "attrition_flag": "Observed customer status in the source snapshot",
        "attrited": "Binary analytical target: 1 attrited, 0 existing",
        "churn_risk_score": "Out-of-fold predicted attrition probability from champion model",
        "risk_percentile": "Percentile rank of churn risk score",
        "risk_tier": "Risk grouping derived from score percentile",
        "customer_value_index": "Weighted percentile index: 60% transaction amount, 40% credit limit",
        "retention_segment": "Action-oriented risk/value segment",
        "recommended_action": "Proposed retention treatment for the segment",
    }
    rows = []
    for col in clean.columns:
        source_col = next((c for c in raw.columns if snake_case(c) == col), "Derived")
        rows.append({
            "column": col,
            "source_column": source_col,
            "data_type": str(clean[col].dtype),
            "description": descriptions.get(col, col.replace("_", " ").title()),
            "derived": source_col == "Derived",
            "missing_values": int(clean[col].isna().sum()),
            "distinct_values": int(clean[col].nunique(dropna=True)),
        })
    pd.DataFrame(rows).to_csv(DICTIONARY / "data_dictionary.csv", index=False)


def main() -> None:
    ensure_directories()
    raw, clean = load_and_clean()
    data_quality_profile(raw, clean)
    scored, model_summary, importance = build_models(clean)
    scored = add_segments(scored)
    metrics = descriptive_outputs(scored, model_summary)
    create_charts(scored, importance)
    create_sqlite(scored)
    create_dictionary(raw, scored)
    scored.to_csv(PROCESSED / "customer_churn_analysis.csv", index=False)
    scored.to_csv(ROOT / "power_bi" / "customer_churn_powerbi.csv", index=False)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
