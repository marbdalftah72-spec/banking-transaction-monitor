"""API-like facade: method dispatch without any web framework.

`dispatch(method, path, params)` returns `(status, payload)` mirroring REST
semantics, so it can be mounted behind any HTTP layer later.
"""
from __future__ import annotations
from .accounts import AccountService
from .alerts import AlertService
from .cases import CaseService
from .config import MonitorConfig
from .errors import BankingError, NotFoundError
from .reporting import ReportService
from .screening import ScreeningService
from .store import Store
from .transactions import TransactionService

class BankingAPI:
    def __init__(self, store=None, config=None):
        self.store=store or Store(); self.config=config or MonitorConfig()
        self.accounts=AccountService(self.store)
        self.transactions=TransactionService(self.store,self.config)
        self.alerts=AlertService(self.store,self.config)
        self.cases=CaseService(self.store); self.reports=ReportService(self.store)
        self.screening=ScreeningService(self.store)
    # --- direct (Pythonic) interface ---
    def create_customer(self, **kw): return self.accounts.create_customer(**kw).to_dict()
    def open_account(self, **kw): return self.accounts.open_account(**kw).to_dict()
    def post_transaction(self, **kw):
        tx,alert,hits=self.transactions.post(**kw)
        return {"transaction":tx.to_dict(),"alert":alert.to_dict() if alert else None,
                "hits":[h.to_dict() for h in hits]}
    def transfer(self, **kw):
        debit,credit,alert=self.transactions.transfer(**kw)
        return {"debit":debit.to_dict(),"credit":credit.to_dict() if credit else None,
                "alert":alert.to_dict() if alert else None}
    def balance(self, account_id):
        a=self.store.get_account(account_id)
        return {"account_id":a.id,"balance":str(a.balance),"currency":a.currency,"status":a.status.value}
    # --- REST-like dispatch ---
    def dispatch(self, method, path, params=None):
        params=params or {}; method=method.upper()
        parts=[p for p in path.split("/") if p]
        try:
            if method=="POST" and parts==["customers"]: return 201,self.create_customer(**params)
            if method=="GET" and parts==["customers"]:
                return 200,{"items":[c.to_dict() for c in self.store.customers.values()]}
            if method=="POST" and parts==["accounts"]: return 201,self.open_account(**params)
            if method=="GET" and len(parts)==2 and parts[0]=="accounts":
                return 200,self.store.get_account(parts[1]).to_dict()
            if method=="GET" and len(parts)==3 and parts[0]=="accounts" and parts[2]=="balance":
                return 200,self.balance(parts[1])
            if method=="GET" and len(parts)==3 and parts[0]=="accounts" and parts[2]=="statement":
                return 200,{"items":[t.to_dict() for t in self.transactions.statement(parts[1])]}
            if method=="POST" and parts==["transactions"]: return 201,self.post_transaction(**params)
            if method=="POST" and parts==["transfers"]: return 201,self.transfer(**params)
            if method=="GET" and parts==["transactions"]:
                return 200,{"items":[t.to_dict() for t in self.transactions.search(**params)]}
            if method=="GET" and parts==["alerts"]:
                return 200,{"items":[a.to_dict() for a in self.store.alerts.values()]}
            if method=="POST" and len(parts)==3 and parts[0]=="alerts" and parts[2]=="transition":
                return 200,self.alerts.transition(parts[1],**params).to_dict()
            if method=="POST" and parts==["cases"]: return 201,self.cases.create(**params).to_dict()
            if method=="GET" and parts==["reports","summary"]: return 200,self.reports.summary()
            if method=="GET" and parts==["reports","full"]: return 200,self.reports.full_report()
            if method=="GET" and parts==["reports","sar"]: return 200,self.reports.suspicious_activity_report(**params)
            if method=="POST" and parts==["screen"]: return 200,{"matches":self.screening.screen(**params)}
            if method=="GET" and parts==["audit","verify"]: return 200,{"valid":self.store.audit.verify()}
            if method=="GET" and parts==["health"]: return 200,{"status":"ok"}
            raise NotFoundError(f"no route: {method} {path}")
        except BankingError as exc:
            return exc.status,{"error":exc.code,"message":str(exc)}
        except TypeError as exc:
            return 422,{"error":"validation_error","message":str(exc)}
