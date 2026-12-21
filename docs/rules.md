# Monitoring rules

Thresholds are in `banking_monitor/config.py` (`MonitorConfig`).

| Rule | Trigger (default) | Score |
|---|---|---|
| large_amount | ≥ USD 10,000 | 35 |
| structuring | ≥3 txs in 24h at 70–100% of USD 10,000 | 50 |
| velocity_count | >10 txs in 1h | 25 |
| velocity_amount | > USD 50,000 in 24h | 30 |
| high_risk_country | counterparty in KP/IR/SY/CU (held) | 50 |
| high_risk_category | crypto/gambling/money_service/precious_metals ≥ USD 1,000 | 20 |
| watchlist_counterparty | watchlist match (held) | 60 |
| round_amount | round thousand ≥ USD 5,000 | 10 |
| night_activity | 00:00–05:00 UTC, ≥ USD 1,000 | 10 |
| dormant_reactivation | ≥180 days since activity, with history | 30 |
| possible_duplicate | same type/amount/counterparty within 10 min | 20 |
| cash_intensive | cash ≥ USD 5,000 | 20 |
| foreign_counterparty | cross-border ≥ USD 5,000 | 10 |
| new_counterparty_large | first payment ≥ USD 5,000 to a counterparty | 15 |

Scoring: strongest hit at full weight, remaining hits at half weight, capped
at 100. Alerts are created at score ≥ 40 by default. Severity: ≥75 critical,
≥50 high, ≥25 medium, else low.
