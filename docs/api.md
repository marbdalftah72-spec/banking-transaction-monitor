# API-like interface

`BankingAPI.dispatch(method, path, params)` returns `(status, payload)`.

| Method | Path | Notes |
|---|---|---|
| GET | `/health` | liveness |
| POST | `/customers` | name, email, country, kyc_tier |
| GET | `/customers` | list |
| POST | `/accounts` | customer_id, number, currency, account_type |
| GET | `/accounts/{id}` | account |
| GET | `/accounts/{id}/balance` | balance |
| GET | `/accounts/{id}/statement` | transactions |
| POST | `/transactions` | account_id, tx_type, amount, … → transaction + alert + hits |
| GET | `/transactions` | search: text, category, min_usd, status |
| POST | `/transfers` | from_account_id, to_account_id, amount |
| GET | `/alerts` | list |
| POST | `/alerts/{id}/transition` | status, note |
| POST | `/cases` | title, alert_ids |
| POST | `/screen` | name → watchlist matches |
| GET | `/reports/summary` · `/reports/full` · `/reports/sar` | reporting |
| GET | `/audit/verify` | hash-chain check |

Errors return `{"error": code, "message": ...}` with 404/409/422/403 as appropriate.
