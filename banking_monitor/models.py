"""Domain models: customers, accounts, transactions, alerts, cases."""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from decimal import Decimal
from enum import Enum
from .utils import new_id, now_utc, iso, parse_dt

class AccountType(str, Enum):
    CHECKING="checking"; SAVINGS="savings"; BUSINESS="business"; LOAN="loan"
class AccountStatus(str, Enum):
    ACTIVE="active"; FROZEN="frozen"; CLOSED="closed"; DORMANT="dormant"
class TxType(str, Enum):
    DEPOSIT="deposit"; WITHDRAWAL="withdrawal"; TRANSFER_IN="transfer_in"
    TRANSFER_OUT="transfer_out"; PAYMENT="payment"; FEE="fee"; INTEREST="interest"; REVERSAL="reversal"
CREDIT_TYPES = {TxType.DEPOSIT, TxType.TRANSFER_IN, TxType.INTEREST}
class TxStatus(str, Enum):
    POSTED="posted"; PENDING="pending"; REJECTED="rejected"; REVERSED="reversed"; HELD="held"
class Channel(str, Enum):
    BRANCH="branch"; ATM="atm"; ONLINE="online"; DIGITAL="digital"; CARD="card"; WIRE="wire"; API="api"
class Severity(str, Enum):
    LOW="low"; MEDIUM="medium"; HIGH="high"; CRITICAL="critical"
class AlertStatus(str, Enum):
    OPEN="open"; ACKNOWLEDGED="acknowledged"; ESCALATED="escalated"; CLOSED="closed"; FALSE_POSITIVE="false_positive"
class CaseStatus(str, Enum):
    OPEN="open"; INVESTIGATING="investigating"; ESCALATED="escalated"; CLOSED="closed"
class KycTier(str, Enum):
    BASIC="basic"; VERIFIED="verified"; ENHANCED="enhanced"
KYC_DAILY_LIMIT_USD = {KycTier.BASIC:Decimal("2000"), KycTier.VERIFIED:Decimal("25000"), KycTier.ENHANCED:Decimal("250000")}

def _ser(obj):
    d = asdict(obj)
    for k, v in list(d.items()):
        if isinstance(v, Decimal): d[k] = str(v)
        elif hasattr(v, "isoformat"): d[k] = iso(v)
        elif isinstance(v, Enum): d[k] = v.value
    return d

@dataclass
class Customer:
    name: str; email: str; country: str = "US"; kyc_tier: KycTier = KycTier.VERIFIED
    id: str = field(default_factory=lambda: new_id("cus"))
    risk_rating: str = "standard"; created_at: object = field(default_factory=now_utc)
    def to_dict(self): return _ser(self)
    @classmethod
    def from_dict(cls, d):
        d=dict(d); d["kyc_tier"]=KycTier(d.get("kyc_tier","verified")); d["created_at"]=parse_dt(d["created_at"]); return cls(**d)

@dataclass
class Account:
    customer_id: str; number: str; currency: str = "USD"
    account_type: AccountType = AccountType.CHECKING
    status: AccountStatus = AccountStatus.ACTIVE
    balance: Decimal = Decimal("0"); overdraft_limit: Decimal = Decimal("0")
    daily_limit_usd: Decimal = Decimal("25000")
    id: str = field(default_factory=lambda: new_id("acc"))
    opened_at: object = field(default_factory=now_utc); last_activity_at: object = field(default_factory=now_utc)
    def to_dict(self): return _ser(self)
    @classmethod
    def from_dict(cls, d):
        d=dict(d); d["account_type"]=AccountType(d["account_type"]); d["status"]=AccountStatus(d["status"])
        for k in ("balance","overdraft_limit","daily_limit_usd"): d[k]=Decimal(str(d[k]))
        d["opened_at"]=parse_dt(d["opened_at"]); d["last_activity_at"]=parse_dt(d["last_activity_at"]); return cls(**d)

@dataclass
class Transaction:
    account_id: str; tx_type: TxType; amount: Decimal; currency: str = "USD"
    channel: Channel = Channel.ONLINE; counterparty: str = ""; counterparty_country: str = ""
    category: str = "general"; description: str = ""; status: TxStatus = TxStatus.POSTED
    id: str = field(default_factory=lambda: new_id("txn"))
    created_at: object = field(default_factory=now_utc)
    balance_after: Decimal | None = None; reversal_of: str = ""; reference: str = ""
    @property
    def is_credit(self): return self.tx_type in CREDIT_TYPES
    @property
    def signed_amount(self): return self.amount if self.is_credit else -self.amount
    def to_dict(self): return _ser(self)
    @classmethod
    def from_dict(cls, d):
        d=dict(d); d["tx_type"]=TxType(d["tx_type"]); d["channel"]=Channel(d["channel"]); d["status"]=TxStatus(d["status"])
        d["amount"]=Decimal(str(d["amount"]))
        d["balance_after"]=Decimal(str(d["balance_after"])) if d.get("balance_after") is not None else None
        d["created_at"]=parse_dt(d["created_at"]); return cls(**d)

@dataclass
class RuleHit:
    rule: str; severity: Severity; score: int; detail: str
    def to_dict(self): return {"rule":self.rule,"severity":self.severity.value,"score":self.score,"detail":self.detail}
    @classmethod
    def from_dict(cls,d): return cls(d["rule"],Severity(d["severity"]),int(d["score"]),d["detail"])

@dataclass
class Alert:
    transaction_id: str; account_id: str; score: int; severity: Severity
    hits: list = field(default_factory=list); status: AlertStatus = AlertStatus.OPEN
    id: str = field(default_factory=lambda: new_id("alr"))
    created_at: object = field(default_factory=now_utc); assignee: str = ""; notes: list = field(default_factory=list)
    def to_dict(self):
        d=_ser(self); d["hits"]=[h.to_dict() if isinstance(h,RuleHit) else h for h in self.hits]; return d
    @classmethod
    def from_dict(cls,d):
        d=dict(d); d["severity"]=Severity(d["severity"]); d["status"]=AlertStatus(d["status"])
        d["hits"]=[RuleHit.from_dict(h) for h in d.get("hits",[])]; d["created_at"]=parse_dt(d["created_at"]); return cls(**d)

@dataclass
class Case:
    title: str; alert_ids: list = field(default_factory=list); status: CaseStatus = CaseStatus.OPEN
    id: str = field(default_factory=lambda: new_id("case"))
    created_at: object = field(default_factory=now_utc); assignee: str=""; notes: list = field(default_factory=list)
    def to_dict(self): return _ser(self)
    @classmethod
    def from_dict(cls,d):
        d=dict(d); d["status"]=CaseStatus(d["status"]); d["created_at"]=parse_dt(d["created_at"]); return cls(**d)
