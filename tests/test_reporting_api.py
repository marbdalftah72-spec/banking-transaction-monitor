import json, os, tempfile, unittest
from tests.helpers import make_api, at
from banking_monitor import seed_demo, BankingAPI
from banking_monitor.store import Store
from banking_monitor import analytics

class ReportingTests(unittest.TestCase):
    def setUp(self): self.api=seed_demo()
    def test_demo_summary(self):
        s=self.api.reports.summary()
        self.assertEqual(s["customers"],2); self.assertGreaterEqual(s["transactions"],7)
        self.assertTrue(s["audit_valid"])
    def test_demo_structuring_alert(self):
        rules={h.rule for a in self.api.store.alerts.values() for h in a.hits}
        self.assertIn("structuring",rules)
    def test_by_category(self): self.assertIn("salary",self.api.reports.by_category())
    def test_alert_stats(self): self.assertIn("by_rule",self.api.reports.alert_stats())
    def test_sar(self):
        sar=self.api.reports.suspicious_activity_report(min_score=40)
        self.assertGreaterEqual(sar["count"],1)
        self.assertIn("*",sar["items"][0]["account_masked"])
    def test_csv_export(self):
        csv_text=self.api.reports.export_transactions_csv()
        self.assertTrue(csv_text.startswith("id,account_id")); self.assertGreater(len(csv_text.splitlines()),5)
    def test_json_export_roundtrip(self):
        data=json.loads(self.api.reports.export_json())
        store=Store.from_dict(data); self.assertEqual(len(store.transactions),len(self.api.store.transactions))
    def test_account_report(self):
        acc=next(iter(self.api.store.accounts.values()))
        rep=self.api.reports.account_report(acc.id)
        self.assertIn("daily",rep); self.assertIn("channel_mix",rep)
    def test_large_transactions(self):
        self.assertTrue(self.api.reports.large_transactions("9000"))
class AnalyticsTests(unittest.TestCase):
    def test_describe(self):
        d=analytics.describe([1,2,3,4]); self.assertEqual(d["count"],4); self.assertEqual(d["mean"],2.5)
    def test_percentile(self): self.assertEqual(analytics.percentile([0,100],50),50)
    def test_moving_average(self): self.assertEqual(analytics.moving_average([1,2,3,4],2),[1.5,2.5,3.5])
    def test_zscore_zero_variance(self): self.assertEqual(analytics.zscore(5,[5,5,5]),0.0)
    def test_anomalies(self):
        api,_,acc=make_api()
        for i in range(10):
            api.post_transaction(account_id=acc["id"],tx_type="payment",amount="10",counterparty=f"S{i}",created_at=at(1+i))
        api.post_transaction(account_id=acc["id"],tx_type="payment",amount="9000",counterparty="Big",created_at=at(20))
        self.assertTrue(analytics.anomalies(api.transactions.statement(acc["id"])))
class ApiDispatchTests(unittest.TestCase):
    def test_health(self):
        status,payload=BankingAPI().dispatch("GET","/health"); self.assertEqual(status,200)
    def test_create_and_post_flow(self):
        api=BankingAPI()
        s,cus=api.dispatch("POST","/customers",{"name":"A Person","email":"a@example.com","kyc_tier":"enhanced"})
        self.assertEqual(s,201)
        from banking_monitor.validation import make_account_number
        s,acc=api.dispatch("POST","/accounts",{"customer_id":cus["id"],"number":make_account_number("100200300")})
        self.assertEqual(s,201)
        s,r=api.dispatch("POST","/transactions",{"account_id":acc["id"],"tx_type":"deposit","amount":"100"})
        self.assertEqual(s,201)
        s,b=api.dispatch("GET",f"/accounts/{acc['id']}/balance"); self.assertEqual(b["balance"],"100.00")
    def test_not_found_route(self):
        status,payload=BankingAPI().dispatch("GET","/nope"); self.assertEqual(status,404)
    def test_validation_error_status(self):
        status,payload=BankingAPI().dispatch("POST","/customers",{"name":"A","email":"bad"})
        self.assertEqual(status,422)
    def test_screen_route(self):
        status,payload=BankingAPI().dispatch("POST","/screen",{"name":"Blocked Person Example"})
        self.assertEqual(status,200); self.assertTrue(payload["matches"])
class PersistenceAuditTests(unittest.TestCase):
    def test_save_load(self):
        api=seed_demo()
        with tempfile.TemporaryDirectory() as td:
            path=os.path.join(td,"db.json"); api.store.save(path)
            loaded=Store.load(path)
            self.assertEqual(len(loaded.customers),2); self.assertTrue(loaded.audit.verify())
    def test_load_missing_is_empty(self):
        self.assertEqual(len(Store.load("/tmp/does-not-exist-btm.json").customers),0)
    def test_audit_tamper_detected(self):
        api=seed_demo(); api.store.audit.entries[0].detail="tampered"
        self.assertFalse(api.store.audit.verify())
    def test_audit_for_entity(self):
        api,_,acc=make_api(); self.assertTrue(api.store.audit.for_entity(acc["id"]))
if __name__=="__main__": unittest.main()
