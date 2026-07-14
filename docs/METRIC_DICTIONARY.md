# Metric Dictionary

| Metric | Definition | Validated value |
|---|---|---:|
| Total customers | Distinct CLIENTNUM records | 10,127 |
| Observed attrited customers | Customers labeled `Attrited Customer` | 1,627 |
| Observed attrition rate | Attrited customers / total customers | 16.1% |
| Transaction-count gap | 1 - attrited mean transaction count / existing mean | 34.6% lower |
| Transaction-amount gap | 1 - attrited mean transaction amount / existing mean | 33.5% lower |
| Highest-risk 20% | Customers above the 80th percentile of out-of-fold risk score | 2,026 |
| Attrition capture | Observed attritions in highest-risk 20% / all observed attritions | 94.7% |
| Lift | Highest-risk observed attrition rate / portfolio observed attrition rate | 4.7x |
| High-risk/high-value audience | Highest-risk 20% and value index >= 70th percentile | 279 |

`Observed attrition` is source status, not future churn. `Customer value index` combines the percentile rank of transaction amount (60%) and credit limit (40%). `Risk score` is an out-of-fold classification probability generated from the static snapshot.

