"""Runtime configuration with safe defaults."""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal

@dataclass
class MonitorConfig:
    large_amount_usd: Decimal = Decimal("10000")
    structuring_threshold_usd: Decimal = Decimal("10000")
    structuring_min_count: int = 3
    velocity_1h_count: int = 10
    velocity_24h_amount_usd: Decimal = Decimal("50000")
    alert_score_threshold: int = 40
    high_risk_countries: set = field(default_factory=lambda: {"KP","IR","SY","CU"})
    high_risk_categories: set = field(default_factory=lambda: {"crypto","gambling","money_service","precious_metals"})
    dormant_days: int = 180
    round_amount_min_usd: Decimal = Decimal("5000")
    night_hours: tuple = (0, 5)  # [start, end) UTC
    duplicate_window_minutes: int = 10
    def to_dict(self):
        return {"large_amount_usd":str(self.large_amount_usd),
                "structuring_threshold_usd":str(self.structuring_threshold_usd),
                "structuring_min_count":self.structuring_min_count,
                "velocity_1h_count":self.velocity_1h_count,
                "velocity_24h_amount_usd":str(self.velocity_24h_amount_usd),
                "alert_score_threshold":self.alert_score_threshold,
                "high_risk_countries":sorted(self.high_risk_countries),
                "high_risk_categories":sorted(self.high_risk_categories),
                "dormant_days":self.dormant_days}
