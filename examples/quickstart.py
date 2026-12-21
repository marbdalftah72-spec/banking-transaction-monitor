"""Run: python3 examples/quickstart.py"""
import json, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from banking_monitor import seed_demo

if __name__ == "__main__":
    api = seed_demo()
    print(json.dumps(api.reports.full_report(), indent=2))
    print(json.dumps(api.reports.suspicious_activity_report(), indent=2))
