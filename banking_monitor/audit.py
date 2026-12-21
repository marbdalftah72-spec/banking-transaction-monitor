"""Tamper-evident audit log using a SHA-256 hash chain."""
from __future__ import annotations
import hashlib, json
from dataclasses import dataclass, field
from .utils import now_utc, iso, parse_dt

@dataclass
class AuditEntry:
    seq: int; action: str; entity: str; entity_id: str; actor: str
    detail: str = ""; created_at: object = field(default_factory=now_utc)
    prev_hash: str = "0"*64; hash: str = ""
    def compute(self):
        payload = json.dumps([self.seq,self.action,self.entity,self.entity_id,self.actor,
                              self.detail,iso(self.created_at),self.prev_hash], sort_keys=True)
        return hashlib.sha256(payload.encode()).hexdigest()
    def to_dict(self):
        return {"seq":self.seq,"action":self.action,"entity":self.entity,"entity_id":self.entity_id,
                "actor":self.actor,"detail":self.detail,"created_at":iso(self.created_at),
                "prev_hash":self.prev_hash,"hash":self.hash}
    @classmethod
    def from_dict(cls,d):
        d=dict(d); d["created_at"]=parse_dt(d["created_at"]); return cls(**d)

class AuditLog:
    def __init__(self, entries=None): self.entries = list(entries or [])
    def append(self, action, entity, entity_id, actor="system", detail=""):
        prev = self.entries[-1].hash if self.entries else "0"*64
        entry = AuditEntry(len(self.entries)+1, action, entity, entity_id, actor, detail, prev_hash=prev)
        entry.hash = entry.compute(); self.entries.append(entry); return entry
    def verify(self):
        prev = "0"*64
        for i, e in enumerate(self.entries, 1):
            if e.seq != i or e.prev_hash != prev or e.hash != e.compute(): return False
            prev = e.hash
        return True
    def for_entity(self, entity_id): return [e for e in self.entries if e.entity_id == entity_id]
    def to_list(self): return [e.to_dict() for e in self.entries]
    @classmethod
    def from_list(cls, data): return cls([AuditEntry.from_dict(d) for d in data])
