"""Input validation shared by CLI, API and services."""
from __future__ import annotations
import re
from decimal import Decimal
from .errors import ValidationError
from .money import check_currency, to_decimal
from .utils import luhn_valid, luhn_check_digit

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
COUNTRY_RE = re.compile(r"^[A-Z]{2}$")
CATEGORIES = {"general","salary","rent","utilities","groceries","travel","crypto","gambling",
 "money_service","precious_metals","retail","healthcare","education","tax","loan","transfer","cash"}

def require_text(value, field, min_len=1, max_len=200):
    text = str(value or "").strip()
    if len(text) < min_len: raise ValidationError(f"{field} is required")
    if len(text) > max_len: raise ValidationError(f"{field} too long")
    return text
def valid_email(value):
    email = require_text(value, "email")
    if not EMAIL_RE.match(email): raise ValidationError(f"invalid email: {email}")
    return email.lower()
def valid_country(value, field="country", allow_empty=False):
    code = str(value or "").strip().upper()
    if not code and allow_empty: return ""
    if not COUNTRY_RE.match(code): raise ValidationError(f"invalid {field}: {value}")
    return code
def valid_amount(value, allow_zero=False):
    amount = to_decimal(value)
    if amount < 0 or (amount == 0 and not allow_zero):
        raise ValidationError("amount must be positive")
    if amount > Decimal("1000000000"): raise ValidationError("amount exceeds maximum")
    return amount
def valid_currency(value): return check_currency(value)
def valid_category(value):
    cat = str(value or "general").strip().lower()
    if cat not in CATEGORIES: raise ValidationError(f"unknown category: {cat}")
    return cat
def valid_account_number(value):
    number = str(value).replace(" ", "").replace("-", "")
    if not number.isdigit() or not (8 <= len(number) <= 20):
        raise ValidationError("account number must be 8-20 digits")
    if not luhn_valid(number): raise ValidationError("account number failed check digit")
    return number
def make_account_number(base_digits: str) -> str:
    base = re.sub(r"\D", "", str(base_digits))
    if len(base) < 7: raise ValidationError("base must have at least 7 digits")
    return base + luhn_check_digit(base)
def valid_enum(value, enum_cls, field):
    try: return enum_cls(str(value).lower())
    except ValueError:
        raise ValidationError(f"invalid {field}: {value}; choose from {[e.value for e in enum_cls]}")
