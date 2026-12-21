# Banking Transaction Monitor

A runnable, **Python standard-library-only** transaction-monitoring platform:
customers and accounts with KYC tiers and daily limits, transaction posting
with holds/reversals/transfers, an AML-style rule engine (structuring,
velocity, watchlist, high-risk country/category, dormancy, duplicates, …),
risk scoring, alert and investigation-case lifecycles, analytics, reporting
(including a SAR-style internal extract and CSV/JSON export), a tamper-evident
hash-chained audit log, JSON persistence, a REST-like API facade, and a CLI.

> Demo/educational system. FX rates and watchlist entries are illustrative
> static examples, not live market or sanctions data. The SAR-style report is
> an internal review extract, not a regulatory filing.

## Quick start

```bash
cd project38-banking-transaction-monitor
python3 -m banking_monitor --db demo.json demo
python3 -m banking_monitor --db demo.json report
python3 -m banking_monitor --db demo.json list-alerts
python3 -m banking_monitor --db demo.json sar
python3 -m banking_monitor --db demo.json export-csv
python3 -m banking_monitor --db demo.json audit-verify
```

No installation or dependencies are required (Python 3.10+).

## CLI workflow

```bash
python3 -m banking_monitor --db bank.json add-customer --name "Ada Example" --email ada@example.com --country GB --kyc-tier enhanced
python3 -m banking_monitor --db bank.json add-account --customer-id cus_... --base 100200300 --currency USD
python3 -m banking_monitor --db bank.json post --account-id acc_... --type deposit --amount 50000 --category salary
python3 -m banking_monitor --db bank.json post --account-id acc_... --type payment --amount 9500 --counterparty "Recipient"
python3 -m banking_monitor --db bank.json balance --account-id acc_...
python3 -m banking_monitor --db bank.json statement --account-id acc_...
python3 -m banking_monitor --db bank.json screen --name "Some Name"
```

Account numbers must pass a Luhn check digit; `--base` derives a valid number.

## Python API

```python
from banking_monitor import BankingAPI, seed_demo
from banking_monitor.validation import make_account_number

api = BankingAPI()
cus = api.create_customer(name="Ada Example", email="ada@example.com", kyc_tier="enhanced")
acc = api.open_account(customer_id=cus["id"], number=make_account_number("100200300"))
api.post_transaction(account_id=acc["id"], tx_type="deposit", amount="80000", category="salary")
result = api.post_transaction(account_id=acc["id"], tx_type="payment", amount="15000")
print(result["hits"], result["alert"])
print(api.reports.full_report())

# REST-like dispatch (mount behind any HTTP layer):
status, payload = api.dispatch("GET", "/reports/summary")
```

See `examples/quickstart.py`.

## Architecture

| Module | Responsibility |
|---|---|
| `models` | Customer, Account, Transaction, Alert, Case, enums |
| `money` | Decimal money, currencies, static FX conversion |
| `validation` | Email/country/amount/category/account-number validation |
| `accounts` | Customer onboarding, account lifecycle, KYC limits |
| `transactions` | Posting, limits, holds, transfers, reversals, statements |
| `rules` | 14 monitoring rules (structuring, velocity, watchlist, …) |
| `scoring` | 0–100 risk score and severity bands |
| `alerts` / `cases` | Alert lifecycle and investigation cases |
| `screening` | Watchlist name screening (normalized + token similarity) |
| `analytics` | Descriptive stats, anomalies, daily series, channel mix |
| `reporting` | Summary, SAR-style extract, CSV/JSON export |
| `audit` | SHA-256 hash-chained tamper-evident audit log |
| `store` | In-memory store + atomic JSON persistence |
| `api` | Pythonic facade + REST-like `dispatch()` |
| `cli` / `demo` / `config` / `errors` / `utils` | CLI, seed data, config, errors, helpers |

Details: [docs/architecture.md](docs/architecture.md) ·
[docs/rules.md](docs/rules.md) · [docs/api.md](docs/api.md)

## Monitoring rules

Large amount, structuring (repeated just-below-threshold), velocity count and
amount, high-risk country, high-risk category, watchlist counterparty, round
amount, night activity, dormant reactivation, possible duplicate,
cash-intensive, foreign counterparty, and new-counterparty-large. Watchlist
and high-risk-country hits **hold** the transaction for review instead of
posting it. Thresholds live in `MonitorConfig`.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Author

Ammar, AI Engineer.

## License

MIT — see [LICENSE](LICENSE).


## 🖼️ Project Snapshot

<p align="center"><img src="https://capsule-render.vercel.app/api?type=waving&color=0:11998e,100:38ef7d&height=160&section=header&text=Banking%20Transaction%20Monitor&fontSize=36&fontColor=ffffff&animation=fadeIn" alt="Banking Transaction Monitor cover" width="100%"/></p>

<p align="center"><a href="https://github.com/marbdalftah72-spec/banking-transaction-monitor"><img src="https://github-readme-stats.vercel.app/api/pin/?username=marbdalftah72-spec&repo=banking-transaction-monitor&theme=tokyonight&hide_border=true" alt="Banking Transaction Monitor card"/></a></p>

<p align="center"><a href="https://marbdalftah72-spec.github.io/portfolio/">🌐 Portfolio</a> · <a href="https://github.com/marbdalftah72-spec">GitHub Profile</a></p>
