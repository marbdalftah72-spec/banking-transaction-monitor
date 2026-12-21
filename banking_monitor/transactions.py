"""Transaction posting, transfers, reversals and statements."""
from __future__ import annotations
from datetime import timedelta
from decimal import Decimal
from .config import MonitorConfig
from .errors import AccountFrozenError, InsufficientFundsError, LimitExceededError, ConflictError, ValidationError
from .models import Transaction, TxType, TxStatus, Channel, AccountStatus
from .money import convert, to_usd
from .rules import RuleEngine
from .alerts import AlertService
from .screening import ScreeningService
from .utils import parse_dt, now_utc
from .validation import valid_amount, valid_currency, valid_category, valid_country, valid_enum

class TransactionService:
    def __init__(self, store, config=None):
        self.store=store; self.config=config or MonitorConfig()
        self.screening=ScreeningService(store)
        self.engine=RuleEngine(self.config, self.screening)
        self.alerts=AlertService(store, self.config)
    def _check_account(self, account):
        if account.status==AccountStatus.FROZEN: raise AccountFrozenError(f"account frozen: {account.id}")
        if account.status==AccountStatus.CLOSED: raise AccountFrozenError(f"account closed: {account.id}")
    def _daily_debit_usd(self, account_id, when):
        day=parse_dt(when).date(); total=Decimal("0")
        for t in self.store.transactions_for(account_id):
            if not t.is_credit and t.status==TxStatus.POSTED and parse_dt(t.created_at).date()==day:
                total+=to_usd(t.amount,t.currency)
        return total
    def post(self, account_id, tx_type, amount, currency=None, channel="online", counterparty="",
             counterparty_country="", category="general", description="", created_at=None,
             reference="", actor="system", enforce_limits=True):
        account=self.store.get_account(account_id); self._check_account(account)
        customer=self.store.get_customer(account.customer_id)
        tx_type=valid_enum(tx_type,TxType,"tx_type"); channel=valid_enum(channel,Channel,"channel")
        amount=valid_amount(amount); currency=valid_currency(currency or account.currency)
        if currency!=account.currency:
            # Post in account currency at the static FX rate, keeping amount semantics clear.
            amount=convert(amount,currency,account.currency); currency=account.currency
        when=parse_dt(created_at) if created_at else now_utc()
        tx=Transaction(account_id=account.id,tx_type=tx_type,amount=amount,currency=currency,
                       channel=channel,counterparty=str(counterparty or ""),
                       counterparty_country=valid_country(counterparty_country,allow_empty=True),
                       category=valid_category(category),description=str(description or ""),
                       created_at=when,reference=str(reference or ""))
        if reference and any(t.reference==reference and t.account_id==account.id
                             for t in self.store.transactions.values()):
            raise ConflictError(f"duplicate reference: {reference}")
        if not tx.is_credit:
            if account.balance-amount < -account.overdraft_limit:
                raise InsufficientFundsError("insufficient funds including overdraft limit")
            if enforce_limits:
                projected=self._daily_debit_usd(account.id,when)+to_usd(amount,currency)
                if projected>account.daily_limit_usd:
                    raise LimitExceededError(f"daily limit USD {account.daily_limit_usd} exceeded")
        history=self.store.transactions_for(account.id)
        hits=self.engine.evaluate(account,customer,tx,history)
        # Critical watchlist / high-risk-country hits hold the transaction for review.
        if any(h.rule in ("watchlist_counterparty","high_risk_country") for h in hits):
            tx.status=TxStatus.HELD
        else:
            account.balance+=tx.signed_amount; tx.balance_after=account.balance
        account.last_activity_at=max(parse_dt(account.last_activity_at),when) if tx.status==TxStatus.POSTED else account.last_activity_at
        self.store.transactions[tx.id]=tx
        alert=self.alerts.maybe_create(tx,hits,actor=actor)
        self.store.audit.append("post","transaction",tx.id,actor,
                                f"{tx_type.value} {currency} {amount} status={tx.status.value}")
        return tx, alert, hits
    def transfer(self, from_account_id, to_account_id, amount, description="", created_at=None, actor="system"):
        if from_account_id==to_account_id: raise ValidationError("cannot transfer to same account")
        src=self.store.get_account(from_account_id); dst=self.store.get_account(to_account_id)
        debit,alert,hits=self.post(src.id,"transfer_out",amount,currency=src.currency,channel="online",
                                   counterparty=dst.number,category="transfer",
                                   description=description,created_at=created_at,actor=actor)
        if debit.status==TxStatus.HELD:
            return debit,None,alert
        credit_amount=convert(amount,src.currency,dst.currency)
        credit,_,_=self.post(dst.id,"transfer_in",credit_amount,currency=dst.currency,channel="online",
                             counterparty=src.number,category="transfer",
                             description=description,created_at=created_at,actor=actor,enforce_limits=False)
        return debit,credit,alert
    def reverse(self, transaction_id, reason="", actor="analyst"):
        original=self.store.get_transaction(transaction_id)
        if original.status==TxStatus.REVERSED: raise ConflictError("already reversed")
        if original.status!=TxStatus.POSTED: raise ConflictError(f"cannot reverse {original.status.value} transaction")
        account=self.store.get_account(original.account_id)
        reversal_type=TxType.WITHDRAWAL if original.is_credit else TxType.DEPOSIT
        tx=Transaction(account_id=account.id,tx_type=TxType.REVERSAL,amount=original.amount,
                       currency=original.currency,category=original.category,
                       description=f"Reversal of {original.id}: {reason}",reversal_of=original.id)
        # REVERSAL direction follows the original: undo its signed effect.
        account.balance-=original.signed_amount; tx.balance_after=account.balance
        original.status=TxStatus.REVERSED
        self.store.transactions[tx.id]=tx
        self.store.audit.append("reverse","transaction",original.id,actor,reason)
        return tx
    def release_hold(self, transaction_id, actor="analyst"):
        tx=self.store.get_transaction(transaction_id)
        if tx.status!=TxStatus.HELD: raise ConflictError("transaction is not held")
        account=self.store.get_account(tx.account_id); self._check_account(account)
        if not tx.is_credit and account.balance-tx.amount < -account.overdraft_limit:
            raise InsufficientFundsError("insufficient funds to release hold")
        account.balance+=tx.signed_amount; tx.balance_after=account.balance; tx.status=TxStatus.POSTED
        account.last_activity_at=parse_dt(tx.created_at)
        self.store.audit.append("release_hold","transaction",tx.id,actor); return tx
    def statement(self, account_id, start=None, end=None):
        rows=self.store.transactions_for(account_id)
        if start: rows=[t for t in rows if parse_dt(t.created_at)>=parse_dt(start)]
        if end: rows=[t for t in rows if parse_dt(t.created_at)<=parse_dt(end)]
        return rows
    def search(self, text="", category=None, min_usd=None, status=None):
        out=[]
        for t in self.store.transactions.values():
            if text and text.lower() not in (t.counterparty+" "+t.description+" "+t.reference).lower(): continue
            if category and t.category!=category: continue
            if status and t.status.value!=status: continue
            if min_usd is not None and to_usd(t.amount,t.currency)<Decimal(str(min_usd)): continue
            out.append(t)
        return sorted(out,key=lambda t:t.created_at)
