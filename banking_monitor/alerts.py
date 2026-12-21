"""Alert lifecycle service."""
from __future__ import annotations
from .errors import ConflictError
from .models import Alert, AlertStatus
from .scoring import score_hits, severity_for
from .validation import require_text, valid_enum

class AlertService:
    def __init__(self, store, config): self.store=store; self.config=config
    def maybe_create(self, tx, hits, actor="system"):
        score=score_hits(hits)
        if score < self.config.alert_score_threshold: return None
        alert=Alert(transaction_id=tx.id, account_id=tx.account_id, score=score,
                    severity=severity_for(score), hits=list(hits))
        self.store.alerts[alert.id]=alert
        self.store.audit.append("create","alert",alert.id,actor,f"score={score}")
        return alert
    def transition(self, alert_id, status, actor="analyst", note=""):
        alert=self.store.get_alert(alert_id); new=valid_enum(status,AlertStatus,"status")
        if alert.status in (AlertStatus.CLOSED, AlertStatus.FALSE_POSITIVE) and new!=alert.status:
            raise ConflictError(f"alert already {alert.status.value}")
        alert.status=new
        if note: alert.notes.append(note)
        self.store.audit.append(f"status:{new.value}","alert",alert.id,actor,note)
        return alert
    def assign(self, alert_id, assignee, actor="analyst"):
        alert=self.store.get_alert(alert_id); alert.assignee=require_text(assignee,"assignee")
        self.store.audit.append("assign","alert",alert.id,actor,alert.assignee); return alert
    def add_note(self, alert_id, note, actor="analyst"):
        alert=self.store.get_alert(alert_id); alert.notes.append(require_text(note,"note"))
        self.store.audit.append("note","alert",alert.id,actor); return alert
    def open_alerts(self): return [a for a in self.store.alerts.values() if a.status==AlertStatus.OPEN]
    def by_severity(self, severity): return [a for a in self.store.alerts.values() if a.severity.value==severity]
