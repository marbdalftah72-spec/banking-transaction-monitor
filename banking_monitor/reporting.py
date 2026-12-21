"""Operational and regulatory-style reporting plus CSV/JSON export."""
from __future__ import annotations
import csv, io, json
from collections import Counter, defaultdict
from decimal import Decimal
from . import analytics
from .models import TxStatus, AlertStatus
from .money import to_usd
from .utils import mask_account, parse_dt

class ReportService:
    def __init__(self, store): self.store=store
    def summary(self):
        txs=list(self.store.transactions.values())
        posted=[t for t in txs if t.status==TxStatus.POSTED]
        return {"customers":len(self.store.customers),"accounts":len(self.store.accounts),
                "transactions":len(txs),"posted":len(posted),
                "held":sum(1 for t in txs if t.status==TxStatus.HELD),
                "alerts":len(self.store.alerts),
                "open_alerts":sum(1 for a in self.store.alerts.values() if a.status==AlertStatus.OPEN),
                "cases":len(self.store.cases),
                "total_volume_usd":str(sum((to_usd(t.amount,t.currency) for t in posted),Decimal("0"))),
                "audit_entries":len(self.store.audit.entries),"audit_valid":self.store.audit.verify()}
    def by_category(self):
        buckets=defaultdict(lambda:{"count":0,"total_usd":Decimal("0")})
        for t in self.store.transactions.values():
            b=buckets[t.category]; b["count"]+=1; b["total_usd"]+=to_usd(t.amount,t.currency)
        return {k:{"count":v["count"],"total_usd":str(v["total_usd"])} for k,v in sorted(buckets.items())}
    def by_status(self): return dict(Counter(t.status.value for t in self.store.transactions.values()))
    def alert_stats(self):
        alerts=list(self.store.alerts.values())
        return {"by_severity":dict(Counter(a.severity.value for a in alerts)),
                "by_status":dict(Counter(a.status.value for a in alerts)),
                "by_rule":dict(Counter(h.rule for a in alerts for h in a.hits)),
                "score":analytics.describe([a.score for a in alerts])}
    def large_transactions(self, threshold_usd="10000"):
        thr=Decimal(str(threshold_usd))
        return [t.to_dict() for t in self.store.transactions.values() if to_usd(t.amount,t.currency)>=thr]
    def account_report(self, account_id):
        account=self.store.get_account(account_id); txs=self.store.transactions_for(account_id)
        return {"account_id":account.id,"number_masked":mask_account(account.number),
                "currency":account.currency,"balance":str(account.balance),
                "status":account.status.value,"transaction_count":len(txs),
                "amounts_usd":analytics.describe([to_usd(t.amount,t.currency) for t in txs]),
                "daily":analytics.daily_series(txs),
                "top_counterparties":analytics.top_counterparties(txs),
                "channel_mix":analytics.channel_mix(txs),
                "anomalies":analytics.anomalies(txs)}
    def suspicious_activity_report(self, min_score=50):
        """SAR-style structured extract for high-scoring alerts (not a filing)."""
        rows=[]
        for a in self.store.alerts.values():
            if a.score<min_score: continue
            tx=self.store.get_transaction(a.transaction_id); acc=self.store.get_account(a.account_id)
            cus=self.store.get_customer(acc.customer_id)
            rows.append({"alert_id":a.id,"score":a.score,"severity":a.severity.value,
                         "customer":cus.name,"account_masked":mask_account(acc.number),
                         "transaction_id":tx.id,"amount":str(tx.amount),"currency":tx.currency,
                         "amount_usd":str(to_usd(tx.amount,tx.currency)),
                         "counterparty":tx.counterparty,"rules":[h.rule for h in a.hits],
                         "created_at":parse_dt(tx.created_at).isoformat()})
        return {"generated_for":"internal_review","min_score":min_score,"count":len(rows),"items":rows}
    def export_transactions_csv(self):
        buf=io.StringIO(); writer=csv.writer(buf)
        writer.writerow(["id","account_id","type","amount","currency","amount_usd","channel",
                         "category","counterparty","status","created_at","reference"])
        for t in sorted(self.store.transactions.values(),key=lambda x:x.created_at):
            writer.writerow([t.id,t.account_id,t.tx_type.value,t.amount,t.currency,
                             to_usd(t.amount,t.currency),t.channel.value,t.category,
                             t.counterparty,t.status.value,parse_dt(t.created_at).isoformat(),t.reference])
        return buf.getvalue()
    def export_json(self): return json.dumps(self.store.to_dict(),indent=2)
    def full_report(self):
        return {"summary":self.summary(),"by_category":self.by_category(),"by_status":self.by_status(),
                "alerts":self.alert_stats(),"daily":analytics.daily_series(list(self.store.transactions.values()))}
