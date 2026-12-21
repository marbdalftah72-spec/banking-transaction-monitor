"""Money handling with Decimal precision and static FX rates."""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from .errors import ValidationError

CURRENCIES = {"USD","EUR","GBP","EGP","JPY","CHF","CAD","AUD","AED","SAR","KWD","INR","CNY"}
# Units of currency per 1 USD (illustrative static table, documented as such).
FX_PER_USD = {"USD":Decimal("1"),"EUR":Decimal("0.92"),"GBP":Decimal("0.79"),
 "EGP":Decimal("48.5"),"JPY":Decimal("155"),"CHF":Decimal("0.88"),"CAD":Decimal("1.36"),
 "AUD":Decimal("1.52"),"AED":Decimal("3.6725"),"SAR":Decimal("3.75"),"KWD":Decimal("0.31"),
 "INR":Decimal("83.5"),"CNY":Decimal("7.25")}
CENT = Decimal("0.01")

def to_decimal(value) -> Decimal:
    try:
        d = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValidationError(f"invalid amount: {value!r}")
    if not d.is_finite():
        raise ValidationError("amount must be finite")
    return d.quantize(CENT, rounding=ROUND_HALF_UP)

def check_currency(code: str) -> str:
    code = str(code).upper().strip()
    if code not in CURRENCIES:
        raise ValidationError(f"unsupported currency: {code}")
    return code

def convert(amount, from_ccy: str, to_ccy: str) -> Decimal:
    amount = to_decimal(amount); from_ccy = check_currency(from_ccy); to_ccy = check_currency(to_ccy)
    if from_ccy == to_ccy:
        return amount
    usd = amount / FX_PER_USD[from_ccy]
    return (usd * FX_PER_USD[to_ccy]).quantize(CENT, rounding=ROUND_HALF_UP)

def to_usd(amount, ccy: str) -> Decimal:
    return convert(amount, ccy, "USD")

@dataclass(frozen=True, order=True)
class Money:
    amount: Decimal
    currency: str = "USD"
    def __post_init__(self):
        object.__setattr__(self, "amount", to_decimal(self.amount))
        object.__setattr__(self, "currency", check_currency(self.currency))
    def _same(self, other):
        if not isinstance(other, Money) or other.currency != self.currency:
            raise ValidationError("currency mismatch")
    def __add__(self, other):
        self._same(other); return Money(self.amount + other.amount, self.currency)
    def __sub__(self, other):
        self._same(other); return Money(self.amount - other.amount, self.currency)
    def __mul__(self, factor):
        return Money(self.amount * to_decimal(factor), self.currency)
    def convert_to(self, ccy): return Money(convert(self.amount, self.currency, ccy), ccy)
    def format(self): return f"{self.currency} {self.amount:,.2f}"
    def __str__(self): return self.format()
