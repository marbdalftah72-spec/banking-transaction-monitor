"""Deterministic demo seed data for exploration and smoke tests."""
from __future__ import annotations
from datetime import datetime, timezone, timedelta
from .api import BankingAPI
from .validation import make_account_number

def seed_demo(api: BankingAPI | None = None) -> BankingAPI:
    api=api or BankingAPI()
    base=datetime(2026,1,5,10,0,tzinfo=timezone.utc)
    ada=api.create_customer(name="Ada Lovelace Example",email="ada@example.com",country="GB",kyc_tier="enhanced")
    omar=api.create_customer(name="Omar Farouk Example",email="omar@example.com",country="EG",kyc_tier="verified")
    a1=api.open_account(customer_id=ada["id"],number=make_account_number("100200300"),currency="USD")
    a2=api.open_account(customer_id=omar["id"],number=make_account_number("400500600"),currency="USD")
    api.post_transaction(account_id=a1["id"],tx_type="deposit",amount="80000",category="salary",
                         counterparty="Employer Example",created_at=base)
    api.post_transaction(account_id=a2["id"],tx_type="deposit",amount="30000",category="salary",
                         counterparty="Employer Example",created_at=base)
    api.post_transaction(account_id=a1["id"],tx_type="payment",amount="120.50",category="groceries",
                         counterparty="Market Example",created_at=base+timedelta(hours=2))
    # Structuring pattern: three payments just below 10,000 within 24h.
    for i in range(3):
        api.post_transaction(account_id=a1["id"],tx_type="transfer_out",amount="9500",
                             category="transfer",counterparty="Recipient Example",
                             created_at=base+timedelta(hours=3+i))
    api.post_transaction(account_id=a2["id"],tx_type="payment",amount="2500",category="crypto",
                         counterparty="Exchange Example",created_at=base+timedelta(hours=5))
    return api
