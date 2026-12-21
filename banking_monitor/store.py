"""In-memory store with atomic JSON persistence."""
from __future__ import annotations
import json, os, tempfile
from .audit import AuditLog
from .errors import NotFoundError
from .models import Customer, Account, Transaction, Alert, Case

class Store:
    def __init__(self):
        self.customers={}; self.accounts={}; self.transactions={}
        self.alerts={}; self.cases={}; self.watchlist=[]; self.audit=AuditLog()
    # generic helpers
    def _get(self, table, key, label):
        try: return table[key]
        except KeyError: raise NotFoundError(f"{label} not found: {key}")
    def get_customer(self, cid): return self._get(self.customers, cid, "customer")
    def get_account(self, aid): return self._get(self.accounts, aid, "account")
    def get_transaction(self, tid): return self._get(self.transactions, tid, "transaction")
    def get_alert(self, aid): return self._get(self.alerts, aid, "alert")
    def get_case(self, cid): return self._get(self.cases, cid, "case")
    def account_by_number(self, number):
        for a in self.accounts.values():
            if a.number == str(number): return a
        raise NotFoundError(f"account number not found: {number}")
    def transactions_for(self, account_id):
        return sorted((t for t in self.transactions.values() if t.account_id==account_id),
                      key=lambda t: t.created_at)
    def to_dict(self):
        return {"customers":[c.to_dict() for c in self.customers.values()],
                "accounts":[a.to_dict() for a in self.accounts.values()],
                "transactions":[t.to_dict() for t in self.transactions.values()],
                "alerts":[a.to_dict() for a in self.alerts.values()],
                "cases":[c.to_dict() for c in self.cases.values()],
                "watchlist":self.watchlist, "audit":self.audit.to_list()}
    @classmethod
    def from_dict(cls, data):
        s=cls()
        for d in data.get("customers",[]): c=Customer.from_dict(d); s.customers[c.id]=c
        for d in data.get("accounts",[]): a=Account.from_dict(d); s.accounts[a.id]=a
        for d in data.get("transactions",[]): t=Transaction.from_dict(d); s.transactions[t.id]=t
        for d in data.get("alerts",[]): a=Alert.from_dict(d); s.alerts[a.id]=a
        for d in data.get("cases",[]): c=Case.from_dict(d); s.cases[c.id]=c
        s.watchlist=list(data.get("watchlist",[])); s.audit=AuditLog.from_list(data.get("audit",[]))
        return s
    def save(self, path):
        directory=os.path.dirname(os.path.abspath(path)); os.makedirs(directory, exist_ok=True)
        fd, tmp=tempfile.mkstemp(dir=directory, suffix=".tmp")
        try:
            with os.fdopen(fd,"w",encoding="utf-8") as fh: json.dump(self.to_dict(), fh, indent=2)
            os.replace(tmp, path)
        except BaseException:
            if os.path.exists(tmp): os.unlink(tmp)
            raise
    @classmethod
    def load(cls, path):
        if not os.path.exists(path): return cls()
        with open(path, encoding="utf-8") as fh: return cls.from_dict(json.load(fh))
