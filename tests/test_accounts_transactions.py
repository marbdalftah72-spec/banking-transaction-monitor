import unittest
from decimal import Decimal
from tests.helpers import make_api, at, BASE
from banking_monitor import BankingAPI
from banking_monitor.errors import *
from banking_monitor.validation import make_account_number

class AccountTests(unittest.TestCase):
    def test_create_customer(self):
        api=BankingAPI(); c=api.create_customer(name="A Person",email="a@example.com")
        self.assertTrue(c["id"].startswith("cus_"))
    def test_duplicate_email(self):
        api,_,_=make_api()
        with self.assertRaises(ConflictError): api.create_customer(name="Other",email="test@example.com")
    def test_watchlist_customer_blocked(self):
        api=BankingAPI()
        with self.assertRaises(ValidationError):
            api.create_customer(name="Blocked Person Example",email="b@example.com")
    def test_duplicate_account_number(self):
        api,cus,_=make_api()
        with self.assertRaises(ConflictError):
            api.open_account(customer_id=cus["id"],number=make_account_number("100200300"))
    def test_kyc_limit_applied(self):
        api,cus,acc=make_api(kyc="basic",balance="0")
        self.assertEqual(acc["daily_limit_usd"],"2000")
    def test_freeze_blocks_posting(self):
        api,_,acc=make_api(); api.accounts.freeze(acc["id"])
        with self.assertRaises(AccountFrozenError):
            api.post_transaction(account_id=acc["id"],tx_type="deposit",amount="10")
    def test_close_nonzero_rejected(self):
        api,_,acc=make_api()
        with self.assertRaises(ConflictError): api.accounts.close(acc["id"])
    def test_close_zero_ok(self):
        api,_,acc=make_api(balance="0"); self.assertEqual(api.accounts.close(acc["id"]).status.value,"closed")
class TransactionTests(unittest.TestCase):
    def test_deposit_balance(self):
        api,_,acc=make_api(balance="500"); self.assertEqual(api.balance(acc["id"])["balance"],"500.00")
    def test_withdrawal(self):
        api,_,acc=make_api()
        api.post_transaction(account_id=acc["id"],tx_type="withdrawal",amount="100",created_at=at(1))
        self.assertEqual(api.balance(acc["id"])["balance"],"99900.00")
    def test_insufficient_funds(self):
        api,_,acc=make_api(balance="50")
        with self.assertRaises(InsufficientFundsError):
            api.post_transaction(account_id=acc["id"],tx_type="withdrawal",amount="100")
    def test_overdraft(self):
        api=BankingAPI(); c=api.create_customer(name="A Person",email="a@example.com")
        acc=api.open_account(customer_id=c["id"],number=make_account_number("100200300"),overdraft_limit="200")
        api.post_transaction(account_id=acc["id"],tx_type="withdrawal",amount="150")
        self.assertEqual(api.balance(acc["id"])["balance"],"-150.00")
    def test_daily_limit(self):
        api,_,acc=make_api(balance="10000",kyc="basic")
        with self.assertRaises(LimitExceededError):
            api.post_transaction(account_id=acc["id"],tx_type="payment",amount="3000",created_at=at(1))
    def test_duplicate_reference(self):
        api,_,acc=make_api()
        api.post_transaction(account_id=acc["id"],tx_type="payment",amount="10",reference="R1",created_at=at(1))
        with self.assertRaises(ConflictError):
            api.post_transaction(account_id=acc["id"],tx_type="payment",amount="10",reference="R1",created_at=at(2))
    def test_foreign_currency_converted(self):
        api,_,acc=make_api(balance="0")
        r=api.post_transaction(account_id=acc["id"],tx_type="deposit",amount="92",currency="EUR",created_at=at(1))
        self.assertEqual(r["transaction"]["currency"],"USD")
        self.assertGreater(Decimal(r["transaction"]["amount"]),Decimal("99"))
    def test_transfer(self):
        api,cus,acc=make_api()
        acc2=api.open_account(customer_id=cus["id"],number=make_account_number("400500600"))
        api.transfer(from_account_id=acc["id"],to_account_id=acc2["id"],amount="1000",created_at=at(1))
        self.assertEqual(api.balance(acc2["id"])["balance"],"1000.00")
    def test_transfer_same_account(self):
        api,_,acc=make_api()
        with self.assertRaises(ValidationError):
            api.transfer(from_account_id=acc["id"],to_account_id=acc["id"],amount="1")
    def test_reversal_restores_balance(self):
        api,_,acc=make_api()
        r=api.post_transaction(account_id=acc["id"],tx_type="payment",amount="500",created_at=at(1))
        api.transactions.reverse(r["transaction"]["id"],reason="error")
        self.assertEqual(api.balance(acc["id"])["balance"],"100000.00")
    def test_double_reversal_rejected(self):
        api,_,acc=make_api()
        r=api.post_transaction(account_id=acc["id"],tx_type="payment",amount="5",created_at=at(1))
        api.transactions.reverse(r["transaction"]["id"])
        with self.assertRaises(ConflictError): api.transactions.reverse(r["transaction"]["id"])
    def test_statement_and_search(self):
        api,_,acc=make_api()
        api.post_transaction(account_id=acc["id"],tx_type="payment",amount="42",counterparty="Bakery",created_at=at(1))
        self.assertEqual(len(api.transactions.statement(acc["id"])),2)
        self.assertEqual(len(api.transactions.search(text="bakery")),1)
if __name__=="__main__": unittest.main()
