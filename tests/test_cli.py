import contextlib, io, json, os, tempfile, unittest
from banking_monitor.cli import main

def run(args):
    buf=io.StringIO()
    with contextlib.redirect_stdout(buf): code=main(args)
    return code, buf.getvalue()
class CliTests(unittest.TestCase):
    def setUp(self):
        self.td=tempfile.TemporaryDirectory(); self.db=os.path.join(self.td.name,"db.json")
    def tearDown(self): self.td.cleanup()
    def test_demo(self):
        code,out=run(["--db",self.db,"demo"]); self.assertEqual(code,0)
        self.assertEqual(json.loads(out)["summary"]["customers"],2)
    def test_add_customer_account_post_balance(self):
        code,out=run(["--db",self.db,"add-customer","--name","A Person","--email","a@example.com","--kyc-tier","enhanced"])
        cus=json.loads(out); self.assertEqual(code,0)
        code,out=run(["--db",self.db,"add-account","--customer-id",cus["id"],"--base","100200300"])
        acc=json.loads(out)
        code,out=run(["--db",self.db,"post","--account-id",acc["id"],"--type","deposit","--amount","250"])
        self.assertEqual(code,0)
        code,out=run(["--db",self.db,"balance","--account-id",acc["id"]])
        self.assertEqual(json.loads(out)["balance"],"250.00")
    def test_report_and_audit(self):
        run(["--db",self.db,"demo"])
        code,out=run(["--db",self.db,"audit-verify"]); self.assertTrue(json.loads(out)["valid"])
        code,out=run(["--db",self.db,"export-csv"]); self.assertIn("amount_usd",out)
    def test_screen(self):
        code,out=run(["--db",self.db,"screen","--name","Blocked Person Example"])
        self.assertTrue(json.loads(out)["matches"])
    def test_error_returns_1(self):
        code=main(["--db",self.db,"balance","--account-id","acc_missing"])
        self.assertEqual(code,1)
if __name__=="__main__": unittest.main()
