"""Investigation case management grouping related alerts."""
from __future__ import annotations
from .errors import ConflictError
from .models import Case, CaseStatus
from .validation import require_text, valid_enum

class CaseService:
    def __init__(self, store): self.store=store
    def create(self, title, alert_ids=None, assignee="", actor="analyst"):
        alert_ids=list(alert_ids or [])
        for aid in alert_ids: self.store.get_alert(aid)
        case=Case(title=require_text(title,"title"),alert_ids=alert_ids,assignee=assignee)
        self.store.cases[case.id]=case
        self.store.audit.append("create","case",case.id,actor,title); return case
    def add_alert(self, case_id, alert_id, actor="analyst"):
        case=self.store.get_case(case_id); self.store.get_alert(alert_id)
        if alert_id in case.alert_ids: raise ConflictError("alert already in case")
        case.alert_ids.append(alert_id)
        self.store.audit.append("add_alert","case",case.id,actor,alert_id); return case
    def transition(self, case_id, status, actor="analyst", note=""):
        case=self.store.get_case(case_id); case.status=valid_enum(status,CaseStatus,"status")
        if note: case.notes.append(note)
        self.store.audit.append(f"status:{case.status.value}","case",case.id,actor,note); return case
    def summary(self, case_id):
        case=self.store.get_case(case_id)
        alerts=[self.store.get_alert(a) for a in case.alert_ids]
        return {"case":case.to_dict(),"alert_count":len(alerts),
                "max_score":max((a.score for a in alerts),default=0),
                "severities":sorted({a.severity.value for a in alerts}),
                "accounts":sorted({a.account_id for a in alerts})}
