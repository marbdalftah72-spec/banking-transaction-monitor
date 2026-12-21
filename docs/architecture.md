# Architecture

## Layers
1. **Domain** (`models`, `money`, `validation`, `errors`, `utils`, `config`) — pure, no I/O.
2. **Services** (`accounts`, `transactions`, `screening`, `alerts`, `cases`) — business rules over a `Store`.
3. **Monitoring** (`rules`, `scoring`) — pure rule functions evaluated at posting time.
4. **Insight** (`analytics`, `reporting`) — read-only aggregation and export.
5. **Interfaces** (`api`, `cli`) — Pythonic facade, REST-like dispatch, argparse CLI.
6. **Persistence** (`store`, `audit`) — atomic JSON save (temp file + rename), hash-chained audit.

## Posting flow
Validate → check account status/funds/daily KYC limit → evaluate rules against
history → hold (watchlist / high-risk country) or post and update balance →
create alert if score ≥ threshold → append audit entry.

## Invariants
- Money is `Decimal`, quantized to cents; cross-currency posts convert into the account currency.
- Held transactions do not move the balance until `release_hold`.
- Reversals undo the original signed effect and mark it `reversed`.
- Audit entries form a SHA-256 chain; any edit breaks `verify()`.
- Duplicate references per account are rejected (idempotency guard).
