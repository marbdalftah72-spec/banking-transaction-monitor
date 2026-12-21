import unittest
from datetime import datetime, timezone
from tests.helpers import make_api, at
from banking_monitor.scoring import score_hits, severity_for
from banking_monitor.models import RuleHit, Severity
from banking_monitor.errors import ConflictError

def rules_of(result): return {h["rule"] for h in result["hits"]}
class RuleTests(unittest.TestCase):
    def test_large_amount(self):
        api,_,acc=make_api(balance="200000")
        r=api.post_transaction(account_id=acc["id"],tx_type="payment",amount="15000",created_at=at(1))
        self.assertIn("large_amount",rules_of(r)); self.assertIsNotNone(r["alert"])
    def test_small_no_alert(self):
        api,_,acc=make_api()
        r=api.post_transaction(account_id=acc["id"],tx_type="payment",amount="25",category="groceries",created_at=at(1))
        self.assertIsNone(r["alert"])
    def test_structuring(self):
        api,_,acc=make_api(balance="200000"); last=None
        for i in range(3):
            last=api.post_transaction(account_id=acc["id"],tx_type="transfer_out",amount="9500",
                                      counterparty="Recipient",created_at=at(1+i))
        self.assertIn("structuring",rules_of(last)); self.assertIsNotNone(last["alert"])
    def test_velocity_count(self):
        api,_,acc=make_api(); last=None
        for i in range(12):
            last=api.post_transaction(account_id=acc["id"],tx_type="payment",amount="10",
                                      counterparty=f"Merchant {i}",created_at=at(1))
        self.assertIn("velocity_count",rules_of(last))
    def test_high_risk_country_holds(self):
        api,_,acc=make_api(); before=api.balance(acc["id"])["balance"]
        r=api.post_transaction(account_id=acc["id"],tx_type="payment",amount="500",
                               counterparty_country="KP",created_at=at(1))
        self.assertEqual(r["transaction"]["status"],"held")
        self.assertEqual(api.balance(acc["id"])["balance"],before)
    def test_release_hold(self):
        api,_,acc=make_api()
        r=api.post_transaction(account_id=acc["id"],tx_type="payment",amount="500",
                               counterparty_country="KP",created_at=at(1))
        api.transactions.release_hold(r["transaction"]["id"])
        self.assertEqual(api.balance(acc["id"])["balance"],"99500.00")
    def test_watchlist_counterparty_holds(self):
        api,_,acc=make_api()
        r=api.post_transaction(account_id=acc["id"],tx_type="payment",amount="100",
                               counterparty="Blocked Person Example",created_at=at(1))
        self.assertIn("watchlist_counterparty",rules_of(r))
        self.assertEqual(r["transaction"]["status"],"held")
    def test_high_risk_category(self):
        api,_,acc=make_api()
        r=api.post_transaction(account_id=acc["id"],tx_type="payment",amount="2000",category="crypto",created_at=at(1))
        self.assertIn("high_risk_category",rules_of(r))
    def test_round_amount(self):
        api,_,acc=make_api()
        r=api.post_transaction(account_id=acc["id"],tx_type="payment",amount="5000",created_at=at(1))
        self.assertIn("round_amount",rules_of(r))
    def test_night_activity(self):
        api,_,acc=make_api()
        r=api.post_transaction(account_id=acc["id"],tx_type="payment",amount="2000",
                               created_at=datetime(2026,1,6,2,0,tzinfo=timezone.utc))
        self.assertIn("night_activity",rules_of(r))
    def test_duplicate_detection(self):
        api,_,acc=make_api()
        api.post_transaction(account_id=acc["id"],tx_type="payment",amount="777",counterparty="Merchant",created_at=at(1))
        r=api.post_transaction(account_id=acc["id"],tx_type="payment",amount="777",counterparty="Merchant",created_at=at(1))
        self.assertIn("possible_duplicate",rules_of(r))
    def test_cash_intensive(self):
        api,_,acc=make_api()
        r=api.post_transaction(account_id=acc["id"],tx_type="withdrawal",amount="6000",category="cash",created_at=at(1))
        self.assertIn("cash_intensive",rules_of(r))
    def test_screening(self):
        api,_,_=make_api()
        self.assertTrue(api.screening.is_blocked("Blocked Person Example"))
        self.assertFalse(api.screening.is_blocked("Ordinary Name"))
class ScoringAlertTests(unittest.TestCase):
    def test_score_empty(self): self.assertEqual(score_hits([]),0)
    def test_score_capped(self):
        hits=[RuleHit("a",Severity.CRITICAL,90,"x"),RuleHit("b",Severity.CRITICAL,90,"y")]
        self.assertEqual(score_hits(hits),100)
    def test_severity_bands(self):
        self.assertEqual(severity_for(80),Severity.CRITICAL)
        self.assertEqual(severity_for(10),Severity.LOW)
    def test_alert_lifecycle(self):
        api,_,acc=make_api(balance="200000")
        r=api.post_transaction(account_id=acc["id"],tx_type="payment",amount="20000",created_at=at(1))
        aid=r["alert"]["id"]
        api.alerts.assign(aid,"analyst-1"); api.alerts.add_note(aid,"reviewing")
        api.alerts.transition(aid,"acknowledged")
        closed=api.alerts.transition(aid,"closed",note="explained")
        self.assertEqual(closed.status.value,"closed")
        with self.assertRaises(ConflictError): api.alerts.transition(aid,"open")
    def test_case_flow(self):
        api,_,acc=make_api(balance="200000")
        r=api.post_transaction(account_id=acc["id"],tx_type="payment",amount="20000",created_at=at(1))
        case=api.cases.create("Large payment review",[r["alert"]["id"]])
        summary=api.cases.summary(case.id)
        self.assertEqual(summary["alert_count"],1); self.assertGreater(summary["max_score"],0)
if __name__=="__main__": unittest.main()
