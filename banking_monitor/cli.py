"""Command-line interface. State persists to a JSON file via --db."""
from __future__ import annotations
import argparse, json, sys
from .api import BankingAPI
from .demo import seed_demo
from .errors import BankingError
from .store import Store
from .validation import make_account_number

def _print(obj): print(json.dumps(obj,indent=2,default=str))
def build_parser():
    p=argparse.ArgumentParser(prog="banking-monitor",description="Banking Transaction Monitor")
    p.add_argument("--db",default="banking_monitor.json",help="JSON state file")
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("demo",help="seed demo data and print summary")
    c=sub.add_parser("add-customer"); c.add_argument("--name",required=True); c.add_argument("--email",required=True)
    c.add_argument("--country",default="US"); c.add_argument("--kyc-tier",default="verified")
    a=sub.add_parser("add-account"); a.add_argument("--customer-id",required=True)
    a.add_argument("--number",help="Luhn-valid account number"); a.add_argument("--base",help="digits to derive a valid number")
    a.add_argument("--currency",default="USD"); a.add_argument("--type",default="checking",dest="account_type")
    t=sub.add_parser("post"); t.add_argument("--account-id",required=True); t.add_argument("--type",required=True,dest="tx_type")
    t.add_argument("--amount",required=True); t.add_argument("--currency"); t.add_argument("--channel",default="online")
    t.add_argument("--counterparty",default=""); t.add_argument("--counterparty-country",default="")
    t.add_argument("--category",default="general"); t.add_argument("--description",default=""); t.add_argument("--reference",default="")
    tr=sub.add_parser("transfer"); tr.add_argument("--from-account",required=True); tr.add_argument("--to-account",required=True)
    tr.add_argument("--amount",required=True); tr.add_argument("--description",default="")
    for name in ("balance","statement","account-report"):
        s=sub.add_parser(name); s.add_argument("--account-id",required=True)
    f=sub.add_parser("freeze"); f.add_argument("--account-id",required=True)
    sub.add_parser("list-customers"); sub.add_parser("list-accounts")
    sub.add_parser("list-transactions"); sub.add_parser("list-alerts")
    al=sub.add_parser("alert-transition"); al.add_argument("--alert-id",required=True); al.add_argument("--status",required=True)
    al.add_argument("--note",default="")
    sc=sub.add_parser("screen"); sc.add_argument("--name",required=True)
    sub.add_parser("report"); sub.add_parser("sar"); sub.add_parser("export-csv"); sub.add_parser("audit-verify")
    return p

def main(argv=None):
    args=build_parser().parse_args(argv)
    store=Store.load(args.db); api=BankingAPI(store)
    try:
        if args.command=="demo":
            api=seed_demo(api); _print(api.reports.full_report())
        elif args.command=="add-customer":
            _print(api.create_customer(name=args.name,email=args.email,country=args.country,kyc_tier=args.kyc_tier))
        elif args.command=="add-account":
            number=args.number or make_account_number(args.base or "100200300")
            _print(api.open_account(customer_id=args.customer_id,number=number,currency=args.currency,account_type=args.account_type))
        elif args.command=="post":
            _print(api.post_transaction(account_id=args.account_id,tx_type=args.tx_type,amount=args.amount,
                currency=args.currency,channel=args.channel,counterparty=args.counterparty,
                counterparty_country=args.counterparty_country,category=args.category,
                description=args.description,reference=args.reference))
        elif args.command=="transfer":
            _print(api.transfer(from_account_id=args.from_account,to_account_id=args.to_account,
                                amount=args.amount,description=args.description))
        elif args.command=="balance": _print(api.balance(args.account_id))
        elif args.command=="statement":
            _print({"items":[t.to_dict() for t in api.transactions.statement(args.account_id)]})
        elif args.command=="account-report": _print(api.reports.account_report(args.account_id))
        elif args.command=="freeze": _print(api.accounts.freeze(args.account_id).to_dict())
        elif args.command=="list-customers": _print({"items":[c.to_dict() for c in store.customers.values()]})
        elif args.command=="list-accounts": _print({"items":[a.to_dict() for a in store.accounts.values()]})
        elif args.command=="list-transactions": _print({"items":[t.to_dict() for t in store.transactions.values()]})
        elif args.command=="list-alerts": _print({"items":[a.to_dict() for a in store.alerts.values()]})
        elif args.command=="alert-transition":
            _print(api.alerts.transition(args.alert_id,args.status,note=args.note).to_dict())
        elif args.command=="screen": _print({"matches":api.screening.screen(args.name)})
        elif args.command=="report": _print(api.reports.full_report())
        elif args.command=="sar": _print(api.reports.suspicious_activity_report())
        elif args.command=="export-csv": print(api.reports.export_transactions_csv(),end="")
        elif args.command=="audit-verify": _print({"valid":store.audit.verify(),"entries":len(store.audit.entries)})
    except BankingError as exc:
        print(json.dumps({"error":exc.code,"message":str(exc)}),file=sys.stderr); return 1
    api.store.save(args.db); return 0

if __name__=="__main__": raise SystemExit(main())
