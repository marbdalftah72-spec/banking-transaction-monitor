"""Risk scoring: combine rule hits into a 0-100 score and severity."""
from __future__ import annotations
from .models import Severity

def score_hits(hits) -> int:
    if not hits: return 0
    # Diminishing returns: strongest hit full weight, rest at half, capped 100.
    scores=sorted((h.score for h in hits), reverse=True)
    total=scores[0]+sum(s//2 for s in scores[1:])
    return min(100, total)
def severity_for(score: int) -> Severity:
    if score>=75: return Severity.CRITICAL
    if score>=50: return Severity.HIGH
    if score>=25: return Severity.MEDIUM
    return Severity.LOW
def risk_band(score: int) -> str:
    return severity_for(score).value
