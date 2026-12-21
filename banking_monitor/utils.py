"""Time, identity and text utilities."""
from __future__ import annotations
import re, unicodedata, uuid
from datetime import datetime, timezone, timedelta

def now_utc() -> datetime: return datetime.now(timezone.utc)
def iso(dt: datetime) -> str: return dt.astimezone(timezone.utc).isoformat()
def parse_dt(value) -> datetime:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    text = str(value).strip().replace("Z", "+00:00")
    dt = datetime.fromisoformat(text)
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
def new_id(prefix: str) -> str: return f"{prefix}_{uuid.uuid4().hex[:12]}"
def normalize_name(name: str) -> str:
    text = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", text.lower())).strip()
def name_similarity(a: str, b: str) -> float:
    """Token Jaccard similarity in [0,1]."""
    ta, tb = set(normalize_name(a).split()), set(normalize_name(b).split())
    if not ta or not tb: return 0.0
    return len(ta & tb) / len(ta | tb)
def luhn_check_digit(number: str) -> str:
    digits = [int(c) for c in number]; total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 0:
            d *= 2
            if d > 9: d -= 9
        total += d
    return str((10 - total % 10) % 10)
def luhn_valid(number: str) -> bool:
    number = str(number).replace(" ", "").replace("-", "")
    return number.isdigit() and len(number) >= 8 and luhn_check_digit(number[:-1]) == number[-1]
def mask_account(number: str) -> str:
    n = str(number); return ("*" * max(0, len(n) - 4)) + n[-4:]
def day_key(dt: datetime) -> str: return parse_dt(dt).date().isoformat()
def within(dt, start, end) -> bool: return parse_dt(start) <= parse_dt(dt) <= parse_dt(end)
