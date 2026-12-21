"""Watchlist / sanctions-style name screening (local list only)."""
from __future__ import annotations
from .utils import normalize_name, name_similarity
from .validation import require_text

DEFAULT_WATCHLIST = [
    {"name":"Blocked Person Example","reason":"internal_block","list":"internal"},
    {"name":"Sanctioned Entity Example","reason":"sanctions_example","list":"sanctions"},
]
class ScreeningService:
    def __init__(self, store):
        self.store=store
        if not store.watchlist: store.watchlist=[dict(x) for x in DEFAULT_WATCHLIST]
    def add(self, name, reason="manual", list_name="internal"):
        entry={"name":require_text(name,"name"),"reason":reason,"list":list_name}
        self.store.watchlist.append(entry); return entry
    def screen(self, name, threshold=0.6):
        """Return matches at/above threshold; exact normalized match scores 1.0."""
        matches=[]
        for entry in self.store.watchlist:
            sim=1.0 if normalize_name(name)==normalize_name(entry["name"]) else name_similarity(name, entry["name"])
            if sim>=threshold: matches.append({**entry,"similarity":round(sim,4)})
        return sorted(matches, key=lambda m:-m["similarity"])
    def is_blocked(self, name): return bool(self.screen(name, threshold=0.85))
