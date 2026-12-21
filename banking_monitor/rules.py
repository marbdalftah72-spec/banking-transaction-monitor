"""AML-style monitoring rules evaluated against transaction history.

Each rule is a pure function of (config, account, customer, tx, history, screening)
returning a RuleHit or None, which keeps them individually testable.
"""
from __future__ import annotations
from datetime import timedelta
from decimal import Decimal
from .models import RuleHit, Severity, TxStatus
from .money import to_usd
from .utils import parse_dt

def _usd(tx): return to_usd(tx.amount, tx.currency)
def _posted(history): return [t for t in history if t.status in (TxStatus.POSTED, TxStatus.HELD)]

def rule_large_amount(cfg, acc, cus, tx, hist, scr):
    if _usd(tx) >= cfg.large_amount_usd:
        return RuleHit("large_amount", Severity.HIGH, 35, f"USD {_usd(tx)} >= {cfg.large_amount_usd}")
def rule_structuring(cfg, acc, cus, tx, hist, scr):
    """Repeated amounts just below the reporting threshold within 24h."""
    thr=cfg.structuring_threshold_usd
    if not (thr*Decimal("0.7") <= _usd(tx) < thr): return None
    start=parse_dt(tx.created_at)-timedelta(hours=24)
    near=[t for t in _posted(hist) if start<=parse_dt(t.created_at)<=parse_dt(tx.created_at)
          and thr*Decimal("0.7")<=_usd(t)<thr]
    if len(near)+1 >= cfg.structuring_min_count:
        return RuleHit("structuring", Severity.CRITICAL, 50,
                       f"{len(near)+1} transactions just below USD {thr} in 24h")
def rule_velocity_count(cfg, acc, cus, tx, hist, scr):
    start=parse_dt(tx.created_at)-timedelta(hours=1)
    n=sum(1 for t in _posted(hist) if start<=parse_dt(t.created_at)<=parse_dt(tx.created_at))
    if n+1 > cfg.velocity_1h_count:
        return RuleHit("velocity_count", Severity.MEDIUM, 25, f"{n+1} transactions in 1h")
def rule_velocity_amount(cfg, acc, cus, tx, hist, scr):
    start=parse_dt(tx.created_at)-timedelta(hours=24)
    total=sum((_usd(t) for t in _posted(hist) if start<=parse_dt(t.created_at)<=parse_dt(tx.created_at)), Decimal("0"))+_usd(tx)
    if total > cfg.velocity_24h_amount_usd:
        return RuleHit("velocity_amount", Severity.HIGH, 30, f"USD {total} in 24h")
def rule_high_risk_country(cfg, acc, cus, tx, hist, scr):
    if tx.counterparty_country in cfg.high_risk_countries:
        return RuleHit("high_risk_country", Severity.CRITICAL, 50, f"counterparty country {tx.counterparty_country}")
def rule_high_risk_category(cfg, acc, cus, tx, hist, scr):
    if tx.category in cfg.high_risk_categories and _usd(tx)>=Decimal("1000"):
        return RuleHit("high_risk_category", Severity.MEDIUM, 20, f"category {tx.category}")
def rule_watchlist(cfg, acc, cus, tx, hist, scr):
    if tx.counterparty and scr.is_blocked(tx.counterparty):
        return RuleHit("watchlist_counterparty", Severity.CRITICAL, 60, f"counterparty matches watchlist: {tx.counterparty}")
def rule_round_amount(cfg, acc, cus, tx, hist, scr):
    usd=_usd(tx)
    if usd>=cfg.round_amount_min_usd and usd % Decimal("1000")==0:
        return RuleHit("round_amount", Severity.LOW, 10, f"round USD {usd}")
def rule_night(cfg, acc, cus, tx, hist, scr):
    hour=parse_dt(tx.created_at).hour
    if cfg.night_hours[0]<=hour<cfg.night_hours[1] and _usd(tx)>=Decimal("1000"):
        return RuleHit("night_activity", Severity.LOW, 10, f"hour {hour} UTC")
def rule_dormant(cfg, acc, cus, tx, hist, scr):
    gap=(parse_dt(tx.created_at)-parse_dt(acc.last_activity_at)).days
    # Only meaningful when there is prior history and a long silence before this tx.
    if hist and gap>=cfg.dormant_days:
        return RuleHit("dormant_reactivation", Severity.HIGH, 30, f"{gap} days since last activity")
def rule_duplicate(cfg, acc, cus, tx, hist, scr):
    window=timedelta(minutes=cfg.duplicate_window_minutes)
    for t in _posted(hist):
        if (t.tx_type==tx.tx_type and t.amount==tx.amount and t.currency==tx.currency
                and t.counterparty==tx.counterparty
                and abs(parse_dt(tx.created_at)-parse_dt(t.created_at))<=window):
            return RuleHit("possible_duplicate", Severity.MEDIUM, 20, f"similar to {t.id}")
def rule_cash_intensive(cfg, acc, cus, tx, hist, scr):
    if tx.category=="cash" and _usd(tx)>=Decimal("5000"):
        return RuleHit("cash_intensive", Severity.MEDIUM, 20, f"cash USD {_usd(tx)}")
def rule_foreign(cfg, acc, cus, tx, hist, scr):
    if tx.counterparty_country and cus and tx.counterparty_country!=cus.country and _usd(tx)>=Decimal("5000"):
        return RuleHit("foreign_counterparty", Severity.LOW, 10, f"{cus.country} -> {tx.counterparty_country}")
def rule_new_counterparty_large(cfg, acc, cus, tx, hist, scr):
    if tx.counterparty and _usd(tx)>=Decimal("5000") and not any(t.counterparty==tx.counterparty for t in hist):
        return RuleHit("new_counterparty_large", Severity.MEDIUM, 15, f"first payment to {tx.counterparty}")

ALL_RULES=[rule_large_amount,rule_structuring,rule_velocity_count,rule_velocity_amount,
 rule_high_risk_country,rule_high_risk_category,rule_watchlist,rule_round_amount,rule_night,
 rule_dormant,rule_duplicate,rule_cash_intensive,rule_foreign,rule_new_counterparty_large]

class RuleEngine:
    def __init__(self, config, screening, rules=None):
        self.config=config; self.screening=screening; self.rules=rules or ALL_RULES
    def evaluate(self, account, customer, tx, history):
        hits=[]
        for rule in self.rules:
            hit=rule(self.config, account, customer, tx, history, self.screening)
            if hit: hits.append(hit)
        return hits
