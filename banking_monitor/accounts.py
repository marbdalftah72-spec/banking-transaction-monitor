"""Customer and account lifecycle service."""
from __future__ import annotations
from decimal import Decimal
from .errors import ConflictError, ValidationError
from .models import Customer, Account, AccountType, AccountStatus, KycTier, KYC_DAILY_LIMIT_USD
from .validation import require_text, valid_email, valid_country, valid_account_number, valid_currency, valid_enum, valid_amount
from .screening import ScreeningService

class AccountService:
    def __init__(self, store): self.store=store; self.screening=ScreeningService(store)
    def create_customer(self, name, email, country="US", kyc_tier="verified", actor="system"):
        name=require_text(name,"name",min_len=2); email=valid_email(email)
        if any(c.email==email for c in self.store.customers.values()):
            raise ConflictError(f"email already registered: {email}")
        if self.screening.is_blocked(name):
            raise ValidationError("customer name matches watchlist; manual review required")
        customer=Customer(name=name,email=email,country=valid_country(country),
                          kyc_tier=valid_enum(kyc_tier,KycTier,"kyc_tier"))
        self.store.customers[customer.id]=customer
        self.store.audit.append("create","customer",customer.id,actor)
        return customer
    def open_account(self, customer_id, number, currency="USD", account_type="checking",
                     overdraft_limit="0", actor="system"):
        customer=self.store.get_customer(customer_id); number=valid_account_number(number)
        if any(a.number==number for a in self.store.accounts.values()):
            raise ConflictError(f"account number already exists: {number}")
        account=Account(customer_id=customer.id,number=number,currency=valid_currency(currency),
                        account_type=valid_enum(account_type,AccountType,"account_type"),
                        overdraft_limit=valid_amount(overdraft_limit,allow_zero=True),
                        daily_limit_usd=KYC_DAILY_LIMIT_USD[customer.kyc_tier])
        self.store.accounts[account.id]=account
        self.store.audit.append("open","account",account.id,actor)
        return account
    def set_status(self, account_id, status, actor="system"):
        account=self.store.get_account(account_id)
        account.status=valid_enum(status,AccountStatus,"status")
        self.store.audit.append(f"status:{account.status.value}","account",account.id,actor)
        return account
    def freeze(self, account_id, actor="system"): return self.set_status(account_id,"frozen",actor)
    def unfreeze(self, account_id, actor="system"): return self.set_status(account_id,"active",actor)
    def close(self, account_id, actor="system"):
        account=self.store.get_account(account_id)
        if account.balance!=Decimal("0"): raise ConflictError("cannot close account with non-zero balance")
        return self.set_status(account_id,"closed",actor)
    def accounts_for_customer(self, customer_id):
        self.store.get_customer(customer_id)
        return [a for a in self.store.accounts.values() if a.customer_id==customer_id]
    def total_balance_usd(self, customer_id):
        from .money import to_usd
        return sum((to_usd(a.balance,a.currency) for a in self.accounts_for_customer(customer_id)), Decimal("0"))
