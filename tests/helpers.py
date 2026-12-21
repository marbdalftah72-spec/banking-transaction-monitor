from datetime import datetime, timezone, timedelta
from banking_monitor import BankingAPI
from banking_monitor.validation import make_account_number
BASE=datetime(2026,1,5,10,0,tzinfo=timezone.utc)
def make_api(balance="100000", kyc="enhanced", currency="USD", country="US"):
    api=BankingAPI()
    cus=api.create_customer(name="Test Person",email="test@example.com",country=country,kyc_tier=kyc)
    acc=api.open_account(customer_id=cus["id"],number=make_account_number("100200300"),currency=currency)
    if balance!="0":
        api.post_transaction(account_id=acc["id"],tx_type="deposit",amount=balance,
                             category="salary",counterparty="Employer",created_at=BASE)
    return api,cus,acc
def at(hours=0,days=0): return BASE+timedelta(hours=hours,days=days)
