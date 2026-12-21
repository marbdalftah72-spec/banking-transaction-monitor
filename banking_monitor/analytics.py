"""Descriptive analytics and simple anomaly detection (stdlib statistics)."""
from __future__ import annotations
import math, statistics
from collections import Counter, defaultdict
from decimal import Decimal
from .money import to_usd
from .utils import day_key

def _floats(values): return [float(v) for v in values]
def mean(values): return statistics.fmean(_floats(values)) if values else 0.0
def median(values): return statistics.median(_floats(values)) if values else 0.0
def stdev(values):
    v=_floats(values); return statistics.pstdev(v) if len(v)>1 else 0.0
def percentile(values, pct):
    if not values: return 0.0
    v=sorted(_floats(values)); k=(len(v)-1)*(pct/100); f=math.floor(k); c=math.ceil(k)
    if f==c: return v[int(k)]
    return v[f]*(c-k)+v[c]*(k-f)
def describe(values):
    v=_floats(values)
    return {"count":len(v),"sum":round(sum(v),2),"mean":round(mean(v),2),"median":round(median(v),2),
            "stdev":round(stdev(v),2),"min":min(v) if v else 0,"max":max(v) if v else 0,
            "p90":round(percentile(v,90),2),"p99":round(percentile(v,99),2)}
def zscore(value, values):
    sd=stdev(values); return 0.0 if sd==0 else (float(value)-mean(values))/sd
def anomalies(transactions, threshold=2.5):
    amounts=[float(to_usd(t.amount,t.currency)) for t in transactions]
    return [{"transaction_id":t.id,"amount_usd":round(a,2),"zscore":round(zscore(a,amounts),3)}
            for t,a in zip(transactions,amounts) if abs(zscore(a,amounts))>=threshold]
def daily_series(transactions):
    buckets=defaultdict(lambda: {"count":0,"total_usd":Decimal("0"),"credits_usd":Decimal("0"),"debits_usd":Decimal("0")})
    for t in transactions:
        b=buckets[day_key(t.created_at)]; usd=to_usd(t.amount,t.currency)
        b["count"]+=1; b["total_usd"]+=usd
        b["credits_usd" if t.is_credit else "debits_usd"]+=usd
    return {k:{"count":v["count"],"total_usd":str(v["total_usd"]),
               "credits_usd":str(v["credits_usd"]),"debits_usd":str(v["debits_usd"])}
            for k,v in sorted(buckets.items())}
def moving_average(values, window=3):
    v=_floats(values)
    return [round(sum(v[i-window+1:i+1])/window,2) for i in range(window-1,len(v))] if window>0 else []
def top_counterparties(transactions, limit=10):
    totals=Counter(); counts=Counter()
    for t in transactions:
        if t.counterparty:
            totals[t.counterparty]+=float(to_usd(t.amount,t.currency)); counts[t.counterparty]+=1
    return [{"counterparty":k,"total_usd":round(v,2),"count":counts[k]}
            for k,v in totals.most_common(limit)]
def channel_mix(transactions):
    counts=Counter(t.channel.value for t in transactions); total=sum(counts.values()) or 1
    return {k:{"count":v,"share":round(v/total,4)} for k,v in counts.most_common()}
